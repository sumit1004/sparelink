import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
const origin='http://127.0.0.1:8787'
const browser=await chromium.launch({channel:'chrome'})
const page=await browser.newPage({baseURL:origin,viewport:{width:1280,height:900}})
const errors=[]
page.on('pageerror',e=>errors.push(e.message))
page.on('response',r=>{if(r.status()>=400)errors.push([new URL(r.url()).pathname,r.status()])})
const state=async()=>await (await page.request.get('/sandbox/status')).json()
const wait=async()=>{
 await page.locator('.demoNotice[role=status]').waitFor({state:'hidden'})
 const error=page.locator('.demoNotice[role=alert]')
 if(await error.count())throw Error(await error.innerText())
}
async function next(){
 const btn=page.locator('[data-next]')
 await btn.waitFor({timeout:10000})
 console.log(await btn.innerText())
 await btn.click()
 await wait()
}
const choose=async name=>{
 await page.getByRole('button',{name:'Demo hub',exact:true}).click()
 await page.getByRole('button',{name:new RegExp('^0[1-7] '+name)}).click()
 await wait()
}
try{
 await page.goto('/demo')
 await page.getByText('Start sandbox').click()
 await page.getByText('Explore by role').waitFor({timeout:60000})
 await choose('Supplier timeout')
 await next()
 const started=Date.now()
 assert.equal((await state()).cases.timeout.targets.approved.state,'sent')
 for(const [k,name] of [['internal','Internal stock'],['timeout','Supplier timeout'],['peer','Peer assistance'],['supplier','Approved supplier']]){
  await choose(name)
  if(k==='timeout'){
   await page.waitForFunction(()=>/Switch to Dealer|Submit BR-6208 offer/.test(document.querySelector('[data-next]')?.textContent||''),null,{timeout:100000})
   assert.equal((await state()).cases.timeout.targets.local.state,'sent')
   assert.equal((await state()).cases.timeout.targets.approved.state,'expired')
   console.log('Elapsed to observed timeout',Date.now()-started)
  }
  for(let i=0;i<28;i++){
   if(await page.getByText('Finish exercise').count())break
   await next()
  }
  const data=await state()
  assert.equal(data.cases[k].state,'closed')
  console.log('Closed',name)
 }
 assert.deepEqual(errors,[])
}finally{
 const data=await state()
 if(data.active)await page.request.post('/sandbox/exit',{headers:{origin,'x-demo-csrf':data.csrf}})
 await browser.close()
}
