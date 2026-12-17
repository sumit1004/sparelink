from datetime import timedelta
from fastapi import Depends, Request, Response, APIRouter
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import select, or_, update, func
from sqlalchemy.exc import IntegrityError
from .core import *
from .models import *

api=APIRouter(prefix='/api/v1')
ph=PasswordHasher()
ROLES={
 'factory_admin':'manage buy maintain stock review report network',
 'maintenance':'maintain',
 'procurement':'buy network',
 'technical':'review',
 'inventory':'stock',
 'supplier_admin':'manage sell stock network report',
 'supplier_staff':'sell stock'
}
class Input(BaseModel):
    def model_post_init(self,context):
        if DEMO:
            for key in ('email','contact'):
                value=getattr(self,key,None)
                if isinstance(value,str) and value and not value.lower().endswith('@example.com'):
                    raise ValueError('Use a synthetic @example.com address in Demo Mode')
    model_config=ConfigDict(str_strip_whitespace=True,allow_inf_nan=False,str_max_length=8000)

def rows(s,model,*criteria):
    return s.query(model).filter(*criteria)

def get(s,model,id,lock=False):
    q=rows(s,model,model.id==id)
    obj=(q.populate_existing().with_for_update() if lock else q).first()
    require(obj,'Record unavailable',404)
    return obj

def add(s,obj):
    s.add(obj)
    s.flush()
    return obj

def view(obj,*fields):
    return {k:getattr(obj,k) for k in fields or obj.__table__.columns.keys() if k not in ('password','secret','path','payload','key')}

def job(s,kind,ref,key,payload=None):
    if not rows(s,Job,Job.key==key).first():
        with s.begin_nested():
            try: add(s,Job(kind=kind,ref=ref,key=key,payload=payload or {},due=now()))
            except IntegrityError: pass

def log(s,biz,actor,action,obj,request=None,info=None,notify=True):
    s.flush()
    return add(s,Event(business=biz,actor=actor,action=action,entity=obj.__tablename__,ref=obj.id,
        request=request,info=jsonable_encoder(info or {}),notify=notify))

def snapshot(s,biz,actor,obj,details=None):
    return add(s,Revision(business=biz,actor=actor,entity=obj.__tablename__,ref=obj.id,
        version=getattr(obj,'version',1),snapshot=jsonable_encoder(details if details is not None else view(obj))))

class Access:
    def __init__(self,s,user,login):
        self.s=s
        self.user=user
        self.uid=user.id
        self.login=login
        self.bid=login.business
        self.biz=s.get(Business,self.bid) if self.bid else None
        self.member=rows(s,Membership,Membership.user==user.id,Membership.business==self.bid,Membership.state=='active').first()
        self.permissions=set()
        if self.member:
            for role in self.member.roles:
                self.permissions.update(ROLES[role].split())
    def need(self,*rights,verified=True):
        require(self.member and self.biz and self.biz.state!='suspended')
        require(not verified or self.biz.state=='verified','Verification required',409)
        require(not rights or self.permissions.intersection(rights))
    def admin(self):
        require(self.user.admin)
    def own(self,model,id,lock=False):
        obj=get(self.s,model,id,lock)
        require(self.bid and obj.business==self.bid)
        return obj
    def event(self,action,obj,request=None,info=None,notify=True):
        return log(self.s,self.bid,self.uid,action,obj,request,info,notify)

def authenticate(s,cookie):
    session=rows(s,Login,Login.secret==digest(cookie or ''),Login.expires>now(),Login.revoked==False).first()
    require(session,'Sign in required',401)
    user=get(s,User,session.user)
    require(not user.suspended,'Account suspended',401)
    a=Access(s,user,session)
    if a.bid and (not a.member or not a.biz or a.biz.state=='suspended'):
        raise HTTPException(401,'Membership changed. Sign in again.')
    return a

def access(request:Request,s=Depends(db,scope='function')):
    a=authenticate(s,request.cookies.get('session'))
    if request.method!='GET':
        csrf=request.headers.get('x-csrf','')
        require(csrf.isascii() and hmac.compare_digest(csrf,digest('csrf'+a.login.secret)))
        require(request.headers.get('x-workspace','')==str(a.bid or ''),'Workspace changed. Reload this page.',409)
    return a
