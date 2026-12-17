"""Additional integration coverage invoked only by the disposable stack."""
from app.workers import *
from app.main import app
from fastapi.testclient import TestClient
import time, uuid

def extra():
    assert env('SPARELINK_MODE')=='audit' and engine.url.port==13386 and engine.url.database=='sparelink_audit'
    assert REDIS=='redis://127.0.0.1:16386/0' and not mail()
    profiles=json.loads(Path('.audit-routes').read_text())
    def send(c,path,status=200,**values):
        resp=c.post('/api/v1/'+path,json=values)
        assert resp.status_code==status,(path,status,resp.status_code)
        return resp.json()
    def auth(role):
        c=TestClient(app,headers={'Origin':ORIGIN})
        info=send(c,'auth/login',email=profiles[role]['email'],password='isolated-fixture-only')
        c.headers.update({'X-Workspace':str(info['workspace'] or ''),'X-CSRF':info['csrf']})
        return c
    def get(c,path,status=200):
        resp=c.get('/api/v1/'+path)
        assert resp.status_code==status,(path,resp.status_code)
        return resp.json()
    def upload(c):
        r=c.post('/api/v1/evidence',files={'file':('audit.pdf',b'%PDF-1.4\n%%EOF','application/pdf')})
        assert r.status_code==200
        return r.json()['id']
    ref=uuid.uuid4().hex[:8]
    admin,buyer,seller=map(auth,['admin','factory','supplier'])
    seller_bid=get(seller,'users/me')['workspace']
    buyer_bid=get(buyer,'users/me')['workspace']
    doc=upload(buyer)
    send(buyer,'businesses/documents',files=[doc])
    assert admin.get('/api/v1/evidence/'+str(doc)).status_code==200
    get(seller,'evidence/'+str(doc),403)
    assert buyer.post('/api/v1/evidence',files={'file':('test.pdf',b'invalid','application/pdf')}).status_code==422
    site=send(buyer,'locations',name='Audit '+ref,address='Audit',lat=15,lon=35)['id']
    send(buyer,'locations?id='+str(site),name='Renamed '+ref,address='Audited',lat=14,lon=34)
    dest=get(seller,'locations')[0]['id']
    get(buyer,'network/route?origin='+str(site)+'&destination='+str(dest),503)
    get(buyer,'locations/geocode?address=Audit',503)
    m=dict(name='Audit '+ref,location=site,manufacturer='Audit',model='Audit',criticality='standard')
    machine=send(buyer,'machines',**m)['id']
    send(buyer,'machines?id='+str(machine),**m,serial=ref)
    stock=get(buyer,'inventory')[0]
    identity={k:stock[k] for k in ['category','manufacturer','number','specs']}
    send(buyer,'parts?machine='+str(machine),**identity)
    part=get(buyer,'machines/'+str(machine))['parts'][0]['id']
    item=send(buyer,'inventory',location=site,quantity=1,condition='new',**identity)['id']
    send(buyer,'inventory?id='+str(item),location=site,quantity=3,condition='new',**identity)
    for kind,id in [('inventory',item),('parts',part),('machines',machine),('locations',site)]:
        send(buyer,f'{kind}/{id}/archive')
    rid=profiles['factory']['paths'][10].split('/')[-2]
    data=get(buyer,'breakdowns/'+rid)['details']
    r=send(buyer,'breakdowns',**dict(data,key=token(),deadline=(now()+timedelta(hours=1)).isoformat()+'Z',pools=['approved','local'],urgency='standard'))['id']
    send(buyer,f'breakdowns/{r}/escalate',reason='Audit')
    candidate=next(x for x in get(seller,'sourcing-targets') if x['request']==r)
    def at(m): return (now()+timedelta(minutes=m)).isoformat()+'Z'
    proposal=dict(**identity,target=candidate['id'],location=dest,quantity=2,condition='new',identity_confirmed=True,available=True,price=10,currency='INR',ready=at(5),confirmation=at(50),expires=at(50),arrangement='purchase')
    o=send(seller,'offers',**proposal)['id']
    send(buyer,f'offers/{o}/withdraw',403,reason='Audit',version=1)
    send(buyer,f'breakdowns/{r}/stop',reason='Audit')
    b=send(buyer,'reservations',offer=o,quantity=2,version=1,terms='Fixture',expires=at(20))['id']
    send(buyer,f'reservations/{b}/accept',403,reason='Audit')
    send(seller,f'reservations/{b}/reject',reason='Audit')
    send(buyer,f'breakdowns/{r}/cancel',reason='Fixture')
    event=get(buyer,'notifications')[0]['id']
    send(buyer,f'notifications/{event}/read')
    assert next(n for n in get(buyer,'notifications') if n['id']==event)['read']
    assert not any(n['id']==event for n in get(seller,'notifications'))
    print('Additional documents, negative provider states, CRUD, escalation, rejection and notification checks passed')
    os.environ.update(SMTP_HOST='127.0.0.1',SMTP_FROM='audit@example.com')
    address='audit-extra-'+ref+'@example.com'
    send(buyer,'invitations',email=address,roles=['inventory'])
    for action in ['resend','revoke']:
        t=next(x for x in get(buyer,'memberships')['invitations'] if x['email']==address)
        send(buyer,f"invitations/{t['id']}/{action}")
    with Session.begin() as s:
        for t in rows(s,Ticket,Ticket.email==address):
            rows(s,Job,Job.key=='ticket:'+str(t.id)).update({'state':'skipped'})
    del os.environ['SMTP_HOST'],os.environ['SMTP_FROM']
    u=get(seller,'users/me')['user']['id']
    for op in ('revoke','suspend','reactivate'):
        send(admin,f'admin/users/{u}/{op}',reason='Fixture')
        if op=='revoke': get(seller,'users/me',401)
    for op in ('suspend','reactivate','documents'):
        send(admin,f'admin/businesses/{seller_bid}/{op}',reason='Fixture')
    seller=auth('supplier')
    biz=get(seller,'businesses/current')
    send(seller,'businesses/current',**{**biz,**biz['profile'],**biz['policies'],'submit':True})
    send(admin,f'admin/businesses/{seller_bid}/verify',reason='Fixture')
    print('Invitation resend/revocation, administrative lifecycle and renewed verification passed')
    ob_client=TestClient(app,headers={'Origin':ORIGIN})
    ob_email=f'audit-onboard-{ref}@example.com'
    ob_reg=dict(name='Onboard Owner',email=ob_email,password='isolated-fixture-only',confirm='isolated-fixture-only',phone='9999999999',business='Onboard Co '+ref,country='IN',city='Pune',kind='factory',consent=True)
    os.environ.update(SMTP_HOST='127.0.0.1',SMTP_FROM='audit@example.com')
    send(ob_client,'auth/register',**ob_reg)
    with Session.begin() as s:
        vt=rows(s,Ticket,Ticket.email==ob_email,Ticket.purpose=='verify',Ticket.state=='pending').one()
        rows(s,Job,Job.key=='ticket:'+str(vt.id)).update({'state':'skipped'})
        vtok=f'{vt.id}.{digest(vt.secret)}'
    send(ob_client,'auth/redeem/verify',token=vtok)
    ob_info=send(ob_client,'auth/login',email=ob_email,password='isolated-fixture-only')
    ob_bid=ob_info['workspace']
    ob_client.headers.update({'X-Workspace':str(ob_bid),'X-CSRF':ob_info['csrf']})
    send(ob_client,'users/preferences',timezone='UTC',email=True,push=False)
    assert get(ob_client,'businesses/current')['state']=='draft'
    send(ob_client,'businesses/current',422,name='Onboard Co '+ref,country='IN',city='Pune',kind='factory',submit=True)
    send(ob_client,'businesses/current',name='Onboard Co '+ref,country='IN',city='Mumbai',kind='factory',submit=False,onboarding_step=1,onboarding_completed=1)
    cur=get(ob_client,'businesses/current')
    assert cur['city']=='Mumbai' and cur['state']=='draft' and cur['profile']['onboarding_step']==1 and cur['profile']['onboarding_completed']==1
    send(ob_client,'businesses/current',422,name='Onboard Co '+ref,country='IN',city='Mumbai',kind='factory',contact='not-an-email',phone='123456',submit=False)
    send(ob_client,'businesses/current',name='Onboard Co '+ref,country='IN',city='Mumbai',kind='factory',contact='  '+ob_email.upper()+'  ',phone='9876543210',submit=False,onboarding_step=2,onboarding_completed=2)
    cur=get(ob_client,'businesses/current')
    assert cur['profile']['contact']==ob_email and cur['profile']['phone']=='9876543210'
    send(ob_client,'businesses/current',422,name='Onboard Co '+ref,country='IN',city='Mumbai',kind='factory',contact=ob_email,phone='9876543210',industry='Bearings',submit=True)
    send(ob_client,'locations',name='Main Plant',address='MIDC Pune',lat=18.52,lon=73.85,visible=True)
    ob_doc=upload(ob_client)
    send(ob_client,'businesses/documents',files=[ob_doc])
    send(ob_client,'businesses/current',name='Onboard Co '+ref,country='IN',city='Mumbai',kind='factory',contact=ob_email,phone='9876543210',industry='Bearings',timezone='Asia/Kolkata',discoverable=True,submit=False,onboarding_step=6,onboarding_completed=7)
    send(ob_client,'businesses/current',name='Onboard Co '+ref,country='IN',city='Delhi',kind='factory',contact=ob_email,phone='9876543210',industry='Bearings',timezone='Asia/Kolkata',discoverable=True,submit=False,onboarding_step=1,onboarding_completed=1)
    cur=get(ob_client,'businesses/current')
    assert cur['city']=='Delhi' and cur['locations_count']==1 and len(cur['files'])==1 and cur['profile']['onboarding_completed']==7
    with Session.begin() as s:
        for e in rows(s,Event,Event.business==ob_bid,Event.sent==False).with_for_update(skip_locked=True).all():
            enqueue_event(s,e)
        assert rows(s,Job,Job.kind.in_(['email','onboarding_mail']),Job.ref==ob_bid).count()==0
        ob_ev_ids=[e.id for e in rows(s,Event,Event.business==ob_bid).all()]
        assert rows(s,Job,Job.kind=='email',Job.ref.in_(ob_ev_ids)).count()==0
    staff_email=f'audit-staff-{ref}@example.com'
    send(ob_client,'invitations',email=staff_email,roles=['maintenance'])
    with Session.begin() as s:
        t=rows(s,Ticket,Ticket.email==staff_email,Ticket.purpose=='invite',Ticket.state=='pending').one()
        rows(s,Job,Job.key=='ticket:'+str(t.id)).update({'state':'skipped'})
        invite_token=f'{t.id}.{digest(t.secret)}'
    staff=TestClient(app,headers={'Origin':ORIGIN})
    send(staff,'auth/register',name='Staff User',email=staff_email,password='isolated-fixture-only',confirm='isolated-fixture-only',phone='1111111111',consent=True,invitation=invite_token)
    staff_info=send(staff,'auth/login',email=staff_email,password='isolated-fixture-only')
    staff.headers.update({'X-Workspace':str(ob_bid),'X-CSRF':staff_info['csrf']})
    send(staff,'businesses/current',403,name='Hijack',country='IN',city='Delhi',kind='factory',contact=staff_email,phone='1',industry='X',submit=True)
    send(staff,'businesses/documents',403,files=[ob_doc])
    send(ob_client,'businesses/current',422,name='Onboard Co '+ref,country='IN',city='Delhi',kind='factory',contact=ob_email,phone='9876543210',industry='Bearings',timezone='Invalid/Zone',discoverable=True,submit=True,onboarding_step=7,onboarding_completed=8)
    with Session.begin() as s:
        assert rows(s,Job,Job.kind=='onboarding_mail',Job.ref==ob_bid).count()==0
    from concurrent.futures import ThreadPoolExecutor
    def submit_once():
        c=TestClient(app,headers={'Origin':ORIGIN})
        c.cookies.update(ob_client.cookies)
        c.headers.update(ob_client.headers)
        return c.post('/api/v1/businesses/current',json=dict(name='Onboard Co '+ref,country='IN',city='Delhi',kind='factory',contact=ob_email,phone='9876543210',industry='Bearings',timezone='Asia/Kolkata',discoverable=True,submit=True,onboarding_step=7,onboarding_completed=8)).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        codes=[f.result() for f in (pool.submit(submit_once),pool.submit(submit_once))]
        assert codes==[200,200],codes
    send(ob_client,'businesses/current',name='Onboard Co '+ref,country='IN',city='Delhi',kind='factory',contact=ob_email,phone='9876543210',industry='Bearings',timezone='Asia/Kolkata',discoverable=True,submit=True,onboarding_step=7,onboarding_completed=8)
    assert get(ob_client,'businesses/current')['state']=='submitted'
    from unittest.mock import patch
    with Session.begin() as s:
        for e in rows(s,Event,Event.business==ob_bid,Event.sent==False).with_for_update(skip_locked=True).all():
            enqueue_event(s,e)
        ob_ev_ids=[e.id for e in rows(s,Event,Event.business==ob_bid,Event.action.in_(['Profile updated','Location saved','Location archived','Business documents attached','Verification submitted'])).all()]
        assert rows(s,Job,Job.kind=='email',Job.ref.in_(ob_ev_ids)).count()==0
        om=rows(s,Job,Job.kind=='onboarding_mail',Job.ref==ob_bid).with_for_update().all()
        assert len(om)==1 and om[0].key==f'onboarding_submitted:{ob_bid}:1'
        om[0].due=now()+timedelta(minutes=5)
        om[0].state='queued'
        om[0].attempts=0
        om_id=om[0].id
    with patch('app.workers.email',side_effect=smtplib.SMTPException('temporary')):
        with Session.begin() as s:
            j=rows(s,Job,Job.id==om_id).with_for_update().one()
            j.attempts+=1
            perform(s,j)
            j.due=now()+timedelta(minutes=5)
            assert j.state=='queued' and rows(s,Business,Business.id==ob_bid).one().state=='submitted'
    sent_payloads=[]
    with patch('app.workers.email',side_effect=lambda to,subj,body,key:sent_payloads.append((to,subj,body,key))):
        with Session.begin() as s:
            j=rows(s,Job,Job.id==om_id).with_for_update().one()
            j.attempts+=1
            perform(s,j)
            assert j.state=='done'
    assert len(sent_payloads)==1 and sent_payloads[0][0]==ob_email and 'pending' in sent_payloads[0][2].lower() and 'not yet verified' in sent_payloads[0][2].lower()
    del os.environ['SMTP_HOST'],os.environ['SMTP_FROM']
    send(admin,f'admin/businesses/{ob_bid}/verify',reason='Verified')
    assert get(ob_client,'businesses/current')['state']=='verified'
    # Verify all factory staff roles (maintenance, procurement, technical, inventory) permission boundaries
    time.sleep(62)
    role_tests={
        'maintenance':('GET','/machines',200,'POST','/approvals/1/approve',403),
        'procurement':('GET','/network',200,'POST','/machines',403),
        'technical':('GET','/assessments',200,'GET','/network',403),
        'inventory':('GET','/inventory',200,'POST','/machines',403),
    }
    os.environ.update(SMTP_HOST='127.0.0.1',SMTP_FROM='audit@example.com')
    for role_name,(ok_m,ok_path,ok_code,deny_m,deny_path,deny_code) in role_tests.items():
        r_email=f'audit-{role_name}-{ref}@example.com'
        send(ob_client,'invitations',email=r_email,roles=[role_name])
        with Session.begin() as s:
            rt=rows(s,Ticket,Ticket.email==r_email,Ticket.purpose=='invite',Ticket.state=='pending').one()
            rows(s,Job,Job.key=='ticket:'+str(rt.id)).update({'state':'skipped'})
            rtok=f'{rt.id}.{digest(rt.secret)}'
        rc=TestClient(app,headers={'Origin':ORIGIN})
        send(rc,'auth/register',name=role_name,email=r_email,password='isolated-fixture-only',confirm='isolated-fixture-only',phone='1111111111',consent=True,invitation=rtok)
        rinfo=send(rc,'auth/login',email=r_email,password='isolated-fixture-only')
        rc.headers.update({'X-Workspace':str(ob_bid),'X-CSRF':rinfo['csrf']})
        get(rc,ok_path.lstrip('/'),ok_code)
        resp=rc.get('/api/v1'+deny_path) if deny_m=='GET' else rc.post('/api/v1'+deny_path,json={'reason':'test','version':1,'name':'x','manufacturer':'x','model':'x','criticality':'high','location':1})
        assert resp.status_code in (deny_code,404),(role_name,deny_path,resp.status_code)
        get(rc,'memberships',403)
    # Also verify supplier_staff cannot access memberships or reports
    sup_staff_email=f'audit-supstaff-{ref}@example.com'
    send(seller,'invitations',email=sup_staff_email,roles=['supplier_staff'])
    with Session.begin() as s:
        st=rows(s,Ticket,Ticket.email==sup_staff_email,Ticket.purpose=='invite',Ticket.state=='pending').one()
        rows(s,Job,Job.key=='ticket:'+str(st.id)).update({'state':'skipped'})
        stok=f'{st.id}.{digest(st.secret)}'
    sc=TestClient(app,headers={'Origin':ORIGIN})
    send(sc,'auth/register',name='Supplier Staff',email=sup_staff_email,password='isolated-fixture-only',confirm='isolated-fixture-only',phone='1111111111',consent=True,invitation=stok)
    sinfo=send(sc,'auth/login',email=sup_staff_email,password='isolated-fixture-only')
    sc.headers.update({'X-Workspace':str(seller_bid),'X-CSRF':sinfo['csrf']})
    get(sc,'sourcing-targets',200)
    get(sc,'memberships',403)
    get(sc,'reports?side=supplier',403)
    del os.environ['SMTP_HOST'],os.environ['SMTP_FROM']
    send(ob_client,'businesses/current',name='Onboard Co '+ref,country='IN',city='Pune',kind='factory',contact=ob_email,phone='9876543210',industry='Bearings',timezone='Asia/Kolkata',discoverable=True,submit=False)
    assert get(ob_client,'businesses/current')['state']=='draft'
    print('Onboarding draft persistence, validation, authorization, documents, idempotent email, submission and re-verification passed')
    orphan=upload(buyer)
    with Session.begin() as s:
        d=s.get(Document,orphan)
        d.created=now()-timedelta(hours=48)
        key='audit-retry:'+ref
        job(s,'cleanup',orphan,key)
        task=rows(s,Job,Job.key==key).one()
        task.state='failed'
        jid=task.id
    send(admin,f'admin/jobs/{jid}/retry')
    for _ in range(30):
        with Session() as s:
            if not s.get(Document,orphan):
                assert s.get(Job,jid).state=='done'
                print('Manual job retry and abandoned upload cleanup passed')
                return
        time.sleep(1)
    raise AssertionError('Cleanup did not execute')
