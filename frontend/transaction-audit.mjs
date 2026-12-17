import {chromium} from 'playwright-core'
import {readFileSync} from 'node:fs'
import {strict as assert} from 'node:assert'
const roles=JSON.parse(readFileSync('../backend/.audit-routes','utf8'))
const browser=await chromium.launch({channel:'chrome',headless:true})
const baseURL='http://127.0.0.1:15173'
const time=m=>new Date(Date.now()+m*60000-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16)
async function get(p,path){return (await p.request.get(baseURL+'/api/v1/'+path)).json()}
async function login(role){
 const p=await browser.newPage({baseURL})
 p.setDefaultTimeout(20000)
 await p.goto('/login')
 await p.locator('#f-email').fill(roles[role].email)
 await p.locator('#f-password').fill('isolated-fixture-only')
 await click(p,'Sign in')
 await p.waitForURL('**/app/**')
 return p
}
const click=(el,name)=>el.getByRole('button',{name,exact:true}).click()
const dialog=p=>p.locator('dialog[open]').last()
const input=(p,k)=>dialog(p).locator('[name='+k+']')
let a,b
try{
 a=await login('factory')
 b=await login('supplier')
 const id=roles.factory.paths.find(x=>x.endsWith('/compare')).split('/').at(-2)
 const request=await get(a,'breakdowns/'+id)
 const me=await get(a,'users/me')
 const res=await a.request.post(baseURL+'/api/v1/breakdowns',{headers:{Origin:baseURL,'X-CSRF':me.csrf,'X-Workspace':String(me.workspace)},data:{...request.details,deadline:new Date(Date.now()+3600000).toISOString(),title:'Browser transaction',key:crypto.randomUUID()}})
 assert.equal(res.status(),200)
 const rid=(await res.json()).id
 const t=(await get(b,'sourcing-targets')).find(x=>x.request===rid)
 const stock=(await get(b,'inventory')).find(x=>x.number===t.requirement.number)
 await a.goto('/app/factory/breakdowns/'+rid+'/compare')
 await a.getByText('Eligible shortlist').waitFor()
 await b.goto('/app/supplier/requests/'+t.id)
 await click(b,'Submit offer')
 await dialog(b).locator('select').first().selectOption(String(stock.id))
 await input(b,'price').fill('8.75')
 await input(b,'currency').fill('INR')
 for(const x of ['identity_confirmed','available'])await input(b,x).check()
 for(const [k,m] of [['ready',5],['expires',50],['confirmation',40]])await input(b,k).fill(time(m))
 await click(dialog(b),'Submit offer')
 await click(a,'Reserve')
 await input(a,'terms').fill('Isolated reservation')
 await input(a,'expires').fill(time(30))
 await click(dialog(a),'Reserve')
 await a.locator('dialog[open]').waitFor({state:'hidden'})
 await b.goto('/app/supplier/reservations')
 await a.goto('/app/factory/reservations')
 const booking=(await get(a,'reservations')).find(x=>x.request===rid)
 const name='Manage #'+booking.id
 await click(a,name)
 await click(b,name)
 await click(dialog(b),'Accept terms and expiry')
 await input(b,'reason').fill('Audit confirmed')
 await click(dialog(b),'Accept terms and expiry')
 await dialog(a).getByText('accepted',{exact:true}).waitFor()
 assert.equal((await get(b,'inventory/'+stock.id)).reserved,2)
 console.log('Offer and transactional reservation updates visible across sessions')
 await click(dialog(b),'Ready')
 await input(b,'reason').fill('Audit ready')
 await click(dialog(b),'Ready')
 await dialog(a).getByText('ready',{exact:true}).waitFor()
 await click(dialog(a),'Cancel reservation')
 await input(a,'reason').fill('Release fixture')
 await click(dialog(a),'Cancel reservation')
 await dialog(b).getByText('cancelled',{exact:true}).waitFor()
 assert.equal((await get(b,'inventory/'+stock.id)).reserved,0)
 console.log('Readiness, cancellation and stock release verified live')
}catch(e){
 for(const p of [a,b])if(p)console.log(new URL(p.url()).pathname,await p.locator('[role=alert]').allTextContents())
 throw e
}finally{await browser.close()}
