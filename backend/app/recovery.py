from .sourcing import *

class Reserve(Input):
    offer:int
    version:int
    quantity:Qty
    terms:Name
    expires:datetime

@api.post('/reservations')
def reserve(p:Reserve,a=Auth):
    a.need('buy')
    s=a.s
    r=a.own(Incident,get(s,Offer,p.offer).request,True)
    require(r.state in ACTIVE,'Request is not sourcing',409)
    o=get(s,Offer,p.offer,True)
    refresh(s,r)
    require(o.version==p.version and 'score' in o.ranking and r.details['quantity']<=p.quantity<=o.quantity,'Check eligibility, revision and quantity',409)
    require(now()<utc(p.expires)<=min(o.expires,o.confirmation),'Expiry exceeds confirmed availability')
    b=add(s,Reservation(request=r.id,offer=o.id,buyer=a.bid,supplier=o.supplier,quantity=p.quantity,expires=utc(p.expires),
        terms=dict(agreement=p.terms,offer=o.details,version=o.version,managed=bool(o.stock))))
    r.state='reservation pending'
    notify(s,r,o.supplier,a.uid,'Reservation requested',b)
    return b

def release(s,r,b,state,actor,reason):
    if b.held:
        o=get(s,Offer,b.offer)
        x=get(s,Stock,o.stock,True)
        movement(s,x,actor,0,-b.quantity,'Release #'+str(b.id))
        b.held=False
    b.state=state
    o=get(s,Offer,b.offer)
    o.availability='expired' if state=='expired' else 'withdrawn'
    r.state='sourcing'
    r.next_run=now()
    notify(s,r,b.supplier,actor,'Reservation '+state,b,dict(reason=reason))
    advance(s,r,actor=actor)

def locked(a,id):
    r=get(a.s,Incident,get(a.s,Reservation,id).request,True)
    b=get(a.s,Reservation,id,True)
    reservation_access(a,b)
    return r,b

class Agreement(Reason):
    expires:datetime|None=None

@api.post('/reservations/{id}/{action}')
def agreement(id:int,action:Literal['accept','reject','cancel','release'],p:Agreement,a=Auth):
    r,b=locked(a,id)
    s=a.s
    if a.bid==b.supplier and (action in ('accept','reject') or a.bid!=b.buyer): a.need('stock','sell')
    else: a.need('buy')
    if action=='accept':
        require(b.supplier==a.bid)
        if b.state=='accepted' and b.accepted: return b
    require(b.state in ('pending','accepted') and not b.handover and b.expires>now(),'Reservation is no longer changeable',409)
    if action!='accept':
        if action=='reject': require(b.supplier==a.bid and b.state=='pending')
        release(s,r,b,'rejected' if action=='reject' else 'cancelled',a.uid,p.reason)
        return b
    require(b.supplier==a.bid and b.state=='pending' and get(s,Business,b.buyer).state=='verified')
    o=get(s,Offer,b.offer,True)
    if o.stock:
        x=a.own(Stock,o.stock,True)
    assess(s,r,o)
    require(not blockers(s,r,o) and o.version==b.terms['version'],'Offer no longer eligible',409)
    if p.expires: require(utc(p.expires)==b.expires,'Expiry must match the agreed request. Reject and request revised terms to change it.')
    if o.stock:
        movement(s,x,a.uid,0,b.quantity,'Allocation #'+str(id))
        b.held=True
    b.state='accepted'
    b.accepted=now()
    b.terms={**b.terms,'supplier_confirmation':p.reason}
    r.state='reserved'
    notify(s,r,b.supplier,a.uid,'Reservation accepted',b)
    return b

