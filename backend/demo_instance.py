"""Private per-evaluator application. Only the gateway has the capability to call it."""
import os, sys, threading, time
if os.getenv('SPARELINK_MODE')!='demo': raise RuntimeError('Requires demo supervisor')
from alembic import command
from alembic.config import Config as AlembicConfig
import uvicorn
from app.main import app, JSONResponse
from app.workers import *
from sqlalchemy import event

identities={}
catalog={}
ids={}
def at(minutes):
    return datetime.now(timezone.utc)+timedelta(minutes=minutes)

@event.listens_for(Incident,'before_insert')
def timed_scenario(mapper,connection,incident):
    # One fixed training exercise. All time comparisons still use real UTC.
    if incident.key=='training-timeout' and incident.urgency=='urgent':
        incident.policy={**incident.policy,'urgency':{**incident.policy['urgency'],'urgent':1},'response':1}

def seed(s):
    hashed=ph.hash(token())
    def person(role,name,b=None,roles=None):
        u=add(s,User(name=name,email=role+'@example.com',password=hashed,verified=True,admin=role=='admin'))
        if b: add(s,Membership(user=u.id,business=b.id,roles=roles))
        identities[role]=(u.id,b.id if b else None)
        return Access(s,u,Login(user=u.id,business=b.id if b else None))

    admin_user=person('admin','Alex Reed')
    for name,attribute,unit,value,number in [
        ('Rolling bearings','bore','mm',40,'BR-6208'),('Hydraulic pumps','pressure','bar',210,'HP-210'),
        ('Conveyor motors','power','kW',11,'CM-11'),('Proximity sensors','range','mm',12,'PS-12'),
        ('Control valves','diameter','mm',50,'CV-50')]:
        rules(CategoryEdit(name=name,attributes=[dict(name=attribute,type='number',units={unit:1})]),a=admin_user)
        c=rows(s,Category,Category.name==name).one()
        catalog[number]=dict(category=c.id,manufacturer='Arcfield',number=number,specs={attribute:dict(value=value,unit=unit)})
    catalog['AX-6208']={**catalog['BR-6208'],'manufacturer':'Vela Motion','number':'AX-6208'}
    def org(role,kind,name,person_name,state='verified'):
        b=add(s,Business(name=name,kind=kind,country='India',city='Pune',state=state,
            submitted=now() if state!='draft' else None,
            profile=dict(contact=role+'@example.com',industry='Industrial automation',phone='0000000000',
                discoverable=True,receiving=True,peers=True,timezone='Asia/Kolkata',onboarding_completed=0 if state=='draft' else 8)))
        if state=='draft':
            b.profile={**b.profile,'contact':'','phone':'','industry':'','onboarding_step':0}
        roles=['factory_admin','supplier_admin'] if kind=='both' else ['factory_admin' if kind=='factory' else 'supplier_admin']
        a=person(role,person_name,b,roles)
        site=add(s,Location(business=b.id,name=name+' · Bay 1',address='Sample Industrial Park, Pune',
                            lat=18.60+b.id*.015,lon=73.81,visible=True))
        ids[role]=dict(site=site.id,business=b.id,stock={})
        for c in rows(s,Category): add(s,Specialty(business=b.id,category=c.id))
        a.event('Business '+state,b)
        return a
    buyer=org('factory','factory','Northstar Forging','Mira Vale')
    supplier=org('supplier','supplier','Vela Motion','Sam Ray')
    dealer=org('dealer','dealer','Relay Industrial','Jules Finn')
    dual=org('dual','both','Harbor Works','Ira Sage')
    org('onboarding','factory','Juniper Press','Robin Lake','draft')
    org('applicant','supplier','Quartz Drives','Noah Bay','submitted')
    for role,name in [('maintenance','Ash Dale'),('procurement','Rin Hill'),('technical','Ari Pine'),('inventory','Sky West')]:
        person(role,name,buyer.biz,[role])
    person('staff','Lee Bell',supplier.biz,['supplier_staff'])
    for other,kind in [(supplier,'vendor'),(dual,'peer')]:
        add(s,Link(buyer=buyer.bid,supplier=other.bid,kind=kind,state='approved',share=True))
    for who,a,numbers in [('factory',buyer,['HP-210','PS-12','CV-50']),('supplier',supplier,['AX-6208','CM-11','CV-50']),
                          ('dealer',dealer,['BR-6208','CM-11']),('dual',dual,['BR-6208','PS-12'])]:
        for i,n in enumerate(numbers):
            x=inventory_save(Item(**catalog[n],location=ids[who]['site'],bin='Rack '+str(i+1),quantity=2 if n=='CM-11' else 8+i,
                                  condition='new',visibility='network'),a=a)
            ids[who]['stock'][n]=x.id
    for i,(n,name) in enumerate(zip(list(catalog),['Line 4 · Transfer conveyor','Press 3 · Hydraulic unit',
            'Packing line · Drive','Cell 2 · Sort gate','Wash bay · Flow loop'])):
        m=equipment(Equipment(location=ids['factory']['site'],name=name,manufacturer='Foundry Systems',
                            model='MX-'+str(400+i),criticality='critical'),a=buyer)
        part(Identity(**catalog[n]),m.id,buyer)
        ids['factory'].setdefault('machines',{})[n]=m.id
    reason='Verified against the sample engineering register'
    def request(n,title,pools):
        return report(Breakdown(**catalog[n],title=title,description='Line stopped during shift change',
            occurred=at(-42),deadline=at(180),location=ids['factory']['site'],machine=ids['factory']['machines'][n],
            urgency='critical',severity='critical',quantity=2,conditions=['new'],alternatives='review',
            pools=pools,peer_authorized=True,radius=120,preference='pickup',key='training-seed-'+title),a=buyer)['id']
    def bid(rid,role,a,n):
        target=rows(s,Target,Target.request==rid,Target.supplier==a.bid).one()
        send(target.id,Post(body='Two units are on the shelf. Please confirm the pickup window.'),a)
        return submit(Proposal(**catalog[n],target=target.id,stock=ids[role]['stock'][n],location=ids[role]['site'],
            quantity=2,condition='new',identity_confirmed=True,available=True,price=3400,currency='INR',
            ready=at(5),expires=at(120),confirmation=at(120),arrangement='purchase'),a=a)['id']
    def hold(oid):
        return reserve(Reserve(offer=oid,version=1,quantity=2,terms='Pickup at Bay 1',expires=at(90)),buyer).id
    rid=request('BR-6208','Infeed roller bearing wear',['approved'])
    oid=bid(rid,'supplier',supplier,'AX-6208')
    decide(oid,'approve',Decision(version=1,rules=1,reason=reason),buyer)
    book=hold(oid)
    agreement(book,'accept',Agreement(reason=reason),supplier)
    for action in ('ready','dispatched','in transit','received','inspection pending','accepted'):
        fulfill(book,action,Transfer(reason=reason,quantity=2,condition='good'),
                supplier if action in ('ready','dispatched','in transit') else buyer)
    for action in ('installed','test passed','restored'):
        restoration(book,action,RestorationNote(reason=reason),buyer)
    progress(rid,'close',Reason(reason=reason),buyer)
    ids['completed']=rid
    rid=request('BR-6208','Sorter bearing noise',['approved','local','peer'])
    ids['review']=rid
    bid(rid,'supplier',supplier,'AX-6208')
    bid(rid,'dealer',dealer,'BR-6208')
    support(Support(category='Logistics',request=rid,message='Confirm gate pass for the pickup crew.'),buyer)
    ids['conflict']=[]
    for title in ('Packing motor A','Packing motor B'):
        rid=request('CM-11',title,['approved'])
        ids['conflict'].append(hold(bid(rid,'supplier',supplier,'CM-11')))
    rid=request('CV-50','Cooling circuit leak',['approved'])
    book=hold(bid(rid,'supplier',supplier,'CV-50'))
    agreement(book,'accept',Agreement(reason=reason),supplier)
    fulfill(book,'ready',Transfer(reason='Packed at Bay 1'),supplier)
    request('PS-12','Sort gate sensor drift',['internal','approved','peer','local'])
    issue(s,'invite','trainee@example.com',buyer.bid,['maintenance'])

