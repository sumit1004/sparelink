from collections import Counter
from statistics import mean
from .recovery import *

class Contact(Input):
    name:Name
    business:Name
    email:EmailStr
    phone:Name
    category:Name
    message:str=Field(min_length=1)
    consent:bool

@api.post('/contact')
def contact(p:Contact,s=DB):
    require(p.consent,'Consent required')
    c=add(s,Case(category=p.category,message=p.message,contact=p.model_dump(exclude={'message','category'})))
    log(s,None,None,'Contact enquiry',c)
    return {'message':'Enquiry received · #'+str(c.id)}

class Support(Input):
    category:Name
    message:str=Field(min_length=1)
    request:int|None=None

@api.post('/support')
def support(p:Support,a=Auth):
    a.need(verified=False)
    if p.request:
        r=get(a.s,Incident,p.request)
        require(r.business==a.bid or rows(a.s,Target,Target.request==r.id,Target.supplier==a.bid).first())
    c=add(a.s,Case(business=a.bid,contact={'email':a.user.email},**p.model_dump()))
    a.event('Issue submitted',c)

@api.get('/support')
def cases(a=Auth):
    a.need(verified=False)
    return [view(c,'id','category','request','message','state','resolution','created') for c in rows(a.s,Case,Case.business==a.bid)]

@api.get('/public-content')
def content(s=DB):
    return rows(s,Content,Content.published==True).all()

class Publication(Input):
    kind:Literal['privacy','terms','pricing','faq','contact']
    title:Name
    body:str=Field(min_length=1)
    published:bool=False

@api.post('/admin/content')
def publish(p:Publication,id:int=0,a=Auth):
    a.admin()
    obj=get(a.s,Content,id,True) if id else add(a.s,Content(**p.model_dump()))
    for k,v in p.model_dump().items(): setattr(obj,k,v)
    snapshot(a.s,None,a.uid,obj)
    log(a.s,None,a.uid,'Content updated',obj)

class Issue(Input):
    state:Literal['open','assigned','investigating','resolved','closed']
    notes:str
    resolution:str=''

@api.post('/admin/support/{id}')
def resolve(id:int,p:Issue,a=Auth):
    a.admin()
    c=get(a.s,Case,id,True)
    require(p.state not in ('resolved','closed') or p.resolution,'Record a resolution')
    c.assigned=a.uid
    c.state=p.state
    c.notes=p.notes
    c.resolution=p.resolution
    snapshot(a.s,None,a.uid,c)
    log(a.s,c.business,a.uid,'Support · '+p.state,c)

@api.post('/admin/businesses/{id}/{action}')
def verify(id:int,action:Literal['verify','reject','documents','suspend','reactivate'],p:Reason,a=Auth):
    a.admin()
    b=get(a.s,Business,id,True)
    if action=='reactivate': require(b.state=='suspended')
    elif action=='suspend':
        require(b.state!='suspended')
        rows(a.s,Login,Login.business==id).update({'revoked':True})
    else: require(b.state=='submitted')
    b.state={'verify':'verified','reject':'rejected','documents':'documents requested','suspend':'suspended','reactivate':'submitted'}[action]
    log(a.s,id,a.uid,'Verification · '+b.state,b,info=p.model_dump())
    snapshot(a.s,id,a.uid,b)

@api.post('/admin/users/{id}/{action}')
def user_action(id:int,action:Literal['suspend','reactivate','revoke'],p:Reason,a=Auth):
    a.admin()
    u=get(a.s,User,id,True)
    require(id!=a.uid)
    if action!='revoke': u.suspended=action=='suspend'
    revoke(a.s,id)
    log(a.s,None,a.uid,'User · '+action,u,info=p.model_dump())

class CategoryEdit(Rules):
    name:Name
    archived:bool=False

@api.post('/admin/categories')
def rules(p:CategoryEdit,id:int=0,a=Auth):
    a.admin()
    require(len(p.name)<=150,'Category name exceeds 150 characters')
    require(len(set(x.name for x in p.attributes))==len(p.attributes),'Attribute names must be unique')
    for rule in p.attributes:
        require(rule.type=='number' or not rule.units and rule.match=='exact','Only numeric rules support conversions or ranges')
        require(rule.match!='tolerance' or rule.authority,'Provide tolerance authority')
    c=get(a.s,Category,id,True) if id else add(a.s,Category(name=p.name))
    if id: c.version+=1
    c.name=p.name
    c.archived=p.archived
    c.rules=p.model_dump(include={'attributes','documentation'})
    snapshot(a.s,None,a.uid,c)
    log(a.s,None,a.uid,'Category rules updated',c)
    for r in rows(a.s,Incident,Incident.category==c.id,Incident.state.in_(ACTIVE)):
        job(a.s,'assess',r.id,f'category:{c.id}:{c.version}:{r.id}')

