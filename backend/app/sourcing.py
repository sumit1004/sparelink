from .engine import *
from datetime import date

class Breakdown(Identity,Files):
    title:Name
    location:int
    machine:int
    description:str=Field(min_length=1)
    occurred:datetime
    deadline:datetime
    urgency:Name
    severity:Literal['low','moderate','high','critical']
    impact:str=''
    reference:str=''
    quantity:Qty
    conditions:list[Condition]=Field(min_length=1)
    exact:bool=False
    alternatives:Literal['none','documented','review']
    pools:list[Pool]=Field(min_length=1)
    suppliers:list[int]=[]
    radius:int=Field(ge=1)
    peer_authorized:bool=False
    preference:Literal['pickup','delivery','either']
    constraints:str=''
    notes:str=''
    key:str=Field(min_length=12,max_length=80)
    draft:bool=False

@api.post('/breakdowns')
def report(p:Breakdown,id:int=0,a=Auth):
    a.need('maintain','buy')
    s=a.s
    require(a.biz.kind in ('factory','both'))
    existing=rows(s,Incident,Incident.business==a.bid,Incident.key==p.key).first()
    if existing: return dict(id=existing.id)
    m=a.own(Machine,p.machine)
    require(not m.archived and m.location==loc(a,p.location).id,'Machine must belong to the selected location')
    require(not get(s,Category,p.category).archived,'Category unavailable')
    rules=policy(s,a.biz)
    require(p.urgency in rules['urgency'] and set(p.pools)<=set(rules['order']) and p.radius<=rules['radius'],'Check urgency, source pools and radius policy')
    require('peer' not in p.pools or p.peer_authorized,'Authorize peer sharing or remove the peer pool')
    require(utc(p.occurred)<=now()<utc(p.deadline),'Occurrence must be in the past and deadline in the future')
    values=p.model_dump(include={'title','severity','urgency','machine','location','category','key'})
    values.update(occurred=utc(p.occurred),deadline=utc(p.deadline),policy=rules,details=p.model_dump(mode='json',exclude={'key','files','draft'}))
    if id:
        r=a.own(Incident,id,True)
        snapshot(s,a.bid,a.uid,r)
        require(r.state in (*ACTIVE,'draft','unsuccessful') and not p.draft,'Revision unavailable')
        for k,v in values.items(): setattr(r,k,v)
        bind(a,p.files,r,r.version+1)
        restart(s,r,a.uid)
    else:
        r=add(s,Incident(business=a.bid,owner=a.uid,**values,state='draft' if p.draft else 'submitted'))
        bind(a,p.files,r)
        snapshot(s,a.bid,a.uid,r)
        if not p.draft:
            r.next_run=now()
            advance(s,r,actor=a.uid)
    a.event('Requirements revised' if id else 'Breakdown recorded',r,r.id,{'version':r.version})
    return dict(id=r.id)

def filtered(s,bid,start=None,end=None,location=0,category=0):
    q=rows(s,Incident,Incident.business==bid)
    if start: q=q.filter(Incident.created>=start)
    if end: q=q.filter(Incident.created<end+timedelta(days=1))
    if location: q=q.filter(Incident.location==location)
    if category: q=q.filter(Incident.category==category)
    return q

@api.get('/breakdowns')
def breakdowns(search:str='',state:str='',urgency:str='',location:int=0,machine:int=0,start:date|None=None,end:date|None=None,
        sort:str='-created',page:int=1,export:bool=False,a=Auth):
    a.need()
    q=filtered(a.s,a.bid,start,end,location)
    if search: q=q.filter(Incident.title.contains(search,autoescape=True))
    if machine: q=q.filter(Incident.machine==machine)
    if urgency: q=q.filter(Incident.urgency==urgency)
    if state: q=q.filter(Incident.state==state)
    col=sort.lstrip('-')
    require(col in ('id','created','title','deadline','state','urgency','severity','machine','location','owner') and page>0)
    field=getattr(Incident,col)
    count=q.count()
    q=q.order_by(field.desc() if sort.startswith('-') else field,Incident.id)
    if not export: q=q.offset((page-1)*20).limit(20)
    return dict(count=count,items=[dict(**view(r,'id','title','severity','urgency','deadline','created','state','machine','location'),
        owner=get(a.s,User,r.owner).name,eligible=sum('score' in o.ranking for o in rows(a.s,Offer,Offer.request==r.id)) if r.state in ACTIVE else 0) for r in q])

