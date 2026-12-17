"""Deterministic decision support. All orchestration runs with the incident row locked."""
from decimal import Decimal
from .assets import *

ACTIVE=('submitted','sourcing','awaiting technical review','eligible offers available')
FINAL=('closed','restored','cancelled')
class AttributeRule(Input):
    name:Name
    type:Literal['number','text','boolean']
    mandatory:bool=True
    critical:bool=True
    units:dict[str,Annotated[float,Field(gt=0)]]={}
    match:Literal['exact','minimum','maximum','tolerance']='exact'
    tolerance:float=Field(0,ge=0)
    authority:str=''

class Rules(Input):
    attributes:list[AttributeRule]
    documentation:bool=False

def clean(x):
    return str(x).strip().casefold()

def attribute(rule,left,right):
    def convert(x):
        v=x['value']
        if v is None or v=='': raise ValueError()
        if rule['type']=='number':
            unit=x.get('unit','')
            factor=rule['units'][unit] if rule['units'] else {'':1}[unit]
            n=Decimal(str(v))
            if not n.is_finite() or abs(n.adjusted())>100: raise ValueError()
            return n*Decimal(str(factor))
        if rule['type']=='boolean':
            if not isinstance(v,bool): raise ValueError()
            return v
        if not isinstance(v,str) or not clean(v): raise ValueError()
        return clean(v)
    try:
        x,y=convert(left),convert(right)
        method=rule['match']
        ok=y>=x if method=='minimum' else y<=x if method=='maximum' else abs(y-x)<=Decimal(str(rule['tolerance'])) if method=='tolerance' else y==x
        return 'match' if ok else 'conflict' if rule['critical'] or rule['mandatory'] else 'review'
    except (KeyError,ValueError,ArithmeticError,TypeError):
        return 'missing or invalid' if rule['mandatory'] else 'optional data absent'

def assess(s,r,o):
    need=r.details
    have=o.details
    cat=get(s,Category,r.category)
    missing=[]
    conflicts=[]
    results={}
    for rule in cat.rules['attributes']:
        key=rule['name']
        outcome=attribute(rule,need['specs'].get(key),have['specs'].get(key))
        results[key]=outcome
        if outcome=='conflict': conflicts.append(key)
        if outcome=='missing or invalid': missing.append(key)
    exact=all(clean(need[k])==clean(have[k]) for k in ('manufacturer','number'))
    if o.category!=r.category or cat.archived: conflicts.append('category')
    if have['condition'] not in need['conditions']: conflicts.append('condition')
    if not exact and (need['exact'] or need['alternatives']=='none'): conflicts.append('identity required')
    documented=have.get('documentation') and any(x['mime']=='application/pdf' and x['business']==o.supplier for x in docs(s,o,o.version))
    if (cat.rules['documentation'] or (not exact and need['alternatives']=='documented')) and not documented:
        missing.append('manufacturer documentation')
    if not have.get('identity_confirmed'): missing.append('confirmed identity')
    if conflicts: classification='incompatible'
    elif missing: classification='insufficient technical data'
    elif 'review' in results.values(): classification='specification candidate requiring review'
    elif exact: classification='exact identity match'
    elif documented: classification='documented replacement'
    else: classification='specification candidate requiring review'
    result=dict(classification=classification,attributes=results,conflicts=conflicts,missing=missing,
        rules=cat.version,requirement=r.version,offer=o.version)
    if o.assessment!=result:
        o.reviewer=o.decision=None
        o.assessment=result
        o.assessed_version=r.version
        o.technical='rejected' if conflicts or missing else 'review required' if not exact or 'review' in results.values() or r.policy['review_all'] else 'eligible'
        snapshot(s,o.supplier,None,o)
        if o.technical=='review required': log(s,r.business,None,'Technical review required',o,r.id)
    return result

def reliability(s,bid):
    completed=rows(s,Reservation,Reservation.supplier==bid,Reservation.accepted!=None,Reservation.state.in_(['fulfilled','cancelled','expired','rejected']))
    n=completed.count()
    return round(completed.filter(Reservation.state=='fulfilled').count()/n,4) if n>=3 else None

