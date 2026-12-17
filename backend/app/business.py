from typing import Literal, Annotated
from .access import *
import httpx, math
from zoneinfo import available_timezones

Name=Annotated[str,Field(min_length=1,max_length=160)]
Pool=Literal['internal','approved','local','peer']
class Policy(Input):
    order:list[Pool]=['internal','approved','local','peer']
    urgency:dict[str,int]={'critical':0,'urgent':10,'standard':45}
    response:int=Field(120,ge=1,le=43200)
    confirmation:int=Field(1440,ge=1,le=43200)
    radius:int=Field(150,ge=1,le=20000)
    retries:int=Field(5,ge=1,le=12)
    weights:dict[str,float]={'time':40,'evidence':25,'reliability':20,'price':10,'distance':5}
    def validate_rules(self):
        require(len(set(self.order))==len(self.order)>0 and self.urgency and all(k and len(k)<40 and 0<=v<=43200 for k,v in self.urgency.items()),'Invalid pool order or urgency delays')
        require(set(self.weights)==set(Policy().weights) and min(self.weights.values())>=0 and sum(self.weights.values())>0,'Invalid ranking weights')

def policy(s,b=None):
    item=rows(s,Setting,Setting.name=='routing').first()
    p=Policy(**(item.value if item else {})).model_dump()
    p['version']=item.version if item else 0
    if b:
        if b.policies.get('urgency'): p['urgency']=b.policies['urgency']
        p['order']=[x for x in p['order'] if x in b.policies.get('pools',p['order'])]
        p['review_all']=b.policies.get('review_all',False)
    return p

class Profile(Input):
    name:Name
    country:Name
    city:Name
    contact:EmailStr|Literal['']=''
    phone:str=Field('',max_length=160)
    kind:Literal['factory','both','supplier','dealer']
    industry:str=Field('',max_length=160)
    categories:list[int]=[]
    description:str=''
    hours:str=''
    delivery:str=''
    certifications:str=''
    discoverable:bool=False
    receiving:bool=True
    peers:bool=False
    timezone:Name='UTC'
    pools:list[Pool]=Policy().order
    urgency:dict[str,int]={}
    review_all:bool=False
    submit:bool=False
    onboarding_step:int=Field(0,ge=0,le=7)
    onboarding_completed:int=Field(0,ge=0,le=8)

def business_view(s,b):
    locations_count=rows(s,Location,Location.business==b.id,Location.archived==False).count()
    files=[view(d) for d in rows(s,Document,Document.entity==Business.__tablename__,Document.ref==b.id)]
    return dict(**view(b),categories=[r.category for r in rows(s,Specialty,Specialty.business==b.id)],
        files=files,locations_count=locations_count,policy=policy(s,b),platform=policy(s))

@api.get('/businesses/current')
def business(a=Auth):
    a.need(verified=False)
    return business_view(a.s,a.biz)