@app.middleware('http')
async def gate(request,call_next):
    if not hmac.compare_digest(request.headers.get('x-demo-gate','').encode(),env('DEMO_GATE').encode()):
        return JSONResponse({'detail':'Private instance'},403)
    if request.method=='POST' and request.url.path.startswith('/api/'):
        if bus.llen('sparelink:celery')>300: return JSONResponse({'detail':'Worker busy'},429)
        with Session() as s:
            if rows(s,Job,Job.state=='queued').count()>500 or rows(s,Stock).count()>2000:
                return JSONResponse({'detail':'Demo capacity reached. Please reset.'},429)
    return await call_next(request)

@app.post('/control/role/{role}')
def assume(role:str,response:Response,s=DB):
    require(role in identities)
    uid,bid=identities[role]
    u=get(s,User,uid)
    require(u.verified and not u.suspended)
    rows(s,Login,Login.revoked==False).update({'revoked':True})
    raw=token()
    login=add(s,Login(user=uid,business=bid,secret=digest(raw),expires=now()+timedelta(hours=3)))
    a=Access(s,u,login)
    if bid: a.need(verified=False)
    else: a.admin()
    log(s,bid,uid,'Demo identity selected',u,notify=False)
    response.set_cookie('session',raw,httponly=True,secure=SECURE,samesite='strict')
    return identify(a)