def offer_view(s,o,buyer=True):
    loc=get(s,Location,o.location)
    info=view(o)
    if buyer:
        info.pop('stock')
        info['managed']=bool(o.stock)
        if get(s,Incident,o.request).state not in ACTIVE:
            info['ranking']={'excluded':['request no longer sourcing']}
    else: info.pop('ranking')
    return dict(**info,actionable=get(s,Incident,o.request).state in ACTIVE and get(s,Target,o.target).state!='revoked',source=get(s,Business,o.supplier).name,pickup=view(loc) if loc.visible or o.supplier==get(s,Incident,o.request).business else None,
        files=docs(s,o,o.version),reviewer_name=get(s,User,o.reviewer).name if o.reviewer else None)

def offers_for(s,r):
    result=[offer_view(s,o) for o in rows(s,Offer,Offer.request==r.id)]
    return sorted(result,key=lambda x:({'on time':0,'unknown':1,'expected late':2}.get(x['ranking'].get('deadline'),3),-(x['ranking'].get('score') or 0)))

@api.get('/breakdowns/{id}')
def breakdown(id:int,a=Auth):
    a.need()
    r=a.own(Incident,id)
    s=a.s
    return dict(**view(r),machine_name=get(s,Machine,r.machine).name,site=get(s,Location,r.location).name,files=docs(s,r,r.version),
        minutes=round(((r.restored or now())-r.occurred).total_seconds()/60),offers=offers_for(s,r),
        targets=[dict(**view(t),name=get(s,Business,t.supplier).name) for t in rows(s,Target,Target.request==id)],
        reservations=rows(s,Reservation,Reservation.request==id).all(),
        versions=[dict(**view(v),documents=docs(s,r,v.version)) for v in rows(s,Revision,Revision.entity==Incident.__tablename__,Revision.ref==id)],
        activity=rows(s,Event,Event.business==a.bid,Event.request==id).order_by(Event.id.desc()).all())

class Reason(Input):
    reason:Name

@api.post('/breakdowns/{id}/{action}')
def progress(id:int,action:Literal['escalate','resume','cancel','close','stop'],p:Reason,a=Auth):
    a.need('buy','maintain')
    r=a.own(Incident,id,True)
    if action=='close':
        require(r.state=='restored')
        r.state='closed'
    elif action=='resume':
        require(r.state=='unsuccessful')
        restart(a.s,r,a.uid)
    elif action=='stop':
        a.need('buy')
        require(r.state in ACTIVE and r.state=='eligible offers available')
        r.next_run=None
        for t in rows(a.s,Target,Target.request==id,Target.state.in_(['sent','reviewed'])): t.state='revoked'
    elif action=='cancel':
        require(r.state in (*ACTIVE,'draft','unsuccessful'),'Cancel the reservation first')
        r.state='cancelled'
        r.next_run=None
        for t in rows(a.s,Target,Target.request==id):
            t.state='revoked'
            log(a.s,t.supplier,a.uid,'Request cancelled',t,id)
        for o in rows(a.s,Offer,Offer.request==id):
            o.ranking={'excluded':['cancelled']}
            if o.availability in ('available','unconfirmed'): o.availability='withdrawn'
    else:
        a.need('buy')
        require(r.state in ACTIVE)
        advance(a.s,r,True,a.uid)
    a.event('Request · '+action,r,id,p.model_dump())