@api.post('/admin/routing')
def routing(p:Policy,a=Auth):
    a.admin()
    p.validate_rules()
    x=rows(a.s,Setting,Setting.name=='routing').with_for_update().first()
    if x: x.version+=1
    else: x=add(a.s,Setting(name='routing'))
    x.value=p.model_dump()
    snapshot(a.s,None,a.uid,x)
    log(a.s,None,a.uid,'Routing policy published',x)

@api.post('/admin/jobs/{id}/retry')
def retry(id:int,a=Auth):
    a.admin()
    j=get(a.s,Job,id,True)
    require(j.state=='failed')
    j.state='queued'
    j.attempts=0
    j.due=now()
    log(a.s,None,a.uid,'Job requeued',j)

@api.get('/admin/{section}')
def admin(section:str,search:str='',page:int=1,a=Auth):
    a.admin()
    s=a.s
    if section=='overview':
        return dict(metrics=dict(businesses=rows(s,Business).count(),verified=rows(s,Business,Business.state=='verified').count(),
            pending_verifications=rows(s,Business,Business.state=='submitted').count(),active_users=rows(s,User,User.suspended==False).count(),
            active_requests=rows(s,Incident,Incident.state.notin_([*FINAL,'draft','unsuccessful'])).count(),responses=rows(s,Offer).count(),
            eligible=sum('score' in o.ranking for o in rows(s,Offer).join(Incident).filter(Incident.state.in_(ACTIVE))),
            active_reservations=rows(s,Reservation,Reservation.state.in_(['pending','accepted'])).count(),
            fulfillment_records=rows(s,Reservation,Reservation.accepted!=None).count(),expired_offers=rows(s,Offer,Offer.availability=='expired').count()),
            activity=rows(s,Event,Event.actor==a.uid).order_by(Event.id.desc()).limit(12).all())
    if section=='audit':
        q=rows(s,Event)
        if search:
            require(not search.isdigit() or len(search)<12,'Search ID too long')
            q=q.filter(or_(Event.action.contains(search,autoescape=True),Event.entity.contains(search,autoescape=True),
                Event.business==int(search) if search.isdigit() else False,Event.actor==int(search) if search.isdigit() else False,Event.request==int(search) if search.isdigit() else False))
        return dict(count=q.count(),items=[dict(**view(e,'id','business','actor','action','entity','ref','request','created'),fields=list(e.info)) for e in q.order_by(Event.id.desc()).offset(max(0,page-1)*30).limit(30)])
    if section=='routing': return dict(current=policy(s),history=rows(s,Revision,Revision.entity==Setting.__tablename__).all())
    if section=='categories': return dict(items=rows(s,Category).all(),history=rows(s,Revision,Revision.entity==Category.__tablename__).all())
    if section=='businesses':
        bs=rows(s,Business).all()
        bids=[b.id for b in bs]
        fmap=docs_map(s,Business,bids)
        lmap={bid:[] for bid in bids}
        if bids:
            for l in rows(s,Location,Location.business.in_(bids)): lmap[l.business].append(l)
        return [dict(**view(b),files=fmap.get(b.id,[]),locations=lmap.get(b.id,[])) for b in bs]
    if section=='users':
        us=rows(s,User).all()
        mmap={u.id:[] for u in us}
        if us:
            for m in rows(s,Membership,Membership.user.in_([u.id for u in us])): mmap[m.user].append(m)
        return [dict(**view(u),memberships=mmap.get(u.id,[])) for u in us]
    if section=='requests': return [view(r,'id','business','urgency','state','deadline','stages','next_run') for r in rows(s,Incident)]
    if section=='reservations': return [view(b,'id','buyer','supplier','request','state','fulfillment','expires','handover','received') for b in rows(s,Reservation)]
    if section=='support':
        cs=rows(s,Case).all()
        hmap={c.id:[] for c in cs}
        if cs:
            for rev in rows(s,Revision,Revision.entity==Case.__tablename__,Revision.ref.in_([c.id for c in cs])): hmap[rev.ref].append(rev)
        return [dict(**view(c),history=hmap.get(c.id,[])) for c in cs]
    if section=='jobs': return [view(j) for j in rows(s,Job,Job.state!='done').order_by(Job.id.desc())]
    if section=='content': return rows(s,Content).all()
    raise HTTPException(404,'Unknown section')

def ratio(a,b):
    return round(100*a/b,1) if b else None

def average(times):
    return round(mean(x.total_seconds()/60 for x in times),1) if times else None