@api.post('/businesses/current')
def update_business(p:Profile,a=Auth):
    a.need('manage',verified=False)
    b=get(a.s,Business,a.bid,True)
    require(p.timezone in available_timezones(),'Invalid time zone')
    if p.urgency: Policy(urgency=p.urgency).validate_rules()
    require(set(p.pools)&set(policy(a.s)['order']),'Select an enabled sourcing pool')
    if p.submit or b.state=='verified':
        require(p.contact and p.phone.strip() and p.industry.strip(),'Complete contact and industry details before submitting')
    prev_state=b.state
    changed=any(getattr(b,k)!=getattr(p,k) for k in ('name','kind','country','city'))
    if b.state=='verified' and changed: b.state='draft'
    for k in ('name','kind','country','city'): setattr(b,k,getattr(p,k))
    prev_profile=dict(b.profile) if isinstance(b.profile,dict) else {}
    prev_completed=int(prev_profile.get('onboarding_completed',0))
    prev_cycle=int(prev_profile.get('submission_cycle',0))
    b.policies=p.model_dump(include={'pools','urgency','review_all'})
    profile=p.model_dump(exclude={'name','country','city','kind','pools','urgency','review_all','categories','submit'})
    if profile.get('contact'): profile['contact']=profile['contact'].lower()
    for k in ('contact','phone','industry'):
        if not profile.get(k) and prev_profile.get(k) and not p.submit:
            profile[k]=prev_profile[k]
    profile['onboarding_completed']=max(prev_completed,p.onboarding_completed,8 if p.submit else 0)
    profile['submission_cycle']=prev_cycle
    rows(a.s,Specialty,Specialty.business==a.bid).delete()
    for c in set(p.categories):
        require(not get(a.s,Category,c).archived)
        add(a.s,Specialty(business=a.bid,category=c))
    newly_submitted=False
    if p.submit:
        require(rows(a.s,Location,Location.business==a.bid,Location.archived==False).first(),'Add a business location first')
        newly_submitted=prev_state!='submitted'
        b.state='submitted'
        if newly_submitted:
            b.submitted=now()
            profile['submission_cycle']=prev_cycle+1
    b.profile=profile
    if changed:
        a.member.roles=['factory_admin','supplier_admin'] if p.kind=='both' else ['factory_admin'] if p.kind=='factory' else ['supplier_admin']
    snapshot(a.s,a.bid,a.uid,b)
    if newly_submitted:
        cycle=profile['submission_cycle']
        a.event('Verification submitted',b,info={'submission_cycle':cycle,'skip_email':True},notify=True)
        if mail():
            job(a.s,'onboarding_mail',b.id,f'onboarding_submitted:{b.id}:{cycle}',{'user':a.uid,'email':a.user.email,'business':b.name,'cycle':cycle})
    else:
        a.event('Profile updated',b,notify=False)
    return dict(**business_view(a.s,b),message='Business submitted for administrator verification' if p.submit else 'Onboarding progress saved')

class Address(Input):
    name:Name
    address:Name
    lat:float|None=Field(None,ge=-90,le=90)
    lon:float|None=Field(None,ge=-180,le=180)
    visible:bool=False

@api.get('/locations')
def locations(a=Auth):
    a.need(verified=False)
    return rows(a.s,Location,Location.business==a.bid,Location.archived==False).all()

@api.post('/locations')
def location(p:Address,id:int=0,a=Auth):
    a.need('manage',verified=False)
    require((p.lat is None)==(p.lon is None),'Confirm both coordinates')
    obj=a.own(Location,id,True) if id else add(a.s,Location(business=a.bid,**p.model_dump()))
    for k,v in p.model_dump().items(): setattr(obj,k,v)
    a.event('Location saved',obj,notify=a.biz.state=='verified')
    return obj

@api.post('/locations/{id}/archive')
def archive_location(id:int,a=Auth):
    a.need('manage',verified=False)
    obj=a.own(Location,id,True)
    require(not any(rows(a.s,t,t.location==id,t.archived==False).first() for t in (Machine,Stock)),'Move active machines and inventory first')
    require(not rows(a.s,Offer,Offer.location==id,Offer.availability.in_(['available','unconfirmed'])).first(),'Withdraw outstanding offers at this location first')
    obj.archived=True
    a.event('Location archived',obj,notify=a.biz.state=='verified')

def distance(x,y):
    if x.lat is None or y.lat is None: return None
    a,b,c,d=map(lambda n:math.radians(float(n)),(x.lat,x.lon,y.lat,y.lon))
    return round(12742*math.asin(min(1,math.sqrt(math.sin((c-a)/2)**2+math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2))),2)

def provider_auth(service):
    key=env(service+'_TOKEN')
    return {'Authorization':'Bearer '+key} if key else {}