@app.get('/control/status')
def status(request:Request,s=DB):
    # The evaluator owns the synthetic mailbox, including pre-login verification links.
    me=session_status(request,s)
    role=next((k for k,v in identities.items() if me and v==(me['user']['id'],me['workspace'])),None)
    inbox=sorted((json.loads(v) for v in bus.hvals('preview')),key=lambda m:m['at'],reverse=True)
    cases={}
    for r in rows(s,Incident,Incident.business==ids['factory']['business'],Incident.key.in_(
            ['training-'+x for x in ('internal','supplier','alternative','timeout','peer')])):
        o=rows(s,Offer,Offer.request==r.id).order_by(Offer.id.desc()).first()
        b=rows(s,Reservation,Reservation.request==r.id).order_by(Reservation.id.desc()).first()
        cases[r.key[9:]]=dict(id=r.id,state=r.state,stages=[p for p in r.policy['order'] if p in r.stages],
            targets={t.pool:dict(id=t.id,state=t.state) for t in rows(s,Target,Target.request==r.id)},
            offer=dict(id=o.id,version=o.version,technical=o.technical,rules=o.assessment.get('rules')) if o else None,
            booking=view(b,'id','state','fulfillment','restoration') if b else None)
    return dict(role=role,inbox=inbox[:40],ids=ids,parts=catalog,cases=cases,
        conflict=[get(s,Reservation,i).state for i in ids['conflict']],
        applicant=get(s,Business,ids['onboarding']['business']).state,
        worker=bool(bus.get('sparelink:outbox-heartbeat')),scheduler=bool(bus.get('sparelink:schedule-heartbeat')))

def ticker():
    # Short lived, generation-local Beat equivalent. Only fixed tasks can be submitted.
    cycle=0
    while True:
        if bus.llen('sparelink:celery')<300:
            flush.delay()
            if cycle%10==0: schedule.delay()
        cycle+=1
        time.sleep(2)

if __name__=='__main__':
    command.upgrade(AlembicConfig('alembic.ini'),'head')
    with Session.begin() as s: seed(s)
    worker=celery.Worker(pool='solo',concurrency=1,loglevel='WARNING',without_mingle=True,without_gossip=True,without_heartbeat=True)
    threading.Thread(target=worker.start,daemon=True).start()
    threading.Thread(target=ticker,daemon=True).start()
    uvicorn.run(app,host='127.0.0.1',port=int(sys.argv[1]),access_log=False,proxy_headers=False)