@api.get('/reservations')
@api.get('/fulfillments')
def reservations(side:Literal['buyer','supplier']='buyer',a=Auth):
    a.need()
    if side=='supplier': a.need('sell','stock','manage')
    items=rows(a.s,Reservation,getattr(Reservation,side)==a.bid).order_by(Reservation.id.desc()).all()
    if not items: return []
    offers={o.id:o for o in rows(a.s,Offer,Offer.id.in_({b.offer for b in items}))}
    sups={x.id:x.name for x in rows(a.s,Business,Business.id.in_({b.supplier for b in items}))}
    bdocs={b.id:[] for b in items}
    for d in rows(a.s,Document,Document.entity==Reservation.__tablename__,Document.ref.in_([b.id for b in items])):
        if a.bid==b.buyer or d.version==1: bdocs[d.ref].append(view(d))
    bevents={b.id:[] for b in items}
    for e in rows(a.s,Event,Event.entity==Reservation.__tablename__,Event.ref.in_([b.id for b in items]),Event.business==a.bid).order_by(Event.id):
        bevents[e.ref].append(e)
    return [dict(**view(b),source=sups[b.supplier],part=offers[b.offer].details['number'],files=bdocs[b.id],history=bevents[b.id]) for b in items]

class Transfer(Reason,Files):
    quantity:int|None=Field(None,ge=0)
    condition:str=''
    tracking:str=''
    transport:str=''

STEPS={'ready':('awaiting preparation',),'collection arranged':('ready',),'dispatched':('ready','collection arranged'),
    'handed over':('ready','collection arranged'),'in transit':('dispatched',),'received':('handed over','dispatched','in transit'),
    'inspection pending':('received',),'accepted':('inspection pending',),'rejected':('inspection pending',)}

@api.post('/fulfillments/{id}/{action}')
def fulfill(id:int,action:str,p:Transfer,a=Auth):
    r,b=locked(a,id)
    require(action in STEPS and b.fulfillment in STEPS[action] and b.state=='accepted' and (b.handover or b.expires>now()),'Invalid fulfillment transition',409)
    if action in ('collection arranged','received','inspection pending','accepted','rejected'):
        a.need('buy','stock','maintain')
        require(a.bid==b.buyer)
    else:
        a.need('sell','stock')
        require(a.bid==b.supplier)
    b.fulfillment=action
    r.state='fulfillment in progress'
    if action in ('dispatched','handed over'):
        b.handover=now()
        get(a.s,Offer,b.offer).availability='unavailable'
        if b.held:
            x=a.own(Stock,get(a.s,Offer,b.offer).stock,True)
            movement(a.s,x,a.uid,-b.quantity,-b.quantity,'Handover #'+str(id))
            b.held=False
    if action in ('received','inspection pending'):
        r.state='received'
        if action=='received': b.received=now()
    if action in ('accepted','rejected'):
        require(p.quantity is not None and p.condition,'Record count and condition')
        require(action=='rejected' or p.quantity==b.quantity,'Record discrepancy as rejection')
        b.inspection=p.model_dump()
        b.state='fulfilled' if action=='accepted' else 'rejected'
        r.state='restoration pending' if action=='accepted' else 'unsuccessful'
    bind(a,p.files,b)
    notify(a.s,r,b.supplier,a.uid,'Fulfillment · '+action,b,p.model_dump(exclude={'files'}))

class RestorationNote(Reason,Files): pass

@api.post('/restorations/{id}/{action}')
def restoration(id:int,action:Literal['installed','installation failed','test passed','test failed','restored','not restored'],p:RestorationNote,a=Auth):
    a.need('maintain')
    r,b=locked(a,id)
    require(b.buyer==a.bid and b.state=='fulfilled' and r.state=='restoration pending')
    allowed={'pending':['installed','installation failed'],'installed':['test passed','test failed'],'test passed':['restored','not restored']}
    require(action in allowed.get(b.restoration,[]),'Record installation and successful testing before restoration')
    b.restoration=action
    if action=='restored':
        r.restored=now()
        r.state='restored'
    if action in ('installation failed','test failed','not restored'): r.state='unsuccessful'
    bind(a,p.files,b,2)
    a.event('Restoration · '+action,b,r.id,p.model_dump())