@api.get('/locations/geocode')
def geocode(address:str,a=Auth):
    a.need('manage',verified=False)
    if DEMO: return [dict(name='Simulated industrial park, Pune',lat=18.62,lon=73.8)]
    require(env('GEOCODER_URL'),'Geocoder not configured',503)
    try:
        r=httpx.get(env('GEOCODER_URL'),params=dict(q=address,format='json',limit=5),headers={'User-Agent':'SpareLink/1.0',**provider_auth('GEOCODER')},timeout=8,follow_redirects=False)
        r.raise_for_status()
        result=[dict(name=x['display_name'],lat=float(x['lat']),lon=float(x['lon'])) for x in r.json()]
        if not all(abs(x['lat'])<=90 and abs(x['lon'])<=180 for x in result): raise ValueError()
        return result
    except (httpx.HTTPError,ValueError,TypeError,KeyError):
        raise HTTPException(502,'Geocoding unavailable. Confirm coordinates manually.')

@api.get('/memberships')
def team(a=Auth):
    a.need('manage',verified=False)
    return dict(members=[dict(**view(m),name=u.name,email=u.email) for m,u in a.s.query(Membership,User).join(User).filter(Membership.business==a.bid)],
        invitations=[view(i) for i in rows(a.s,Ticket,Ticket.business==a.bid,Ticket.state=='pending')],
        roles=list(ROLES),activity=rows(a.s,Event,Event.business==a.bid,Event.entity.in_([Membership.__tablename__,Ticket.__tablename__])).order_by(Event.id.desc()).all())

class Invite(Input):
    email:EmailStr
    roles:list[str]

def valid_roles(a,roles):
    require(roles and set(roles)<=set(ROLES),'Unsupported role')
    require(all('manage' not in ROLES[r] or 'manage' in a.permissions for r in roles))

@api.post('/invitations')
def invite(p:Invite,a=Auth):
    a.need('manage',verified=False)
    require(mail(),'Configure SMTP to send invitations',503)
    valid_roles(a,p.roles)
    require(p.email.lower()!=a.user.email,'You are already a member')
    t=issue(a.s,'invite',p.email.lower(),a.bid,p.roles)
    a.event('Invitation queued',t)

@api.post('/invitations/{id}/{action}')
def reinvite(id:int,action:Literal['resend','revoke'],a=Auth):
    a.need('manage',verified=False)
    t=a.own(Ticket,id,True)
    require(t.purpose=='invite' and t.state=='pending')
    t.state='revoked'
    if action=='resend':
        require(mail(),'Email delivery not configured',503)
        issue(a.s,'invite',t.email,a.bid,t.roles)
    a.event('Invitation '+action,t)

class MemberChange(Input):
    roles:list[str]
    state:Literal['active','removed','suspended']

@api.post('/memberships/{id}')
def membership(id:int,p:MemberChange,a=Auth):
    a.need('manage',verified=False)
    m=a.own(Membership,id,True)
    require(m.user!=a.uid,'Another administrator must change your membership')
    valid_roles(a,p.roles)
    m.roles=p.roles
    m.state=p.state
    rows(a.s,Login,Login.business==a.bid,Login.user==m.user).update({'revoked':True})
    a.event('Membership updated',m,info=p.model_dump())

@api.get('/categories')
def categories(a=Auth):
    return rows(a.s,Category,Category.archived==False).all()

def linked(s,bid):
    return rows(s,Link,or_(Link.buyer==bid,Link.supplier==bid))

