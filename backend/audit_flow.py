"""Destructive-free API regression scenarios, exclusively for audit_stack.py."""
import httpx, time, uuid, json, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime, timedelta, timezone

ORIGIN='http://127.0.0.1:15173'
URL='http://127.0.0.1:18008/api/v1'
PASSWORD='isolated-fixture-only'
RUN=uuid.uuid4().hex[:8]
reason={'reason':'isolated verification'}
total=0
def when(minutes):
    return (datetime.now(timezone.utc)+timedelta(minutes=minutes)).isoformat()

class Account:
    def __init__(self,name):
        self.email='audit-'+name+'@example.com'
        self.h=httpx.Client(base_url=URL,headers={'Origin':ORIGIN},timeout=30,trust_env=False)
    def req(self,path,data=None,expected=200,files=None):
        global total
        r=self.h.request('GET' if data is None and not files else 'POST',path,json=data,files=files)
        if r.status_code==429:
            time.sleep(61-time.time()%60)
            r=self.h.request('GET' if data is None and not files else 'POST',path,json=data,files=files)
        if r.status_code not in (expected if isinstance(expected,tuple) else (expected,)):
            raise AssertionError((path,expected,r.status_code,r.text[:240] if r.status_code>=400 else 'unexpected success'))
        total+=1
        if r.headers.get('content-type','').startswith('application/json'): return r.json()
        return r.content
    def login(self):
        me=self.req('/auth/login',dict(email=self.email,password=PASSWORD))
        self.bid=me['workspace']
        self.h.headers.update({'X-Workspace':str(self.bid or ''),'X-CSRF':me['csrf']})
        assert self.req('/users/me')['workspace']==self.bid
    def setup(self,kind,lat=10):
        registration=dict(name='Audit fixture',email=self.email,password=PASSWORD,confirm=PASSWORD,phone='0000000000',business=self.email.split('@')[0],country='IN',city='Audit',kind=kind,consent=True)
        self.req('/auth/register',registration)
        self.login()
        self.site=self.req('/locations',dict(name='Audit site',address='Isolated fixture',lat=lat,lon=30,visible=True))['id']
        self.req('/businesses/current',dict(name=registration['business'],country='IN',city='Audit',kind=kind,contact=self.email,phone=registration['phone'],industry='Audit',categories=[category],receiving=True,discoverable=True,peers=True,submit=True))
        admin.req(f'/admin/businesses/{self.bid}/verify',reason)
        assert self.req('/businesses/current')['state']=='verified'
        return registration
    def invite(self,other,kind):
        self.req(f'/network/{other.bid}/invite?kind={kind}',{})
        link=next(b for b in other.req('/network') if b['id']==self.bid)['links'][0]['id']
        other.req(f'/network/{link}/change/accept',{})
        self.req(f'/network/{link}/change/approve',{})
        if kind=='peer':other.req(f'/network/{link}/change/share',{})
        return link
    def stock(self,qty):
        return self.req('/inventory',dict(**part,location=self.site,condition='new',quantity=qty,visibility='network'))['id']
    def upload(self):
        return self.req('/evidence',files={'file':('audit.pdf',b'%PDF-1.4\n%%EOF','application/pdf')})['id']

admin=Account('admin')
admin.login()
assert admin.req('/users/me')['user']['admin']
assert not admin.req('/users/me')['mail']
admin.req('/admin/categories',dict(name='Audit '+RUN,attributes=[dict(name='bore',type='number',units={'mm':1,'cm':10})]))
category=next(c['id'] for c in admin.req('/categories') if c['name']=='Audit '+RUN)
part=dict(manufacturer='Audit',number='Case-'+RUN,category=category,specs={'bore':{'value':10,'unit':'mm'}})
buyer,seller,dealer,peer=[Account(x+'-'+RUN) for x in ['factory','supplier','dealer','peer']]
registration=buyer.setup('factory')
seller.setup('supplier')
dealer.setup('dealer',10.05)
peer.setup('factory',10.25)
buyer.req('/auth/register',registration,409)
buyer.req('/admin/users',None,403)
buyer.req('/users/preferences',dict(timezone='Asia/Kolkata'))
buyer.req('/auth/login',dict(email=buyer.email,password='invalid'),401)
assert buyer.req('/users/me')['workspace']==buyer.bid
assert buyer.h.post('/users/preferences',headers={'X-CSRF':''},json={}).status_code==403
assert buyer.h.post('/users/preferences',headers={'X-Workspace':'0'},json={}).status_code==409
seller.req(f'/businesses/{buyer.bid}/switch',{},403)
buyer.invite(seller,'vendor')
buyer.invite(peer,'peer')
machine=buyer.req('/machines',dict(location=buyer.site,name='Audit machine',manufacturer='Fixture',model='Test',criticality='high'))['id']
buyer.req('/parts?machine='+str(machine),part)
seller.req('/machines/'+str(machine),None,403)
stock=buyer.stock(5)
seller.req('/inventory/'+str(stock),None,403)
buyer.req(f'/inventory/{stock}/adjust',dict(delta=0,**reason))
result=buyer.req('/inventory/imports',files={'file':('items.csv',f'location,category,manufacturer,number,condition,quantity\n{buyer.site},{category},Audit,CSV,new,3\nwrong,row\n','text/csv')})
assert result['count']==len(result['errors'])==1
admin.req('/admin/routing',dict(urgency={'critical':0,'urgent':1,'standard':45},response=10))
print('G authenticated users, tenancy, CSRF, memberships, locations, machines, stock, CSV passed')