def blockers(s,r,o,ctx=None):
    reasons=[]
    if o.technical!='eligible': reasons.append(o.technical)
    if o.quantity<r.details['quantity']: reasons.append('insufficient quantity')
    if o.availability!='available': reasons.append(o.availability)
    if min(o.expires,o.confirmation)<=now(): reasons.append('expired')
    sup=ctx['biz'].get(o.supplier) if ctx else get(s,Business,o.supplier)
    if sup.state!='verified': reasons.append('business unavailable')
    t=ctx['target'].get(o.target) if ctx else get(s,Target,o.target)
    if o.stock:
        x=ctx['stock'].get(o.stock) if ctx else get(s,Stock,o.stock)
        if t.pool!='internal' and x.visibility not in ('network',t.pool): reasons.append('inventory sharing disabled')
        if x.archived or x.quantity-x.reserved<o.quantity: reasons.append('stock changed')
    loc_obj=ctx['loc'].get(o.location) if ctx else get(s,Location,o.location)
    if loc_obj.archived: reasons.append('location archived')
    if t.pool not in r.details['pools'] or t.state=='revoked': reasons.append('scope removed')
    links=ctx['links'].get(r.business) if ctx else None
    if t.pool!='internal' and not live_access(s,r,t,links,sup): reasons.append('network permission removed')
    if t.version!=r.version: reasons.append('revision requires reconfirmation')
    return reasons

def refresh(s,r):
    if r.state not in ACTIVE: return
    available=[]
    pending=False
    offers=rows(s,Offer,Offer.request==r.id).all()
    for o in offers:
        old=o.ranking
        if o.availability in ('available','unconfirmed') and min(o.expires,o.confirmation)<=now():
            o.availability='expired'
            notify(s,r,o.supplier,None,'Offer expired',o)
        target=get(s,Target,o.target)
        if target.version!=r.version or target.state=='revoked':
            o.ranking={'excluded':['superseded requirement']}
            continue
        assess(s,r,o)
        reasons=blockers(s,r,o)
        if reasons:
            o.ranking={'excluded':reasons}
            pending|=reasons==['review required']
            if old!=o.ranking:
                snapshot(s,o.supplier,None,o)
                log(s,r.business,None,'Offer eligibility updated',o,r.id,notify=False)
        else:
            available.append(o)
    currencies={o.currency for o in available if o.price is not None}
    prices=[o.price for o in available if o.price is not None]
    weights=r.policy['weights']
    for o in available:
        source=get(s,Location,o.location)
        km=distance(get(s,Location,r.location),source) if source.visible or r.business==o.supplier else None
        eta=o.eta or (o.ready if r.details['preference']=='pickup' else None)
        duration=max(1,(r.deadline-r.created).total_seconds())
        factors={'evidence':{'independently inspected':1,'evidence submitted':0.65,'supplier claimed':0.25,'not submitted':0}[o.evidence],
            'reliability':reliability(s,o.supplier),'time':None,'distance':None,'price':None}
        if eta: factors['time']=1/(1+max(0,(eta-r.created).total_seconds())/duration)
        elif km is not None: factors['distance']=1/(1+km/50)
        if len(currencies)==1 and o.price is not None:
            factors['price']=float(min(prices)/o.price) if o.price else 1
        total=sum(weights[k] for k,v in factors.items() if v is not None)
        points={k:round(v*weights[k]*100/total,2) for k,v in factors.items() if v is not None and total}
        rank=dict(score=round(sum(points.values()),2) if points else None,points=points,omitted=[k for k,v in factors.items() if v is None],
            reliability=factors['reliability'],km=km,deadline=('on time' if eta<=r.deadline else 'expected late') if eta else 'unknown')
        if not o.first_eligible: o.first_eligible=now()
        if o.ranking!=rank:
            o.ranking=rank
            snapshot(s,o.supplier,None,o)
            log(s,r.business,None,'Offer ranking updated',o,r.id,notify=False)
    r.state='eligible offers available' if available else 'awaiting technical review' if pending else 'sourcing'

def notify(s,r,supplier,actor,action,obj,info=None):
    for bid in {r.business,supplier}: log(s,bid,actor,action,obj,r.id,info)