def incoming(a,t):
    r=get(a.s,Incident,t.request)
    allowed=('category','manufacturer','number','quantity','conditions','specs','exact','alternatives','preference','constraints','notes','urgency','deadline')
    return dict(**view(t),confirmation_minutes=r.policy['confirmation'],buyer=get(a.s,Business,r.business).name,request_state=r.state,respond_by=t.deadline,
        requirement={k:r.details[k] for k in allowed},files=docs(a.s,r,t.version),offers=[offer_view(a.s,o,False) for o in rows(a.s,Offer,Offer.target==t.id)])

@api.get('/sourcing-targets')
def targets(a=Auth):
    a.need('stock','sell','manage')
    return [incoming(a,t) for t in rows(a.s,Target,Target.supplier==a.bid,Target.state!='revoked').order_by(Target.id.desc())]

@api.post('/sourcing-targets/{id}/{action}')
def respond(id:int,action:Literal['review','decline'],p:Reason,a=Auth):
    a.need('stock','sell')
    t=get(a.s,Target,id)
    r=get(a.s,Incident,t.request,True)
    t=get(a.s,Target,id,True)
    require(t.supplier==a.bid and r.state in ACTIVE and t.state in ('sent','reviewed') and t.deadline>now())
    t.state='reviewed' if action=='review' else 'declined'
    t.reason=p.reason
    notify(a.s,r,a.bid,a.uid,'Request '+t.state,t)

class Proposal(Identity,Files):
    target:int
    stock:int|None=None
    location:int
    quantity:Qty
    condition:Condition
    price:Decimal|None=Field(None,ge=0,max_digits=18,decimal_places=4)
    currency:str=Field('',pattern='^([A-Z]{3})?$')
    components:str=''
    identity_confirmed:bool
    available:bool
    ready:datetime
    eta:datetime|None=None
    earliest:datetime|None=None
    expires:datetime
    confirmation:datetime
    documentation:bool=False
    notes:str=''
    arrangement:Literal['purchase','internal transfer','loan']

@api.post('/offers')
def submit(p:Proposal,id:int=0,a=Auth):
    a.need('sell','stock')
    s=a.s
    t=get(s,Target,p.target)
    r=get(s,Incident,t.request,True)
    t=get(s,Target,p.target,True)
    require(t.supplier==a.bid and r.state in ACTIVE and r.version==t.version and t.state in ('sent','reviewed','responded') and t.deadline>now(),'Response window closed',409)
    require(get(s,Business,r.business).state=='verified')
    require(not get(s,Category,p.category).archived)
    loc(a,p.location)
    if t.pool=='internal': require(p.stock and p.arrangement=='internal transfer','Select internal stock and transfer')
    else: require(p.arrangement!='internal transfer')
    if p.arrangement=='loan': require(t.pool=='peer')
    if p.price is not None: require(p.currency,'Currency required')
    if p.arrangement=='purchase': require(p.price is not None,'Enter a unit price')
    if p.stock:
        x=a.own(Stock,p.stock,True)
        part=a.own(Part,x.part)
        require(not x.archived and x.quantity-x.reserved>=p.quantity and x.location==p.location and p.condition==x.condition and all(getattr(part,k)==v for k,v in p.model_dump(include={'category','manufacturer','number','specs'}).items()),'Match the selected listing and free quantity')
        require(t.pool=='internal' or x.visibility=='network' or x.visibility==t.pool,'Inventory visibility prevents this offer')
        if p.available: x.confirmed=now()
    if p.eta: require(utc(p.eta)>=utc(p.ready),'Delivery must follow readiness')
    if p.earliest: require(p.eta and utc(p.ready)<=utc(p.earliest)<=utc(p.eta),'Invalid estimate range')
    require(min(utc(p.expires),utc(p.confirmation))>now() and utc(p.confirmation)<=now()+timedelta(minutes=r.policy['confirmation']),'Check validity and maximum confirmation duration')
    data=p.model_dump(include={'target','location','category','quantity','price','currency','stock'})
    data.update(ready=utc(p.ready),eta=utc(p.eta) if p.eta else None,expires=utc(p.expires),confirmation=utc(p.confirmation),
        confirmed=now() if p.available else None,details=p.model_dump(mode='json',exclude={'files','stock'}),
        availability='available' if p.available else 'unconfirmed',evidence='evidence submitted' if p.files else 'supplier claimed' if p.available else 'not submitted')
    if id:
        o=get(s,Offer,id,True)
        require(o.target==t.id and o.supplier==a.bid and o.availability!='withdrawn')
        snapshot(s,a.bid,a.uid,o)
        o.version+=1
        for k,v in data.items(): setattr(o,k,v)
    else: o=add(s,Offer(request=r.id,supplier=a.bid,**data))
    bind(a,p.files,o,o.version)
    t.state='responded'
    refresh(s,r)
    notify(s,r,a.bid,a.uid,'Offer revised' if id else 'Offer submitted',o,{'target':t.id})
    return offer_view(s,o,False)

