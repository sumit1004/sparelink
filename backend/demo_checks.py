"""Local isolation and functional checks. Requires the demo server and read-only native API health."""
import concurrent.futures, os, secrets, time, re
from datetime import datetime, timezone, timedelta
import httpx

HOST='http://127.0.0.1:8787'
API='/api/v1'
def client():
    return httpx.Client(base_url=HOST,headers={'Origin':HOST,'x-demo-start':'1'},trust_env=False,timeout=65)
def state(c):
    r=c.get('/sandbox/status')
    assert r.status_code==200,r.status_code
    return r.json()
def control(c,action,code=200):
    r=c.post('/sandbox/'+action,headers={'x-demo-csrf':state(c).get('csrf','')})
    assert r.status_code==code,(action,r.status_code)
def check(c,path,data=None,code=200,**kw):
    r=c.request('POST' if data is not None or kw.get('files') else 'GET',API+path,json=data,**kw)
    assert r.status_code==code,(path,r.status_code)
    if r.headers.get('content-type','').startswith('application/json'): return r.json()
    return r.content
def auth(c,role=None):
    if role: control(c,'switch?role='+role)
    me=check(c,'/users/me')
    c.headers.update({'x-workspace':str(me['workspace'] or ''),'x-csrf':me['csrf']})
    return me
def eventually(c,match):
    for _ in range(20):
        found=[m for m in state(c)['inbox'] if match(m)]
        if found: return found[0]
        time.sleep(.6)
    raise AssertionError('Missing preview')
def token(m):
    return re.search(r'#([a-f0-9.]+)',m['body'])[1]
def when(m): return (datetime.now(timezone.utc)+timedelta(minutes=m)).isoformat()