@api.get('/restorations')
def restorations(a=Auth):
    return [b for b in reservations('buyer',a) if b['received']]

@api.get('/conversations')
def conversations(a=Auth):
    a.need()
    q=a.s.query(Target,Incident).join(Incident).filter(Target.state!='revoked')
    allowed=Incident.business==a.bid
    if a.permissions.intersection({'sell','stock','manage'}): allowed=or_(allowed,Target.supplier==a.bid)
    pairs=q.filter(allowed).all()
    if not pairs: return []
    buyers={r.business for _,r in pairs}
    all_biz=buyers|{t.supplier for t,_ in pairs}
    biz_map={b.id:b for b in rows(a.s,Business,Business.id.in_(all_biz))}
    links_by_buyer={}
    for l in rows(a.s,Link,or_(Link.buyer.in_(buyers),Link.supplier.in_(buyers))):
        for b in buyers:
            if b in (l.buyer,l.supplier): links_by_buyer.setdefault(b,[]).append(l)
    visible=[(t,r) for t,r in pairs if a.bid==r.business or live_access(a.s,r,t,links_by_buyer.get(r.business,[]),biz_map.get(t.supplier))]
    if not visible: return []
    seen=read_ids(a,'message')
    msg_q=a.s.query(Message.target,func.count(Message.id)).filter(Message.target.in_([t.id for t,_ in visible]),Message.actor!=a.uid)
    if seen: msg_q=msg_q.filter(Message.id.notin_(seen))
    unread_map=dict(msg_q.group_by(Message.target).all())
    return [dict(id=t.id,request=t.request,title=r.title,pool=t.pool,request_state=r.state,target_state=t.state,
        name=biz_map[t.supplier if a.bid==r.business else r.business].name,
        unread=unread_map.get(t.id,0)) for t,r in visible]

def read_ids(a,entity):
    return [x.ref for x in rows(a.s,Read,Read.user==a.uid,Read.entity==entity)]

def mark(a,entity,ids):
    from sqlalchemy.dialects.mysql import insert
    for ref in ids:
        stmt=insert(Read).values(user=a.uid,entity=entity,ref=ref)
        a.s.execute(stmt.on_duplicate_key_update(ref=ref))

@api.get('/messages/{id}')
def messages(id:int,a=Auth):
    target_access(a,get(a.s,Target,id))
    return [dict(**view(m),sender=get(a.s,User,m.actor).name,files=docs(a.s,m)) for m in rows(a.s,Message,Message.target==id).order_by(Message.id)]

class Post(Files):
    body:str=Field(min_length=1,max_length=4000)

@api.post('/messages/{id}')
def send(id:int,p:Post,a=Auth):
    t=get(a.s,Target,id)
    r=target_access(a,t)
    require(r.state not in FINAL and live_access(a.s,r,t))
    m=add(a.s,Message(business=a.bid,target=id,actor=a.uid,body=p.body))
    bind(a,p.files,m)
    notify(a.s,r,t.supplier,a.uid,'New message',m,{'target':id})

@api.post('/messages/{id}/read')
def seen(id:int,a=Auth):
    target_access(a,get(a.s,Target,id))
    mark(a,'message',[m.id for m in rows(a.s,Message,Message.target==id)])

@api.get('/notifications')
def notifications(a=Auth):
    a.need(verified=False)
    seen=read_ids(a,'event')
    return [dict(**view(e),read=e.id in seen,side='buyer' if e.request and get(a.s,Incident,e.request).business==a.bid else 'supplier') for e in rows(a.s,Event,Event.business==a.bid,Event.notify==True).order_by(Event.id.desc())]

@api.post('/notifications/{id}/read')
def mark_seen(id:int,a=Auth):
    a.need(verified=False)
    mark(a,'event',[e.id for e in rows(a.s,Event,Event.business==a.bid,Event.notify==True,Event.id==id if id else True)])