def recipients(s,r,pool):
    if pool=='internal':
        candidates=[]
        for x,p in s.query(Stock,Part).join(Part).filter(Stock.business==r.business,Stock.archived==False,Part.category==r.category,Stock.quantity>Stock.reserved):
            if x.quantity-x.reserved<r.details['quantity'] or x.condition not in r.details['conditions']: continue
            if (r.details['exact'] or r.details['alternatives']=='none') and (clean(p.number)!=clean(r.details['number']) or clean(p.manufacturer)!=clean(r.details['manufacturer'])): continue
            cat=get(s,Category,r.category)
            matches={rule['name']:attribute(rule,r.details['specs'].get(rule['name']),p.specs.get(rule['name'])) for rule in cat.rules['attributes']}
            if any(value in ('conflict','missing or invalid') for value in matches.values()): continue
            candidates.append(dict(stock=x.id,number=p.number,available=x.quantity-x.reserved,location=x.location,attributes=matches))
        if candidates: yield r.business,candidates
        return
    start=get(s,Location,r.location)
    for b in rows(s,Business,Business.state=='verified',Business.id!=r.business).join(Specialty).filter(Specialty.category==r.category):
        if not b.profile.get('receiving'): continue
        links=linked(s,r.business).filter(or_(Link.buyer==b.id,Link.supplier==b.id)).all()
        if any(l.state=='blocked' for l in links): continue
        approved=[l for l in links if l.buyer==r.business and l.state=='approved']
        if pool=='approved':
            if not any(l.kind=='vendor' for l in approved): continue
            if r.details['suppliers'] and b.id not in r.details['suppliers']: continue
        if pool=='peer':
            if b.kind not in ('factory','both'): continue
            if not (r.details['peer_authorized'] and b.profile.get('peers') and any(l.kind=='peer' and l.share for l in approved)): continue
        if pool=='local':
            if b.kind!='dealer' or not b.profile.get('discoverable'): continue
            points=rows(s,Location,Location.business==b.id,Location.visible==True,Location.archived==False)
            if not any((km:=distance(start,x)) is not None and km<=r.details['radius'] for x in points): continue
        yield b.id,[]

def advance(s,r,force=False,actor=None):
    if r.state not in ACTIVE or get(s,Business,r.business).state!='verified': return
    stages=dict(r.stages)
    delay=r.policy['urgency'][r.urgency]
    order=[k for k in r.policy['order'] if k in r.details['pools'] and k not in stages]
    if (r.next_run and r.next_run<=now()) or force:
        for pool in order[:1 if delay and not force else None]:
            count=0
            for bid,candidates in recipients(s,r,pool):
                if rows(s,Target,Target.request==r.id,Target.supplier==bid,Target.version==r.version).first(): continue
                t=add(s,Target(request=r.id,supplier=bid,pool=pool,version=r.version,candidates=candidates,
                    deadline=now()+timedelta(minutes=r.policy['response'])))
                log(s,bid,actor,'Physical confirmation requested' if pool=='internal' else 'Incoming sourcing request',t,r.id)
                count+=1
            stages[pool]=dict(contacted=count,at=now().isoformat())
            log(s,r.business,actor,'Sourcing expanded · '+pool,r,r.id,{'contacted':count})
        r.stages=stages
        r.next_run=now()+timedelta(minutes=delay) if set(order)-set(stages) else None
    for t in rows(s,Target,Target.request==r.id,Target.state.in_(['sent','reviewed']),Target.deadline<=now()):
        t.state='expired'
        notify(s,r,t.supplier,None,'Response deadline expired',t)
    refresh(s,r)
    if r.state=='sourcing' and not r.next_run and not rows(s,Target,Target.request==r.id,Target.version==r.version,Target.state.in_(['sent','reviewed'])).first():
        live=rows(s,Offer,Offer.request==r.id,Offer.availability.in_(['available','unconfirmed']),Offer.technical!='rejected').join(Target).filter(Target.version==r.version).first()
        if not live:
            live=rows(s,Target,Target.request==r.id,Target.version==r.version,Target.state=='responded',Target.deadline>now()).first()
        if not live:
            r.state='unsuccessful'
            log(s,r.business,actor,'No active sourcing options',r,r.id,{'reason':'Pools exhausted or availability expired'})

def restart(s,r,actor):
    for t in rows(s,Target,Target.request==r.id,Target.version==r.version):
        t.state='revoked'
        log(s,t.supplier,actor,'Request superseded',t,r.id)
    for o in rows(s,Offer,Offer.request==r.id,Offer.availability.in_(['available','unconfirmed'])):
        o.availability='withdrawn'
    r.version+=1
    r.stages={}
    r.next_run=now()
    r.state='submitted'
    snapshot(s,r.business,actor,r)
    advance(s,r,actor=actor)