Auth=Depends(access)
DB=Depends(db,scope='function')

def mail():
    return DEMO or bool(env('SMTP_HOST') and env('SMTP_FROM'))

def issue(s,purpose,email,business=None,roles=None):
    rows(s,Ticket,Ticket.email==email,Ticket.business==business,Ticket.purpose==purpose,Ticket.state=='pending').update({'state':'revoked'})
    t=add(s,Ticket(email=email,business=business,purpose=purpose,secret=token(),roles=roles or [],
        expires=now()+timedelta(hours={'invite':168,'verify':24,'reset':1}[purpose])))
    job(s,'mail',t.id,'ticket:'+str(t.id))
    return t

def revoke(s,uid):
    rows(s,Login,Login.user==uid).update({'revoked':True})

def public_tiles():
    # Only unauthenticated, attributable templates may reach the browser.
    template=env('MAP_TILES')
    if not template or not env('MAP_CREDIT'): return ''
    try: parsed=urlsplit(template)
    except ValueError: return ''
    if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment: return ''
    if not all(k in template for k in ('{z}','{x}','{y}')): return ''
    return template

def identify(a):
    memberships=[dict(id=b.id,name=b.name,kind=b.kind,state=b.state,roles=m.roles)
        for m,b in a.s.query(Membership,Business).join(Business,Membership.business==Business.id).filter(
        Membership.user==a.uid,Membership.state=='active',Business.state!='suspended')]
    return dict(user=view(a.user),workspace=a.bid,permissions=list(a.permissions),memberships=memberships,
        csrf=digest('csrf'+a.login.secret),mail=mail(),tiles=public_tiles(),credit=env('MAP_CREDIT'),
        geocoding=DEMO or bool(env('GEOCODER_URL')),routing=bool(env('ROUTER_URL')),push=DEMO or bool(env('PUSH_WEBHOOK') and env('PUSH_SECRET')))

class Credentials(Input):
    email:EmailStr
    password:str=Field(min_length=1,max_length=256)
    remember:bool=False

class Register(Credentials):
    name:str=Field(min_length=2,max_length=150)
    phone:str=Field(min_length=5,max_length=40)
    business:str=Field(default='',max_length=160)
    country:str=Field(default='',max_length=150)
    city:str=Field(default='',max_length=150)
    kind:str='factory'
    consent:bool
    confirm:str
    invitation:str=''

def password(value,confirm):
    require(len(value)>=12 and len(value)<=256 and value==confirm,'Enter matching passwords of at least 12 characters')
    return ph.hash(value)

def ticket(s,value,purpose):
    i,_,proof=value.partition('.')
    require(i.isascii() and i.isdigit() and len(i)<12 and proof.isascii(),'Invalid link')
    t=get(s,Ticket,int(i),True)
    require(t.state=='pending' and t.purpose==purpose and t.expires>now() and hmac.compare_digest(digest(t.secret),proof),'Link expired or invalid')
    t.state='used'
    return t

def join(s,u,t):
    require(t.email==u.email,'Use the invited email')
    b=get(s,Business,t.business)
    require(b.state!='suspended')
    m=rows(s,Membership,Membership.business==b.id,Membership.user==u.id).first()
    if m:
        require(m.state=='removed','Membership already exists')
        m.state='active'
        m.roles=t.roles
    else:
        m=add(s,Membership(business=b.id,user=u.id,roles=t.roles))
    u.verified=True
    log(s,b.id,u.id,'Team member joined',m)
    return b.id

@api.post('/auth/register')
def register(p:Register,s=DB):
    require(p.consent and p.kind in ('factory','supplier','both','dealer'),'Check consent and participation')
    require(not rows(s,User,User.email==p.email.lower()).first(),'Account unavailable. Try signing in.',409)
    u=add(s,User(name=p.name,phone=p.phone,email=p.email.lower(),password=password(p.password,p.confirm)))
    if p.invitation:
        join(s,u,ticket(s,p.invitation,'invite'))
    else:
        require(p.business and p.city and p.country,'Complete business details')
        b=add(s,Business(name=p.business,kind=p.kind,country=p.country,city=p.city))
        add(s,Membership(user=u.id,business=b.id,roles=['factory_admin'] if p.kind=='factory' else ['supplier_admin'] if p.kind!='both' else ['factory_admin','supplier_admin']))
        log(s,b.id,u.id,'Business registered',b,info={'skip_email':True})
        if mail(): issue(s,'verify',u.email)
    return {'message':'Account created. Verify your email before signing in.' if mail() and not p.invitation else 'Account created. Sign in to continue.'+(' Email delivery is not configured.' if not mail() else '')}