def incident(pool='approved',**changes):
    body=dict(**part,title='Isolated case',severity='critical',urgency='critical',description='Audit',occurred=when(-15),deadline=when(120),location=buyer.site,machine=machine,quantity=2,conditions=['new'],alternatives='review',pools=[pool],radius=100,peer_authorized=True,preference='pickup',key=uuid.uuid4().hex)
    edit=changes.pop('edit',0)
    body.update(changes)
    path=f'/breakdowns?id={edit}'
    rid=buyer.req(path,body)['id']
    assert buyer.req(path,body)['id']==rid
    return rid
def details(rid):
    return buyer.req(f'/breakdowns/{rid}')
def target(rid,who):
    return next(t['id'] for t in details(rid)['targets'] if t['supplier']==who.bid and t['state']!='revoked')
def offer(rid,who,**kw):
    v=dict(**part,target=target(rid,who),location=who.site,quantity=2,condition='new',identity_confirmed=True,available=True,price='1.2456',currency='INR',ready=when(10),expires=when(100),confirmation=when(90),arrangement='internal transfer' if who==buyer else 'purchase')
    id=kw.pop('edit',0)
    v.update(kw)
    return who.req('/offers?id='+str(id),v)
def reserve(o,minutes=60,expected=200):
    return buyer.req('/reservations',dict(offer=o['id'],version=o['version'],quantity=2,terms='Audit',expires=when(minutes)),expected).get('id')
def accept(who,id,expected=200):
    return who.req(f'/reservations/{id}/accept',reason,expected)
def finish(who,id,rid,failed=False):
    accept(who,id)
    accept(who,id)
    buyer.req(f'/fulfillments/{id}/received',reason,409)
    who.req(f'/fulfillments/{id}/ready',reason)
    buyer.req(f'/fulfillments/{id}/collection arranged',reason)
    if who==buyer:who.req(f'/fulfillments/{id}/handed over',reason)
    else:
        who.req(f'/fulfillments/{id}/dispatched',reason)
        who.req(f'/fulfillments/{id}/in transit',reason)
    buyer.req(f'/fulfillments/{id}/received',reason)
    assert details(rid)['state']=='received'
    buyer.req(f'/fulfillments/{id}/inspection pending',reason)
    buyer.req(f'/fulfillments/{id}/'+('rejected' if failed else 'accepted'),dict(**reason,quantity=2,condition='damaged' if failed else 'good'))
    if failed:
        assert details(rid)['state']=='unsuccessful'
        buyer.req(f'/breakdowns/{rid}/resume',reason)
        return
    buyer.req(f'/restorations/{id}/restored',reason,422)
    for state in ('installed','test passed','restored'): buyer.req(f'/restorations/{id}/{state}',reason)
    assert details(rid)['state']=='restored' and details(rid)['minutes']>=15
    buyer.req(f'/breakdowns/{rid}/close',reason)

