"""MySQL-backed job queue. Beat wakes the dispatcher, Redis carries refresh signals."""
import logging, smtplib
from .delivery import email, DeliveryUncertain, failure_label
from celery import Celery
from celery.signals import worker_ready
from .operations import *

if DEMO:
    def email(to,subject,text,key):
        if not to.lower().endswith('@example.com'): raise ValueError('Synthetic recipients only')
        # One Redis server per sandbox. Dedupe retries by the logical job key.
        bus.hsetnx('preview',key,json.dumps(dict(to=to,subject=subject,body=text,at=now().isoformat())))
        bus.expire('preview',14400)

logger=logging.getLogger('sparelink.worker')

for name in ('CELERY_BROKER_URL','CELERY_BROKER_READ_URL','CELERY_BROKER_WRITE_URL'):
    if os.getenv(name) and os.environ[name]!=REDIS:
        raise RuntimeError(f'{name} conflicts with REDIS_URL. Remove the stale broker override.')
celery=Celery('sparelink',broker=REDIS)
# Legacy Windows Redis cannot execute Kombu's TIME + write script on
# expiring control-queue bindings. Task queues are durable and unaffected.
celery.conf.update(timezone='UTC',task_ignore_result=True,worker_prefetch_multiplier=1,
    worker_enable_remote_control=not DEMO and os.name!='nt',
    broker_transport_options={'global_keyprefix':'sparelink:'},
    beat_schedule={'outbox':{'task':'flush','schedule':2.0},'schedule':{'task':'schedule','schedule':20.0}})

@worker_ready.connect
def report_ready(**kwargs):
    bus.set('sparelink:worker-started',now().isoformat(),ex=3600)
    logger.warning('SpareLink worker ready on Redis API %s',bus.info('server')['redis_version'])

def enqueue_event(s,e):
    if e.notify and e.business:
        for u in rows(s,User,User.suspended==False).join(Membership).filter(Membership.business==e.business,Membership.state=='active'):
            for kind in ('email','push'):
                if kind=='email' and isinstance(e.info,dict) and e.info.get('skip_email'):
                    continue
                if u.preferences.get(kind):
                    job(s,kind,e.id,f'{kind}:{e.id}:{u.id}',{'user':u.id})
    e.sent=True

@celery.task(name='flush',autoretry_for=(Exception,),retry_backoff=True,max_retries=4)
def flush():
    with Session.begin() as s:
        events=rows(s,Event,Event.sent==False).order_by(Event.id).limit(150).with_for_update(skip_locked=True).all()
        for e in events:
            enqueue_event(s,e)
            bus.publish('events:'+str(e.business or 0),str(e.id))
        pending=[j.id for j in rows(s,Job,Job.state=='queued',Job.due<=now()).order_by(Job.due).limit(100)]
    for id in pending: run.delay(id)
    bus.setex('sparelink:outbox-heartbeat',45,now().isoformat())

@celery.task(name='schedule')
def schedule():
    if not bus.set('sparelink:schedule-lock',token(),nx=True,ex=15): return
    with Session.begin() as s:
        bucket=int(now().replace(tzinfo=timezone.utc).timestamp())//20
        for r in rows(s,Incident,Incident.state.in_(ACTIVE)):
            job(s,'assess',r.id,f'ladder:{r.id}:{bucket}')
        for o in rows(s,Offer,Offer.availability.in_(['available','unconfirmed']),or_(Offer.expires<=now(),Offer.confirmation<=now())).join(Incident).filter(Incident.state.notin_(ACTIVE)):
            job(s,'expire_offer',o.id,f'offer:{o.id}:{o.version}',{'version':o.version})
        for b in rows(s,Reservation,Reservation.state.in_(['accepted','pending']),Reservation.expires<=now(),Reservation.handover==None):
            job(s,'expire',b.id,f'release:{b.id}')
        for d in rows(s,Document,Document.entity==None,Document.deleted==False,Document.created<now()-timedelta(hours=int(env('ORPHAN_HOURS','24')))):
            job(s,'cleanup',d.id,f'cleanup:{d.id}')
        rows(s,Job,Job.state=='done',Job.kind=='assess',Job.updated<now()-timedelta(days=2)).delete(synchronize_session=False)

    bus.setex('sparelink:schedule-heartbeat',75,now().isoformat())