def checks(a,b):
    assert a.get(API+'/users/me').status_code==401
    assert a.post('/sandbox/start',headers={'Origin':'https://invalid.example'}).status_code==403
    t=time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda c:control(c,'start'),[a,b]))
    print('Two simultaneous allocations in seconds',round(time.monotonic()-t,2))
    A,B=state(a),state(b)
    assert A['role']==B['role']=='factory' and A['csrf']!=B['csrf']
    assert a.cookies['demo_owner']!=b.cookies['demo_owner']
    assert a.post('/sandbox/reset',headers={'x-demo-csrf':B['csrf']}).status_code==403
    assert a.post('/sandbox/switch?role=admin',headers={'x-demo-csrf':B['csrf']}).status_code==403
    control(a,'switch?role=unlisted',403)
    native='http://127.0.0.1:8000'
    with httpx.Client(base_url=native,trust_env=False) as normal:
        assert normal.get('/sandbox/status').status_code==404
        assert normal.get(API+'/users/me',headers={'cookie':'session='+a.cookies['demo_login']}).status_code==401
        assert normal.get(API+'/health').json()['status']=='ok'
    with client() as forged:
        forged.cookies.set('demo_owner',a.cookies['demo_owner'])
        forged.cookies.set('demo_login',b.cookies['demo_login'])
        check(forged,'/users/me',code=401)
        if os.path.isfile('.audit-routes'):
            import json
            with httpx.Client(base_url='http://127.0.0.1:18008',trust_env=False,headers={'Origin':'http://127.0.0.1:15173'}) as audit:
                try:
                    res=audit.post(API+'/auth/login',json=dict(email=json.load(open('.audit-routes'))['factory']['email'],password='isolated-fixture-only'))
                except httpx.ConnectError: res=None
                if res and res.status_code==200:
                    forged.cookies.set('demo_login',audit.cookies['session'])
                    check(forged,'/users/me',code=401)
                    print('Normal-stack session rejected by demo')
    auth(a);auth(b)
    check(a,'/admin/audit',code=403)
    check(a,'/users/preferences',{},403,headers={'X-CSRF':'incorrect'})
    check(a,'/users/preferences',{},403,headers={'Origin':'http://localhost:5173'})
    check(a,'/auth/recovery',dict(email='test@example.org'),422)
    check(a,'/evidence',files={'file':('bad.pdf',b'plain','application/pdf')},code=422)
    payload=b'%PDF-1.4\nprivate-A\n%%EOF'
    doc=check(a,'/evidence',files={'file':('test.pdf',payload,'application/pdf')})['id']
    check(a,'/businesses/documents',{'files':[doc]})
    assert check(a,f'/evidence/{doc}')==payload
    check(b,f'/evidence/{doc}',code=404)
    info=A['ids']['factory']
    marker='sandbox-'+secrets.token_hex(6)
    rid=check(a,'/breakdowns',dict(**A['parts']['BR-6208'],title=marker,location=info['site'],machine=info['machines']['BR-6208'],
        description='Synthetic fault',occurred=when(-15),deadline=when(100),urgency='critical',severity='critical',
        quantity=2,conditions=['new'],alternatives='review',pools=['approved'],radius=100,preference='pickup',key=marker))['id']
    target=check(a,f'/breakdowns/{rid}')['targets'][0]['id']
    check(a,f'/messages/{target}',{'body':marker})
    assert check(a,f'/messages/{target}')[0]['body']==marker
    check(b,f'/messages/{target}',code=404)
    check(b,f'/breakdowns/{rid}',code=404)
    auth(b,'admin')
    assert marker not in str(check(b,'/admin/requests'))
    check(b,f'/evidence/{doc}',code=404)
    assert check(a,'/locations/geocode?address=test')[0]['name'].startswith('Simulated')
    check(a,'/users/preferences',{'push':True,'email':True})
    check(a,'/invitations',dict(email='private-a@example.com',roles=['inventory']))
    eventually(a,lambda m:m['subject']=='Push preview')
    eventually(a,lambda m:m['to']=='private-a@example.com')
    assert all(m['to']!='private-a@example.com' for m in state(b)['inbox'])
    assert state(a)['worker'] and state(a)['scheduler']
    print('CSRF, RBAC, protected records, files, messages, jobs, push, inbox and admin isolation passed')
    stale=a.cookies['demo_login']
    auth(a,'maintenance')
    check(a,'/reservations',dict(offer=1,version=1,quantity=2,terms='pickup',expires=when(20)),403)
    with client() as old:
        old.cookies.set('demo_owner',a.cookies['demo_owner'])
        old.cookies.set('demo_login',stale)
        check(old,'/users/me',code=401)
    auth(a,'staff')
    first,second=A['ids']['conflict']
    reason={'reason':'Synthetic lock check'}
    check(a,f'/reservations/{first}/accept',reason)
    check(a,f'/reservations/{second}/accept',reason,409)
    check(a,f'/reservations/{first}/cancel',reason)
    check(a,f'/reservations/{second}/accept',reason)
    assert state(b)['conflict']==['pending','pending']
    auth(a,'onboarding')
    p=dict(name='Juniper Press',contact='onboarding@example.com',industry='Assembly',city='Pune',country='India',kind='factory',phone='0000000000')
    check(a,'/businesses/current',p)
    assert not any(m['to']==p['contact'] for m in state(a)['inbox'])
    for _ in range(2): check(a,'/businesses/current',dict(**p,submit=True))
    eventually(a,lambda m:m['to']==p['contact'])
    auth(a,'admin')
    check(a,'/admin/businesses/'+str(A['ids']['onboarding']['business'])+'/verify',reason)
    assert state(a)['applicant']=='verified'
    check(a,'/auth/logout',{})
    pw=secrets.token_urlsafe(18)
    mail='guest-a@example.com'
    check(a,'/auth/register',dict(name='Guest A',business='Guest Works',email=mail,password=pw,confirm=pw,city='Pune',country='India',phone='0000000000',consent=True))
    verify=eventually(a,lambda m:m['to']==mail)
    check(a,'/auth/redeem/verify',dict(token=token(verify)))
    check(a,'/auth/login',dict(email=mail,password=pw))
    check(a,'/auth/recovery',dict(email=mail))
    reset=eventually(a,lambda m:m['to']==mail and m['subject']=='Reset password')
    pw=secrets.token_urlsafe(18)
    check(a,'/auth/redeem/reset',dict(token=token(reset),password=pw,confirm=pw))
    check(a,'/users/me',code=401)
    check(a,'/auth/login',dict(email=mail,password=pw))
    assert sum(m['to']==p['contact'] for m in state(a)['inbox'])==1
    print('Live holds, release, onboarding, verification, reset, login and revocation passed')
    old_owner=a.cookies['demo_owner']
    headers={'x-demo-csrf':state(a)['csrf'],'cookie':'demo_owner='+old_owner}
    def reset_once(_):
        with client() as c: return c.post('/sandbox/reset',headers=headers)
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        responses=list(pool.map(reset_once,[0,1]))
    assert sorted(r.status_code for r in responses)==[200,401]
    a.cookies.clear()
    a.cookies.update(next(r for r in responses if r.status_code==200).cookies)
    assert a.cookies['demo_owner']!=old_owner
    assert state(a)['conflict']==['pending','pending'] and state(b)['role']=='admin'
    check(a,f'/breakdowns/{rid}',code=404)
    print('Concurrent reset serialized, old owner revoked, other judge preserved')
if __name__=='__main__':
    with client() as a,client() as b:
        try: checks(a,b)
        finally:
            for c in (a,b):
                if state(c)['active']: control(c,'exit')