admin.req('/admin/routing',dict(urgency={'critical':0,'urgent':1,'standard':45},response=1))
timed=incident(pools=['internal','approved','local','peer'],urgency='urgent')
assert list(details(timed)['stages'])==['internal']
admin.req('/admin/routing',{})
rid=incident('internal',draft=True)
assert details(rid)['state']=='draft'
incident('internal',edit=rid)
assert details(rid)['targets'][0]['candidates']
o=offer(rid,buyer,stock=stock)
finish(buyer,reserve(o),rid)
assert buyer.req('/inventory/'+str(stock))['available']==3
print('A internal stock through recorded restoration passed')
doc=buyer.upload()
rid=incident(files=[doc])
seller.req(f'/breakdowns/{rid}',None,403)
assert seller.req('/evidence/'+str(doc)).startswith(b'%PDF')
dealer.req('/evidence/'+str(doc),None,403)
t=target(rid,seller)
seller.req(f'/sourcing-targets/{t}/review',reason)
seller.req(f'/messages/{t}',dict(body='Audit message',files=[seller.upload()]))
assert buyer.req(f'/messages/{t}')[0]['body']=='Audit message'
dealer.req(f'/messages/{t}',None,403)
buyer.req(f'/messages/{t}/read',{})
buyer.req('/notifications/0/read',{})
assert all(n['read'] for n in buyer.req('/notifications'))
o=offer(rid,seller,specs={'bore':dict(value=1,unit='cm')},files=[seller.upload()])
assert o['technical']=='eligible'
buyer.req(f"/offers/{o['id']}/inspect",dict(**reason,version=1,rules=1))
assert buyer.req('/rankings/'+str(rid))[0]['evidence']=='independently inspected'
finish(seller,reserve(o),rid)
print('B approved supplier, conversion, files, messaging, delivery and restoration passed')
rid=incident(pools=['internal','approved','local','peer'])
assert {x['pool'] for x in details(rid)['targets']}=={'internal','approved','local','peer'}
dealer.req(f'/sourcing-targets/{target(rid,dealer)}/decline',reason)
loan=offer(rid,peer,arrangement='loan')
book=reserve(loan)
accept(peer,book)
buyer.req(f'/reservations/{book}/cancel',reason)
print('C parallel routing and peer loan passed')
rid=incident()
for change in [dict(specs={}),dict(specs={'bore':dict(value=11,unit='mm')}),dict(specs={'bore':dict(value=10,unit='oz')}),dict(condition='used'),dict(identity_confirmed=False),dict(quantity=1),dict(available=False)]:
    bad=offer(rid,seller,**change)
    reserve(bad,expected=409)
    assert 'excluded' in next(x for x in buyer.req(f'/rankings/{rid}') if x['id']==bad['id'])['ranking']
alternative=offer(rid,seller,manufacturer='Alternative',files=[seller.upload()],documentation=True)
assert alternative['assessment']['classification']=='documented replacement'
oid=alternative['id']
buyer.req(f'/approvals/{oid}/reject',dict(**reason,version=1,rules=1))
reserve(alternative,expected=409)
alt=offer(rid,seller,edit=oid,number='Alternative')
assert alt['technical']=='review required'
buyer.req(f'/approvals/{oid}/approve',dict(**reason,version=1,rules=1),409)
buyer.req(f'/approvals/{oid}/approve',dict(**reason,version=2,rules=1))
assert 'score' in buyer.req(f'/rankings/{rid}')[0]['ranking']
buyer.req(f'/offers/{oid}/history')
seller.req(f'/offers/{oid}/withdraw',dict(**reason,version=2,rules=1))
reserve(alt,expected=409)
print('D rejection, review, revision, ranking and withdrawal passed')
limited=seller.stock(2)
bookings=[reserve(offer(incident(),seller,stock=limited)) for _ in range(2)]
barrier=threading.Barrier(2)
def concurrent(id):
    barrier.wait()
    return seller.h.post(f'/reservations/{id}/accept',json=reason).status_code
