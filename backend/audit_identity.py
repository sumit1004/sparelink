"""Isolated identity and role checks without a mail delivery provider."""
import uuid
from fastapi.testclient import TestClient
from app.main import *

def verify_identity():
    assert env('SPARELINK_MODE')=='audit' and engine.url.port==13386 and engine.url.database=='sparelink_audit'
    # Only this client process issues mail jobs. Its separate audit worker has no SMTP transport.
    os.environ.update(SMTP_HOST='127.0.0.1',SMTP_FROM='audit@example.com')
    def client():
        return TestClient(app,headers={'Origin':ORIGIN})
    def post(c,path,status=200,**data):
        r=c.post('/api/v1/'+path,json=data)
        assert r.status_code==status,(path,r.status_code)
        return r.json()
    def proof(email,kind):
        with Session.begin() as s:
            t=rows(s,Ticket,Ticket.email==email,Ticket.purpose==kind,Ticket.state=='pending').one()
            j=rows(s,Job,Job.key=='ticket:'+str(t.id)).with_for_update().one()
            j.state='skipped'
            return str(t.id)+'.'+digest(t.secret)
    def apply(c,r):
        c.headers.update({'X-CSRF':r['csrf'],'X-Workspace':str(r['workspace'])})
        return r['workspace']
    prefix='audit-'+uuid.uuid4().hex[:8]
    owner=client()
    email=prefix+'@example.com'
    pwd='isolated-fixture-only'
    credentials=dict(email=email,password=pwd)
    reg=dict(**credentials,name='Isolated audit',confirm=pwd,phone='00000000',business='Audit role',country='IN',city='Audit',consent=True)
    post(owner,'auth/register',**reg)
    post(owner,'auth/login',422,**credentials)
    token=proof(email,'verify')
    post(owner,'auth/redeem/verify',token=token)
    post(owner,'auth/redeem/verify',422,token=token)
    org=apply(owner,post(owner,'auth/login',**credentials))
    post(owner,'auth/recovery',email=email,purpose='reset')
    token=proof(email,'reset')
    pwd+='2'
    post(owner,'auth/redeem/reset',token=token,password=pwd,confirm=pwd)
    assert owner.get('/api/v1/users/me').status_code==401
    post(owner,'auth/redeem/reset',422,token=token,password=pwd,confirm=pwd)
    credentials['password']=pwd
    apply(owner,post(owner,'auth/login',**credentials))
    other=client()
    address=prefix+'-staff@example.com'
    post(other,'auth/register',**{**reg,'email':address})
    post(other,'auth/redeem/verify',token=proof(address,'verify'))
    first=apply(other,post(other,'auth/login',email=address,password=reg['password']))
    post(owner,'invitations',email=address,roles=['maintenance'])
    token=proof(address,'invite')
    me=post(other,'invitations/accept',token=token)
    assert apply(other,me)==org and me['permissions']==['maintain']
    post(other,'invitations/accept',422,token=token)
    assert other.get('/api/v1/memberships').status_code==403
    assert apply(other,post(other,f'businesses/{first}/switch'))==first
    assert apply(other,post(other,f'businesses/{org}/switch'))==org
    member=next(m for m in owner.get('/api/v1/memberships').json()['members'] if m['email']==address)
    post(owner,'memberships/'+str(member['id']),roles=['maintenance'],state='suspended')
    assert other.get('/api/v1/users/me').status_code==401
    post(owner,'users/revoke')
    assert owner.get('/api/v1/users/me').status_code==401
    apply(owner,post(owner,'auth/login',**credentials))
    with Session.begin() as s:
        rows(s,Login,Login.secret==digest(owner.cookies.get('session'))).one().expires=now()-timedelta(hours=1)
    assert owner.get('/api/v1/users/me').status_code==401
    print('Verification, reset, invitation, switch, role checks, suspension, revocation and expiry passed')
if __name__=='__main__':verify_identity()
