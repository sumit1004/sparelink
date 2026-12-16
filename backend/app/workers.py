"""MySQL-backed job queue. Beat wakes the dispatcher, Redis carries refresh signals."""
import smtplib, ssl
from email.message import EmailMessage
from celery import Celery
from .operations import *

celery=Celery('sparelink',broker=REDIS)
celery.conf.update(timezone='UTC',task_ignore_result=True,worker_prefetch_multiplier=1,
    beat_schedule={'outbox':{'task':'flush','schedule':2.0},'schedule':{'task':'schedule','schedule':20.0}})

def enqueue_event(s,e):
    if e.notify and e.business:
        for u in rows(s,User,User.suspended==False).join(Membership).filter(Membership.business==e.business,Membership.state=='active'):
            for kind in ('email','push'):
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

@celery.task(name='schedule')
def schedule():
    with Session.begin() as s:
        bucket=int(now().replace(tzinfo=timezone.utc).timestamp())//20
        for r in rows(s,Incident,Incident.state.in_(ACTIVE)):
            job(s,'assess',r.id,f'ladder:{r.id}:{bucket}')
        for o in rows(s,Offer,Offer.availability.in_(['available','unconfirmed']),or_(Offer.expires<=now(),Offer.confirmation<=now())).join(Incident).filter(Incident.state.notin_(ACTIVE)):
            job(s,'expire_offer',o.id,f'offer:{o.id}:{o.version}',{'version':o.version})
        for b in rows(s,Reservation,Reservation.state.in_(['accepted','pending']),Reservation.expires<=now(),Reservation.handover==None):
            job(s,'expire',b.id,f'release:{b.id}')
        for d in rows(s,Document,Document.entity==None,Document.created<now()-timedelta(hours=int(env('ORPHAN_HOURS','24')))):
            job(s,'cleanup',d.id,f'cleanup:{d.id}')
        rows(s,Job,Job.state=='done',Job.kind=='assess',Job.updated<now()-timedelta(days=2)).delete(synchronize_session=False)

def email(to,subject,text,key):
    if not mail(): raise RuntimeError('Mail unavailable')
    msg=EmailMessage()
    msg['From']=env('SMTP_FROM')
    msg['To']=to
    msg['Subject']='SpareLink · '+subject
    msg['Message-ID']='<'+digest(key)+'@sparelink.local>'
    msg.set_content(text)
    with smtplib.SMTP(env('SMTP_HOST'),int(env('SMTP_PORT','587')),timeout=12) as client:
        client.starttls(context=ssl.create_default_context())
        if env('SMTP_USER'): client.login(env('SMTP_USER'),env('SMTP_PASSWORD'))
        if client.send_message(msg): raise RuntimeError('Recipient refused')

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
            storage(d.path,'delete')
            s.delete(d)
    elif j.kind=='mail':
        t=get(s,Ticket,j.ref)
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
            if not (env('PUSH_WEBHOOK') and env('PUSH_SECRET')): raise RuntimeError('Push unavailable')
            httpx.post(env('PUSH_WEBHOOK'),headers={'Authorization':'Bearer '+env('PUSH_SECRET'),'Idempotency-Key':j.key},
                json={'user_id':u.id,'notification_id':e.id,'url':ORIGIN+'/app/notifications'}).raise_for_status()
    return 'done'

@celery.task(name='run',acks_late=True)
def run(id):
    with Session.begin() as s:
        j=rows(s,Job,Job.id==id,Job.state=='queued',Job.due<=now()).with_for_update(skip_locked=True).first()
        if not j: return
        j.attempts+=1
        try:
            with s.begin_nested():
                j.state=execute(s,j)
                j.error=None
        except Exception as exc:
            j.error=type(exc).__name__
            j.due=now()+timedelta(seconds=min(3600,10*2**j.attempts))
            if j.attempts>=policy(s)['retries']: j.state='failed'