with ThreadPoolExecutor(2) as pool: outcome=list(pool.map(concurrent,bookings))
assert sorted(outcome)==[200,409],outcome
winner=bookings[outcome.index(200)]
assert seller.req(f'/inventory/{limited}')['reserved']==2
seller.req(f'/inventory/{limited}/adjust',dict(**reason,delta=-1),409)
buyer.req(f'/reservations/{winner}/cancel',reason)
assert seller.req(f'/inventory/{limited}')['reserved']==0
print('E simultaneous acceptance',outcome,'and release passed')
expiry=incident()
booking=reserve(offer(expiry,seller,stock=limited),minutes=.22)
accept(seller,booking)
open_case=incident()
open_target=target(open_case,seller)
offer(open_case,seller,confirmation=when(.18))
buyer.req('/support',dict(category='Audit',request=open_case,message='Audit issue'))
buyer.req('/contact',dict(name='Audit',business='Fixture',phone='0000',email=buyer.email,category='Audit',message='Audit',consent=True))
case=admin.req('/admin/support')[-1]
admin.req('/admin/support/'+str(case['id']),dict(state='resolved',notes='Fixture',resolution='Verified'))
admin.req('/admin/content',dict(kind='faq',title='Isolated audit',body='Fixture',published=True))
assert buyer.req('/public-content')
for path in ('overview','businesses','users','categories','routing','requests','reservations','jobs','support','content','audit'):
    admin.req('/admin/'+path)
for path in ('reports','memberships','machines','parts','assessments','reservations','fulfillments','restorations','conversations','support','breakdowns?sort=deadline&export=true'):
    buyer.req('/'+path)
seller.req('/reports?side=supplier')
seller.req('/sourcing-targets')
seller.req('/offers')
routes=dict(factory=dict(email=buyer.email,paths=['/app/factory/'+k for k in ('overview','machines',f'machines/{machine}','inventory',f'inventory/{stock}','network','breakdowns','breakdowns/new',f'breakdowns/{open_case}',f'breakdowns/{open_case}/edit',f'breakdowns/{open_case}/compare','reservations','fulfillment','approvals','restoration','reports')]+['/app/'+k for k in ('settings','notifications','messages','support','team','workspaces','onboarding')]),supplier=dict(email=seller.email,paths=['/app/supplier/'+k for k in ('overview','requests',f'requests/{open_target}','inventory',f'inventory/{limited}','offers','network','reservations','fulfillment','performance')]),admin=dict(email=admin.email,paths=['/app/admin/'+k for k in ('overview','businesses','users','categories','routing','requests','reservations','jobs','support','content','audit')]))
Path(__file__).with_name('.audit-routes').write_text(json.dumps(routes))
print('Admin, reports, support and route setup passed')
for _ in range(50):
    if details(expiry)['reservations'][0]['state']=='expired' and details(open_case)['offers'][0]['availability']=='expired':break
    time.sleep(2)
else:raise AssertionError('Background expiry did not complete')
assert seller.req(f'/inventory/{limited}')['reserved']==0
print('F automatic reservation/availability expiry and release passed, API assertions',total)
failure=incident()
finish(seller,reserve(offer(failure,seller)),failure,True)
assert details(failure)['version']==2
buyer.req(f'/breakdowns/{failure}/cancel',reason)
assert details(failure)['state']=='cancelled'
mixed=incident()
offer(mixed,seller,currency='INR')
offer(mixed,seller,currency='USD',ready=when(200))
ranks=buyer.req(f'/rankings/{mixed}')
assert all('price' in x['ranking']['omitted'] for x in ranks)
assert [x['ranking']['deadline'] for x in ranks]==['on time','expected late']
admin.req('/admin/categories?id='+str(category),dict(name='Audit '+RUN,attributes=[dict(name='bore',type='number',units={'mm':1,'cm':10})]))
new=offer(mixed,seller,manufacturer='Alternate')
buyer.req('/approvals/'+str(new['id'])+'/approve',dict(**reason,version=1,rules=1),409)
buyer.req('/approvals/'+str(new['id'])+'/approve',dict(**reason,version=1,rules=2))
revoked=incident('peer')
tid=target(revoked,peer)
peer_offer=offer(revoked,peer,arrangement='loan')
link=next(x for x in peer.req('/network') if x['id']==buyer.bid)['links'][0]['id']
peer.req(f'/network/{link}/change/private',{})
peer.req(f'/messages/{tid}',None,403)
reserve(peer_offer,expected=409)
peer.req(f'/network/{link}/change/share',{})
assert buyer.req(f'/breakdowns/{failure}')['targets'][0]['state']=='revoked'
print('Inspection failure, resume, cancellation, mixed currencies, late fallback, rule versions and sharing revocation passed')
for _ in range(125):
    progress=details(timed)
    if len(progress['targets'])==4:
        assert len({t['supplier'] for t in progress['targets']})==4
        assert progress['targets'][0]['state']=='expired'
        print('Timed ladder and response timeout passed',sorted(progress['stages']),total)
        break
    time.sleep(2)
else: raise AssertionError('No timed escalation')