def execute(s,j):
    if j.kind=='assess':
        advance(s,get(s,Incident,j.ref,True))
    elif j.kind=='expire_offer':
        r=get(s,Incident,get(s,Offer,j.ref).request,True)
        o=get(s,Offer,j.ref,True)
        if o.version==j.payload['version'] and o.availability in ('available','unconfirmed') and min(o.expires,o.confirmation)<=now():
            o.availability='expired'
            o.ranking={'excluded':['expired']}
            snapshot(s,o.supplier,None,o)
            notify(s,r,o.supplier,None,'Offer expired',o)
    elif j.kind=='expire':
        r=get(s,Incident,get(s,Reservation,j.ref).request,True)
        b=get(s,Reservation,j.ref,True)
        if b.state in ('pending','accepted') and b.expires<=now() and not b.handover:
            release(s,r,b,'expired',None,'Agreed window expired')
    elif j.kind=='cleanup':
        d=get(s,Document,j.ref,True)
        if not d.entity:
            storage(d.path,'delete',provider=d.provider)
            d.deleted=True
    elif j.kind=='onboarding_mail':
        b=get(s,Business,j.ref)
        recipient=j.payload.get('email')
        if not recipient: return 'skipped'
        email(recipient,'Onboarding submitted · Verification pending',
            f'Your business onboarding for "{b.name}" has been submitted and is currently pending administrator verification.\n\n'
            f'Status: Submitted (Awaiting Verification)\n'
            f'Your business is not yet verified or approved. Workspace sourcing and messaging features will unlock after an administrator verifies your submission.\n\n'
            f'Review onboarding status: {ORIGIN}/app/onboarding',j.key)
    elif j.kind=='mail':
        t=get(s,Ticket,j.ref,True)
        if t.state!='pending' or t.expires<=now(): return 'skipped'
        url=ORIGIN+'/'+t.purpose+'#'+str(t.id)+'.'+digest(t.secret)
        email(t.email,{'invite':'Team invitation','reset':'Reset password','verify':'Verify email'}[t.purpose],
            'Open this single-use link in your browser: '+url+'\nExpires '+t.expires.isoformat()+' UTC.',j.key)
    else:
        e=get(s,Event,j.ref)
        u=get(s,User,j.payload['user'])
        if u.suspended or not u.preferences.get(j.kind) or not rows(s,Membership,Membership.business==e.business,Membership.user==u.id,Membership.state=='active').first(): return 'skipped'
        if j.kind=='email': email(u.email,'Workspace update','Sign in to review a new notification: '+ORIGIN+'/app/notifications',j.key)
        else:
            if DEMO:
                email(u.email,'Push preview',e.action,j.key)
                return 'done'
            if not (env('PUSH_WEBHOOK') and env('PUSH_SECRET')): raise RuntimeError('Push unavailable')
            httpx.post(env('PUSH_WEBHOOK'),headers={'Authorization':'Bearer '+env('PUSH_SECRET'),'Idempotency-Key':j.key},
                json={'user_id':u.id,'notification_id':e.id,'url':ORIGIN+'/app/notifications'},timeout=8,follow_redirects=False).raise_for_status()
    return 'done'

def perform(s,j):
    try:
        with s.begin_nested():
            j.state=execute(s,j)
            j.error=None
        if j.kind in ('mail','email','onboarding_mail'):
            logger.info('SMTP job %s %s',j.id,j.state)
    except Exception as exc:
        # Provider exception strings can contain addresses or server details.
        j.error=failure_label(exc)
        logger.warning('Job %s (%s) failed: %s',j.id,j.kind,j.error)
        if isinstance(exc,DeliveryUncertain):
            j.state='uncertain'
        elif isinstance(exc,smtplib.SMTPAuthenticationError) or j.attempts>=policy(s)['retries']:
            j.state='failed'
        else:
            j.state='queued'
            j.due=now()+timedelta(seconds=min(3600,10*2**min(j.attempts,10)))

@celery.task(name='run',acks_late=True)
def run(id):
    with Session.begin() as s:
        j=rows(s,Job,Job.id==id,Job.state=='queued',Job.due<=now()).with_for_update(skip_locked=True).first()
        if not j: return
        j.attempts+=1
        if j.kind not in ('mail','email','onboarding_mail'):
            perform(s,j)
            return
        # Commit the claim before SMTP. An interrupted send must be reviewed
        # instead of being replayed by the next flush or broker redelivery.
        j.state='sending'
        j.error=None
    with Session.begin() as s:
        j=get(s,Job,id,True)
        if j.state=='sending':
            perform(s,j)