@api.get('/offers')
def my_offers(a=Auth):
    a.need('sell','stock')
    return [dict(**offer_view(a.s,o,False),selection=(b.state if (b:=rows(a.s,Reservation,Reservation.offer==o.id).order_by(Reservation.id.desc()).first()) else None),request_state=get(a.s,Incident,o.request).state) for o in rows(a.s,Offer,Offer.supplier==a.bid).order_by(Offer.id.desc())]

@api.get('/rankings/{id}')
def rankings(id:int,a=Auth):
    a.need()
    return offers_for(a.s,a.own(Incident,id))

@api.get('/assessments')
def assessments(a=Auth):
    a.need('review','buy')
    return [dict(**offer_view(a.s,o),requirement=r.details) for o,r in a.s.query(Offer,Incident).join(Incident).filter(Incident.business==a.bid)]

@api.get('/offers/{id}/history')
def history(id:int,a=Auth):
    o=get(a.s,Offer,id)
    r=target_access(a,get(a.s,Target,o.target))
    return dict(files=docs(a.s,o),versions=[{k:v for k,v in x.snapshot.items() if k not in ('stock','ranking')} for x in rows(a.s,Revision,Revision.entity==Offer.__tablename__,Revision.ref==id)],
        events=rows(a.s,Event,Event.business==a.bid,Event.entity==Offer.__tablename__,Event.ref==id).all())

class Decision(Reason,Files):
    version:int

@api.post('/approvals/{id}/{action}')
@api.post('/offers/{id}/{action}')
def decide(id:int,action:Literal['approve','reject','review','evidence','inspect','withdraw','unavailable'],p:Decision,a=Auth):
    s=a.s
    r=get(s,Incident,get(s,Offer,id).request,True)
    o=get(s,Offer,id,True)
    require(r.state in ACTIVE and o.version==p.version and get(s,Target,o.target).version==r.version,'Offer changed or request inactive',409)
    assess(s,r,o)
    if action in ('withdraw','unavailable'):
        a.need('sell','stock')
        require(o.supplier==a.bid)
        o.availability='withdrawn' if action=='withdraw' else 'unavailable'
    else:
        require(r.business==a.bid)
        if action in ('approve','reject'):
            a.need('review')
            require(o.technical=='review required' and not blockers_except_review(o),'Only reviewable candidates can be decided')
            o.technical='eligible' if action=='approve' else 'rejected'
            o.reviewer=a.uid
            o.decision=p.reason
        elif action=='inspect':
            a.need('review','stock')
            require(a.bid!=o.supplier,'Self-inspection is not independent')
            o.evidence='independently inspected'
            bind(a,p.files,o,o.version)
        else:
            a.need('buy','maintain')
            if action=='review': require(o.technical=='review required')
    snapshot(s,o.supplier,a.uid,o)
    notify(s,r,o.supplier,a.uid,'Offer · '+action,o,dict(reason=p.reason,version=o.version))
    refresh(s,r)

def blockers_except_review(o):
    return o.assessment['conflicts'] or o.assessment['missing']
