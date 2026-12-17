import {chromium} from 'playwright-core'
import {strict as assert} from 'node:assert'
const browser=await chromium.launch({channel:'chrome'})
const origin='http://127.0.0.1:8787'
const contexts=await Promise.all([1,2].map(()=>browser.newContext({baseURL:origin})))
const [a,b]=await Promise.all(contexts.map(c=>c.newPage()))
const status=async p=>(await p.request.get('/sandbox/status')).json()
const errors=[]
async function start(p){
 p.on('pageerror',e=>errors.push(e.name))
 await p.goto('/demo')
 const response=p.waitForResponse(r=>r.url().endsWith('/sandbox/start'),{timeout:60000})
 await p.getByRole('button',{name:'Start sandbox'}).click()
 const res=await response
 assert.equal(res.status(),200,(await res.json()).detail)
 await p.getByText('Explore by role').waitFor({timeout:60000})
 const cookies=await p.context().cookies()
 for(const key of ['demo_owner','demo_login']){
  const cookie=cookies.find(c=>c.name===key)
  assert(cookie?.httpOnly&&cookie.sameSite==='Strict'&&cookie.domain==='127.0.0.1')
 }
}
try{
 const t=Date.now()
 await Promise.all([start(a),start(b)])
 const left=await status(a),right=await status(b)
 console.log('Independent Chromium sessions ready in ms',Date.now()-t)
 assert.notEqual(left.csrf,right.csrf)
 await a.getByRole('button',{name:/Complete workflow simulation/}).click()
 await a.waitForURL('**/app/factory/breakdowns/new')
 await a.getByRole('button',{name:/Assisted .*Submit sample breakdown/}).click()
 await a.getByRole('button',{name:'Switch to Supplier staff'}).waitFor()
 const id=(await status(a)).cases.alternative.id
 assert.deepEqual((await status(b)).cases,{})
 assert.equal((await b.request.get('/api/v1/breakdowns/'+id)).status(),404)
 assert.equal((await b.request.post('/sandbox/reset',{headers:{origin,'x-demo-csrf':left.csrf}})).status(),403)
 await b.getByLabel('Acting identity').selectOption('admin')
 await b.waitForURL('**/app/admin/overview')
 assert.equal((await status(a)).role,'maintenance')
 assert.equal((await status(b)).role,'admin')
 assert(!(await (await b.request.get('/api/v1/admin/requests')).text()).includes('Alternative bearing'))
 await b.getByRole('button',{name:'Exit demo'}).click()
 await b.waitForURL('**/login')
 assert.equal((await status(a)).cases.alternative.id,id)
 assert.deepEqual(errors,[])
 console.log('Host-only cookies, separate roles, case isolation, unauthorized reset rejection and independent exit passed')
}finally{
 for(const p of [a,b]){
  const s=await status(p)
  if(s.active)await p.request.post('/sandbox/exit',{headers:{origin,'x-demo-csrf':s.csrf}})
 }
 await browser.close()
}