@api.get('/reports')
def reports(side:Literal['buyer','supplier']='buyer',start:date|None=None,end:date|None=None,location:int=0,category:int=0,overview:bool=False,a=Auth):
    a.need(*([] if overview else ['report']))
    s=a.s
    supplier=side=='supplier'
    if supplier: a.need('stock','sell','manage')
    q=filtered(s,a.bid,start,end,location,category)
    if supplier:
        q=rows(s,Incident).join(Target).filter(Target.supplier==a.bid,Target.state!='revoked')
        if start: q=q.filter(Target.created>=start)
        if end: q=q.filter(Target.created<end+timedelta(days=1))
        if category: q=q.filter(Incident.category==category)
        if location: q=q.filter(Incident.id.in_(select(Offer.request).where(Offer.location==location,Offer.supplier==a.bid)))
    requests=q.all()
    active=[r for r in requests if r.state not in (*FINAL,'draft','unsuccessful')]
    req_map={r.id:r for r in requests}
    ids=list(req_map)
    targets=rows(s,Target,Target.request.in_(ids),Target.supplier==a.bid if supplier else True).all() if ids else []
    offers=rows(s,Offer,Offer.request.in_(ids),Offer.supplier==a.bid if supplier else True).all() if ids else []
    bookings=rows(s,Reservation,Reservation.request.in_(ids),Reservation.supplier==a.bid if supplier else True).all() if ids else []
    offer_map={o.id:o for o in offers}
    accepted=[b for b in bookings if b.accepted]
    done=[b for b in accepted if b.state=='fulfilled']
    inspected=[b for b in bookings if b.inspection]
    metrics=dict(pending_reservations=sum(b.state=='pending' for b in bookings),accepted_reservations=sum(b.state=='accepted' for b in bookings))
    if supplier:
        values=Counter()
        for b in done:
            o=offer_map.get(b.offer) or get(s,Offer,b.offer)
            if o.price is not None: values[o.currency]+=o.price*b.quantity
        metrics.update(incoming=len(targets),awaiting_response=sum(t.state in ('sent','reviewed') for t in targets),submitted_offers=len(offers),
            inventory_listings=rows(s,Stock,Stock.business==a.bid,Stock.archived==False).count(),fulfilled_value=dict(values) or None)
    else:
        metrics.update(active_breakdowns=len(active),critical=sum(r.urgency=='critical' or r.severity=='critical' for r in active),
            sourcing=sum(r.state in ACTIVE for r in active),eligible_offers=sum('score' in o.ranking and req_map[o.request].state in ACTIVE for o in offers),
            incoming_parts=sum(bool(b.handover and not b.received) for b in bookings))
    response=[]
    useful=[]
    eligible=[]
    for t in targets:
        os=[o.created for o in offers if o.target==t.id]
        if os: response.append(min(os)-t.created)
    for r in requests:
        good=[o for o in offers if o.request==r.id and o.first_eligible]
        if good:
            useful.append(min(o.created for o in good)-r.created)
            eligible.append(min(o.first_eligible for o in good)-r.created)
    performance=dict(response_rate_pct=ratio(sum(t.state in ('responded','declined') for t in targets),len(targets)),
        response_minutes=average(response),accepted_fulfillment_pct=ratio(len(done),len(accepted)),
        confirmation_accuracy_pct=ratio(len(done),len(inspected)),withdrawn_pct=ratio(sum(o.availability=='withdrawn' for o in offers),len(offers)),
        expired_pct=ratio(sum(o.availability=='expired' for o in offers),len(offers)))
    if not supplier:
        performance.update(first_useful_minutes=average(useful),first_eligible_minutes=average(eligible),eligible_match_pct=ratio(len(eligible),len(ids)),
            handover_pct=ratio(sum(bool(b.handover) for b in bookings),len(bookings)),restoration_minutes=average([r.restored-r.occurred for r in requests if r.restored]),
            estimate_error_minutes=average([abs(b.received-o.eta) for b in bookings if b.received and (o:=offer_map.get(b.offer) or get(s,Offer,b.offer)).eta]))
    vendor_bids=list({t.supplier for t in targets})
    vendor_names={b.id:b.name for b in rows(s,Business,Business.id.in_(vendor_bids))} if vendor_bids else {}
    vendors=[]
    for bid in vendor_bids:
        group=[t for t in targets if t.supplier==bid]
        vendors.append(dict(name=vendor_names.get(bid),requests=len(group),responses=sum(t.state=='responded' for t in group),fulfilled=sum(b.supplier==bid for b in done)))
    failed_ids=[r.id for r in requests if r.state=='unsuccessful']
    fail_event_map={}
    if not supplier and failed_ids:
        for e in rows(s,Event,Event.request.in_(failed_ids),Event.business==a.bid).order_by(Event.id.desc()):
            fail_event_map.setdefault(e.request,e)
    failures=[] if supplier else [dict(request=r.id,reason=(e.info.get('reason') or e.action) if (e:=fail_event_map.get(r.id)) else None) for r in requests if r.state=='unsuccessful']
    return dict(metrics=metrics,performance=performance,vendors=vendors,failures=failures,
        trends=[dict(date=k,count=v) for k,v in sorted(Counter(x.created.strftime('%Y-%m') for x in (targets if supplier else requests)).items())],
        pools=Counter(t.pool for t in targets),urgency=Counter(r.urgency for r in active),
        deadlines=[dict(request=b.request,deadline=b.expires) for b in bookings if b.state in ('accepted','pending') and not b.handover] if supplier else [view(r,'id','title','deadline') for r in sorted(active,key=lambda x:x.deadline)],
        activity=rows(s,Event,Event.business==a.bid).order_by(Event.id.desc()).limit(12).all())