@api.get('/network')
def network(origin:int=0,radius:float=0,category:int=0,a=Auth):
    a.need('network','manage')
    require(0<=radius<=20000 and (not radius or origin),'Choose an origin for a radius search')
    start=a.own(Location,origin) if origin else None
    if radius: require(start.lat is not None,'Origin coordinates unavailable')
    links=linked(a.s,a.bid).all()
    candidates=[b for b in rows(a.s,Business,Business.id!=a.bid,Business.state=='verified') if any(b.id in (l.buyer,l.supplier) for l in links) or b.profile.get('discoverable')]
    if not candidates: return []
    bids=[b.id for b in candidates]
    cats_map={bid:[] for bid in bids}
    for sc in rows(a.s,Specialty,Specialty.business.in_(bids)): cats_map[sc.business].append(sc.category)
    locs_map={bid:[] for bid in bids}
    for loc_row in rows(a.s,Location,Location.business.in_(bids),Location.visible==True,Location.archived==False): locs_map[loc_row.business].append(loc_row)
    result=[]
    for b in candidates:
        rel=[l for l in links if b.id in (l.buyer,l.supplier)]
        cats=cats_map[b.id]
        if category and category not in cats: continue
        points=[dict(**view(x),km=distance(start,x) if start else None) for x in locs_map[b.id]]
        if radius and not any(x['km'] is not None and x['km']<=radius for x in points): continue
        result.append(dict(**view(b,'id','name','kind','city','country'),categories=cats,locations=points,links=rel,
            profile={k:b.profile.get(k) for k in ('description','hours','delivery','certifications','peers','industry')}))
    return result

@api.get('/network/route')
def route(origin:int,destination:int,a=Auth):
    a.need('network')
    x=a.own(Location,origin)
    y=get(a.s,Location,destination)
    b=get(a.s,Business,y.business)
    require(y.visible and not y.archived and b.state=='verified' and b.profile.get('discoverable') and distance(x,y)!=None)
    require(env('ROUTER_URL'),'Routing unavailable',503)
    try:
        r=httpx.get(env('ROUTER_URL').rstrip('/')+f'/{x.lon},{x.lat};{y.lon},{y.lat}',params={'overview':'false'},headers=provider_auth('ROUTER'),timeout=8,follow_redirects=False)
        r.raise_for_status()
        data=r.json().get('routes',[])
        require(data,'No route available')
        duration,km=float(data[0]['duration']),float(data[0]['distance'])/1000
        if min(duration,km)<0 or not math.isfinite(duration+km): raise ValueError()
        return dict(minutes=round(duration/60),km=round(km,1))
    except (httpx.HTTPError,ValueError,TypeError,AttributeError,KeyError):
        raise HTTPException(502,'Travel estimates unavailable from the routing provider.')

@api.post('/network/{id}/invite')
def request_link(id:int,kind:Literal['peer','vendor'],a=Auth):
    a.need('network')
    b=get(a.s,Business,id)
    require(id!=a.bid and b.state=='verified' and b.profile.get('discoverable'))
    require(not linked(a.s,a.bid).filter(or_(Link.supplier==id,Link.buyer==id),Link.state=='blocked').first())
    l=rows(a.s,Link,Link.buyer==a.bid,Link.supplier==id,Link.kind==kind).first()
    if l:
        require(l.state in ('removed','declined'))
        l.state='pending'
    else:
        l=add(a.s,Link(buyer=a.bid,supplier=id,kind=kind))
    a.event('Relationship requested',l)
    log(a.s,id,a.uid,'Network invitation',l)

@api.post('/network/{id}/change/{action}')
def relation(id:int,action:Literal['accept','decline','approve','remove','block','unblock','share','private'],a=Auth):
    a.need('network')
    l=get(a.s,Link,id,True)
    require(a.bid in (l.supplier,l.buyer))
    if action in ('accept','decline'):
        require(a.bid==l.supplier and l.state=='pending')
        l.state='accepted' if action=='accept' else 'declined'
    elif action in ('share','private'):
        require(a.bid==l.supplier and l.state in ('accepted','approved'))
        l.share=action=='share'
    elif action=='approve':
        require(a.bid==l.buyer and l.state=='accepted')
        l.state='approved'
    elif action=='block':
        require(a.bid==l.buyer)
        l.state='blocked'
        l.share=False
    else:
        require(action!='unblock' or (a.bid==l.buyer and l.state=='blocked'))
        require(l.state!='blocked' or action=='unblock' and a.bid==l.buyer)
        l.state='removed'
        l.share=False
    a.event('Network '+action,l)
    log(a.s,l.supplier if a.bid==l.buyer else l.buyer,a.uid,'Relationship updated',l)