@api.post('/auth/login')
def login(p:Credentials,response:Response,s=DB):
    u=rows(s,User,User.email==p.email.lower()).first()
    try:
        if not u or u.suspended or not ph.verify(u.password,p.password):
            raise VerificationError()
    except VerificationError:
        raise HTTPException(401,'Invalid credentials or unavailable account')
    require(u.verified or not mail(),'Verify your email first. You can request another link.')
    m=rows(s,Membership,Membership.user==u.id,Membership.state=='active').join(Business).filter(Business.state!='suspended').first()
    raw=token()
    span=timedelta(days=21) if p.remember else timedelta(hours=12)
    l=add(s,Login(user=u.id,business=m.business if m else None,secret=digest(raw),expires=now()+span))
    response.set_cookie('session',raw,max_age=int(span.total_seconds()) if p.remember else None,secure=SECURE,httponly=True,samesite='lax')
    log(s,l.business,u.id,'Signed in',u,notify=False)
    return identify(Access(s,u,l))

@api.get('/auth/session')
def session_status(request:Request,s=DB):
    cookie=request.cookies.get('session')
    if not cookie: return None
    try: return identify(authenticate(s,cookie))
    except HTTPException: return None

@api.get('/users/me')
def me(a=Auth):
    return identify(a)

@api.post('/auth/logout')
def logout(response:Response,a=Auth):
    a.login.revoked=True
    response.delete_cookie('session')

@api.post('/businesses/{id}/switch')
def switch(id:int,a=Auth):
    require(rows(a.s,Membership,Membership.user==a.uid,Membership.business==id,Membership.state=='active').first() and get(a.s,Business,id).state!='suspended')
    a.login.business=id
    return identify(Access(a.s,a.user,a.login))

class Recovery(Input):
    email:EmailStr
    purpose:str='reset'

@api.post('/auth/recovery')
def recover(p:Recovery,s=DB):
    require(mail(),'Email delivery is not configured',503)
    require(p.purpose in ('reset','verify'))
    u=rows(s,User,User.email==p.email.lower(),User.suspended==False).first()
    if u and (p.purpose=='reset' or not u.verified): issue(s,p.purpose,u.email)
    return {'message':'If eligible, a link will be emailed.'}

class Redeem(Input):
    token:str
    password:str=''
    confirm:str=''

@api.post('/auth/redeem/{purpose}')
def redeem(purpose:str,p:Redeem,s=DB):
    require(purpose in ('reset','verify'))
    t=ticket(s,p.token,purpose)
    u=rows(s,User,User.email==t.email).first()
    require(u and not u.suspended,'Link expired or invalid')
    if purpose=='reset':
        u.password=password(p.password,p.confirm)
        revoke(s,u.id)
    u.verified=True
    log(s,None,u.id,'Password reset' if purpose=='reset' else 'Email verified',u,notify=False)
    return {'message':'Password changed. Sign in again.' if purpose=='reset' else 'Email verified. You can sign in.'}

@api.post('/invitations/accept')
def accept(p:Redeem,a=Auth):
    a.login.business=join(a.s,a.user,ticket(a.s,p.token,'invite'))
    return identify(Access(a.s,a.user,a.login))

class Preferences(Input):
    email:bool=False
    push:bool=False
    timezone:str='UTC'

@api.post('/users/preferences')
def preferences(p:Preferences,a=Auth):
    from zoneinfo import available_timezones
    require(p.timezone in available_timezones(),'Invalid time zone')
    require(not p.email or mail(),'Email unavailable')
    require(DEMO or not p.push or env('PUSH_WEBHOOK') and env('PUSH_SECRET'),'Push unavailable')
    a.user.preferences=p.model_dump()

@api.post('/users/revoke')
def signout_all(a=Auth):
    revoke(a.s,a.uid)
