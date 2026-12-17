import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {mkdirSync} from 'node:fs'
const dir='../docs/demo/screenshots/'
mkdirSync(dir,{recursive:true})
const browser=await chromium.launch({channel:'chrome'})
const origin='http://127.0.0.1:8787',publicUrl='http://localhost:5173'
const errors=[],timings={},begin=Date.now()
const page=await browser.newPage({viewport:{width:1440,height:960}})
page.setDefaultTimeout(30000)
page.on('pageerror',e=>errors.push(e.message))
page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,100))})
page.on('response',r=>{if(r.status()>=400)errors.push([new URL(r.url()).pathname,r.status()])})
page.on('dialog',d=>d.accept())
const click=async name=>page.getByRole('button',{name,exact:true}).first().click()
const link=async name=>page.getByRole('link',{name,exact:true}).first().click()
const ready=async()=>{
 await page.locator('.demoNotice[role=status]').waitFor({state:'hidden'})
 await page.waitForTimeout(350)
 if(await page.locator('.demoNotice[role=alert]').count())throw Error(await page.locator('.demoNotice[role=alert]').innerText())
}
const shot=async n=>{await ready();await page.screenshot({path:dir+n+'.png'})}
const check=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow at '+page.viewportSize().width+' '+new URL(page.url()).pathname)
const state=async()=>await (await page.request.get(origin+'/sandbox/status')).json()
async function role(r){
 const t=Date.now()
 await page.getByLabel('Acting identity').selectOption(r)
 await ready()
 await page.locator('.workspace h1').waitFor()
 assert.equal((await state()).role,r)
 timings['switch '+r]=Date.now()-t
}
async function widths(){
 for(const w of [320,360,390,768,1024,1280,1440,1920]){
  await page.setViewportSize({width:w,height:940});await page.waitForTimeout(100);await check()
 }
 await page.setViewportSize({width:1440,height:960})
}
try{
 await page.goto(publicUrl)
 await page.getByRole('link',{name:'Explore Live Demo'}).waitFor()
 await widths();await shot('landing')
 let t=Date.now()
 await link('Explore Live Demo')
 await page.getByText('Start sandbox').waitFor()
 timings.entry=Date.now()-t
 await widths();await shot('entry')
 t=Date.now()
 await click('Start sandbox')
 await page.getByText('From breakdown to restart').first().waitFor({timeout:60000})
 timings.provision=Date.now()-t
 console.log('Sandbox ready',timings)
 await widths();await shot('hub')
 await page.getByText('Free exploration',{exact:false}).first().click()
 await shot('roles')
 await page.evaluate(()=>scrollTo(0,0))
 t=Date.now()
 await click('Factory dashboard')
 await page.locator('.workspace h1').waitFor();await ready()
 timings.dashboard=Date.now()-t
 await shot('factory')
 await link('Inventory');await page.getByText('HP-210',{exact:false}).first().waitFor()
 await link('Machines');await page.getByText(/Transfer conveyor/).first().waitFor()
 await click('Demo hub')
 await page.getByRole('button',{name:/Complete workflow simulation/}).click()
 await page.locator('[data-next]').waitFor()
 await ready()
 const start=Date.now()
 let steps=0
 while(steps++<30){
  const button=page.locator('[data-next]')
  if(await page.getByText('Finish exercise').count())break
  const label=await button.innerText()
  console.log(label)
  if(label.includes('Approve replacement'))await shot('technical')
  if(label.includes('Accept and lock'))await shot('reservation')
  if(label.includes('Record dispatched'))await shot('fulfillment')
  if(label.includes('Close breakdown'))await shot('restoration')
  t=Date.now()
  await button.click()
  await ready()
  timings[label]=Date.now()-t
  if(steps===1)await shot('ladder')
  await check()
 }
 const data=await state()
 assert.equal(data.cases.alternative.state,'closed')
 assert.deepEqual(data.cases.alternative.stages,['internal','approved'])
 assert.equal(data.cases.alternative.booking.restoration,'restored')
 assert.equal(data.cases.alternative.booking.state,'fulfilled')
 timings.workflow=Date.now()-start
 await page.locator('[data-next]').click();await ready();await page.waitForURL('**/factory/reports')
 await shot('reports')
 await click('Finish exercise')
 await click('Factory dashboard')
 await link('Messages');await ready()
 const conversation=page.getByRole('row').filter({hasText:'Sorter bearing noise'}).filter({hasText:'Vela Motion'}).first()
 await conversation.getByRole('button',{name:'View'}).click()
 await page.locator('.msg-thread textarea').fill('Please confirm the sample pickup at Bay 1.')
 const refreshed=page.waitForResponse(r=>r.url().endsWith('/api/v1/conversations')&&r.status()===200)
 await click('Send message')
 await refreshed
 await page.getByText('Please confirm the sample pickup at Bay 1.',{exact:true}).waitFor()
 await shot('messages')
 // An independent HTTP client writes without invalidating the browser query cache.
 const me=await (await page.request.get(origin+'/api/v1/users/me')).json()
 const thread=(await (await page.request.get(origin+'/api/v1/conversations')).json()).find(c=>c.title==='Sorter bearing noise'&&c.name==='Vela Motion')
 const res=await page.request.post(origin+'/api/v1/messages/'+thread.id,{headers:{origin,'x-workspace':String(me.workspace),'x-csrf':me.csrf},data:{body:'Gate pass issued for the sample shipment.'}})
 assert.equal(res.status(),200)
 await page.getByText('Gate pass issued for the sample shipment.',{exact:true}).waitFor()
 console.log('Live message visible without navigation')
 for(const r of ['supplier','staff','dealer','dual','maintenance','procurement','technical','inventory','onboarding','applicant','admin']){
  await role(r)
  if(['dealer','supplier','admin'].includes(r))await shot(r)
 }
 await link('Businesses');await ready();await link('Audit');await shot('audit')
 await link('Demo inbox')
 await page.getByText('Team invitation',{exact:true}).waitFor()
 await shot('inbox')
 await click('Tour')
 await page.getByText('Next',{exact:true}).waitFor()
 await click('Next');await ready();await click('Previous');await ready()
 await shot('toolbar')
 for(let i=1;i<10;i++){await click('Next');await ready()}
 await click('Finish')
 t=Date.now();await click('Reset')
 await page.getByText('From breakdown to restart').first().waitFor({timeout:60000})
 timings.reset=Date.now()-t
 assert.deepEqual((await state()).cases,{})
 await page.setViewportSize({width:360,height:820})
 await shot('mobile-hub')
 await page.getByRole('button',{name:/Complete workflow simulation/}).click()
 await page.locator('[data-next]').waitFor()
 for(let i=0;i<5;i++){await ready();await check();await page.locator('[data-next]').click()}
 await ready();await shot('mobile');await check()
 await click('End guide');await role('dealer');await check()
 await click('Exit demo')
 await page.waitForURL(publicUrl+'/login')
 await page.getByText('Sign in to SpareLink').waitFor()
 await link('Register');await page.getByText('Create your workspace').waitFor()
 console.log(JSON.stringify({timings,elapsed:Date.now()-begin,errors}))
 assert.deepEqual(errors,[])
} catch(e){
 console.log('Stopped at',new URL(page.url()).pathname,await page.locator('.demoNotice').allTextContents(),errors)
 throw e
} finally {
 if((await state()).active){
  await page.request.post(origin+'/sandbox/exit',{headers:{origin,'x-demo-csrf':(await state()).csrf}})
 }
 await browser.close()
}
