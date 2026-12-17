import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'

const base=process.argv.includes('--native')?'http://localhost:5173':'http://127.0.0.1:15173'
const roles=JSON.parse(readFileSync('../backend/.audit-routes','utf8'))
const browser=await chromium.launch({channel:'chrome',headless:true})
const consoleErrors=[],pageErrors=[],serverErrors=[]
const password='isolated-fixture-only'

async function newSession(email){
 const ctx=await browser.newContext({baseURL:base,viewport:{width:1366,height:768}})
 const p=await ctx.newPage()
 p.setDefaultTimeout(20000)
 p.on('console',m=>{if(m.type()==='error')consoleErrors.push(p.url()+' :: '+m.text())})
 p.on('pageerror',e=>pageErrors.push(p.url()+' :: '+e.message))
 p.on('response',r=>{if(r.status()>=500)serverErrors.push(r.status()+' '+r.url())})
 await p.goto('/login')
 await p.locator('#f-email').fill(email)
 await p.locator('#f-password').fill(password)
 await p.getByRole('button',{name:'Sign in',exact:true}).click()
 await p.waitForURL('**/app/**')
 return {ctx,p}
}

const click=(el,name)=>el.getByRole('button',{name,exact:true}).click()
const dlg=p=>p.locator('dialog[open]').last()
async function clickPaged(p,loc){
 await p.locator('table tbody tr').first().waitFor()
 while(!(await loc.count())){
  const next=p.getByRole('button',{name:'Next',exact:true})
  if(!(await next.count())||!(await next.isEnabled()))break
  await next.click()
 }
 await loc.first().click()
}
const time=m=>new Date(Date.now()+m*60000-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16)
const run=Date.now()

try{
 const {ctx:facCtx,p:fac}=await newSession(roles.factory.email)
 const {ctx:supCtx,p:sup}=await newSession(roles.supplier.email)

 // 1. Create a breakdown requesting an exact part, then supplier submits an alternative (different part number) -> triggers 'review required'
 const fMe=await (await fac.request.get(base+'/api/v1/users/me')).json()
 const loc=(await (await fac.request.get(base+'/api/v1/locations')).json())[0]
 const machine=(await (await fac.request.get(base+'/api/v1/machines')).json())[0]
 const cat=(await (await fac.request.get(base+'/api/v1/categories')).json())[0]
 const hdrs={Origin:base,'X-CSRF':fMe.csrf,'X-Workspace':String(fMe.workspace)}
 const bdRes=await fac.request.post(base+'/api/v1/breakdowns',{headers:hdrs,data:{
  location:loc.id,machine:machine.id,category:cat.id,manufacturer:'SKF',number:'ORIG-'+run,
  specs:{bore:{value:10,unit:'mm'}},title:'QA Approval Flow '+run,description:'Needs reviewable alternative',
  occurred:new Date(Date.now()-600000).toISOString(),deadline:new Date(Date.now()+7200000).toISOString(),
  severity:'high',urgency:'critical',quantity:1,conditions:['new'],exact:false,alternatives:'review',
  pools:['approved'],radius:100,peer_authorized:false,preference:'pickup',key:'qa-app-'+run
 }})
 assert.equal(bdRes.status(),200)
 const rid=(await bdRes.json()).id

 // Supplier submits an alternative offer (ALT-...) with PDF attachment
 const target=(await (await sup.request.get(base+'/api/v1/sourcing-targets')).json()).find(x=>x.request===rid)
 assert(target,'Supplier target should exist')
 await sup.goto('/app/supplier/requests/'+target.id)
 await click(sup,'Submit offer')
 const oDlg=dlg(sup)
 await oDlg.locator('#f-category').selectOption(String(cat.id))
 await oDlg.locator('#f-manufacturer').fill('FAG')
 await oDlg.locator('#f-number').fill('ALT-'+run)
 await oDlg.getByRole('spinbutton',{name:'bore',exact:true}).fill('10')
 await oDlg.getByLabel('bore unit').selectOption('mm')
 await oDlg.locator('#f-condition').selectOption('new')
 await oDlg.locator('#f-quantity').fill('1')
 await oDlg.locator('#f-location option').nth(1).evaluate(o=>{o.selected=true;o.parentElement.dispatchEvent(new Event('change',{bubbles:true}))})
 await oDlg.locator('#f-price').fill('25')
 await oDlg.locator('#f-currency').fill('INR')
 await oDlg.locator('[name=available]').check()
 await oDlg.locator('[name=identity_confirmed]').check()
 await oDlg.locator('[name=documentation]').check()
 await oDlg.locator('#f-ready').fill(time(5))
 await oDlg.locator('#f-expires').fill(time(60))
 await oDlg.locator('#f-confirmation').fill(time(50))
 await oDlg.locator('#f-files').setInputFiles({name:'alt-spec.pdf',mimeType:'application/pdf',buffer:Buffer.from('%PDF-1.4\n%%EOF')})
 await click(oDlg,'Submit offer')
 await sup.locator('dialog[open]').waitFor({state:'hidden'})

 // 2. Technical reviewer opens /app/factory/approvals, inspects offer, and Approves alternative
 await fac.goto('/app/factory/approvals')
 const assessmentsRes = await fac.request.get(base+'/api/v1/assessments')
 const assessments = assessmentsRes.ok() ? await assessmentsRes.json() : []
 const altOffer = (assessments || []).find((a) => String(a.request) === String(rid) && a.details?.number === 'ALT-' + run)
 const targetId = altOffer ? String(altOffer.id) : String(rid)
 await clickPaged(fac, fac.locator('tr').filter({has: fac.getByRole('cell', {name: targetId, exact: true})}).first().getByRole('button', {name: 'Assess'}))
 await dlg(fac).locator('.badge').filter({hasText: 'review required'}).first().waitFor()
 await click(dlg(fac), 'Approve')
 await dlg(fac).locator('[name=reason]').fill('Approved FAG equivalent')
 await click(dlg(fac), 'Approve')
 await fac.locator('dialog[open] button[aria-label=Close]').first().click()
 await fac.locator('dialog[open]').waitFor({state: 'hidden'})

 // 3. Factory reserves approved offer on Compare page, supplier accepts -> full fulfillment -> restoration -> close breakdown!
 await fac.goto('/app/factory/breakdowns/'+rid+'/compare')
 await click(fac,'Reserve')
 await dlg(fac).locator('[name=terms]').fill('QA pickup terms')
 await dlg(fac).locator('#f-expires').fill(time(30))
 await click(dlg(fac),'Reserve')
 await fac.locator('dialog[open]').waitFor({state:'hidden'})

 const booking=(await (await fac.request.get(base+'/api/v1/reservations')).json()).find(x=>x.request===rid)
 assert(booking,'Reservation should exist')
 const mBtn='Manage #'+booking.id

 await sup.goto('/app/supplier/reservations')
 await clickPaged(sup,sup.getByRole('button',{name:mBtn,exact:true}))
 await click(dlg(sup),'Accept terms and expiry')
 await dlg(sup).locator('[name=reason]').fill('Accepted')
 await click(dlg(sup),'Accept terms and expiry')
 await dlg(sup).getByText('accepted',{exact:true}).waitFor()

 // Fulfillment chain: Ready -> Collection arranged -> Handed over -> Received -> Inspection pending -> Accepted
 await click(dlg(sup),'Ready')
 await dlg(sup).locator('[name=reason]').fill('Packed')
 await click(dlg(sup),'Ready')

 await fac.goto('/app/factory/fulfillment')
 await clickPaged(fac,fac.getByRole('button',{name:mBtn,exact:true}))
 await click(dlg(fac),'Collection arranged')
 await dlg(fac).locator('[name=reason]').fill('Courier sent')
 await click(dlg(fac),'Collection arranged')

 await sup.goto('/app/supplier/fulfillment')
 await clickPaged(sup,sup.getByRole('button',{name:mBtn,exact:true}))
 await click(dlg(sup),'Handed over')
 await dlg(sup).locator('[name=reason]').fill('Handed to courier')
 await click(dlg(sup),'Handed over')

 await fac.goto('/app/factory/fulfillment')
 await clickPaged(fac,fac.getByRole('button',{name:mBtn,exact:true}))
 await click(dlg(fac),'Received')
 await dlg(fac).locator('[name=reason]').fill('At gate')
 await click(dlg(fac),'Received')
 await click(dlg(fac),'Inspection pending')
 await dlg(fac).locator('[name=reason]').fill('Inspecting')
 await click(dlg(fac),'Inspection pending')
 await click(dlg(fac),'Accepted')
 await dlg(fac).locator('[name=reason]').fill('Matches spec')
 await dlg(fac).locator('[name=quantity]').fill('1')
 await dlg(fac).locator('[name=condition]').fill('new')
 await click(dlg(fac),'Accepted')
 await dlg(fac).getByText('fulfilled',{exact:true}).waitFor()

 // Restoration chain: Installed -> Test passed -> Restored -> Close breakdown
 await fac.goto('/app/factory/restoration')
 await clickPaged(fac,fac.getByRole('button',{name:mBtn,exact:true}))
 for(const step of ['Installed','Test passed','Restored']){
  await click(dlg(fac),step)
  await dlg(fac).locator('[name=reason]').fill('QA '+step)
  await click(dlg(fac),step)
 }
 await dlg(fac).getByText('restored',{exact:true}).waitFor()
 await fac.goto('/app/factory/breakdowns/'+rid)
 await click(fac,'Close')
 await dlg(fac).locator('[name=reason]').fill('Machine back online')
 await dlg(fac).locator('form').getByRole('button',{name:'Close',exact:true}).click()
 await fac.locator('dialog[open]').waitFor({state:'hidden'})
 await fac.getByText('closed',{exact:true}).first().waitFor()
 await fac.screenshot({path:'../docs/qa/screenshots/breakdown-closed.png',fullPage:true})

 // 4. Team & Workspaces pages render cleanly
 await fac.goto('/app/team')
 await fac.getByText('Pending invitations').waitFor()
 await fac.goto('/app/workspaces')
 await fac.getByText('Select a workspace').waitFor()

 await facCtx.close()
 await supCtx.close()
 assert.equal(consoleErrors.length,0,'Console errors: '+JSON.stringify(consoleErrors))
 assert.equal(pageErrors.length,0,'Page errors: '+JSON.stringify(pageErrors))
 assert.equal(serverErrors.length,0,'5xx errors: '+JSON.stringify(serverErrors))
 console.log('QA Role & Workflow E2E (approvals, reservation, fulfillment, restoration, close, team, workspaces) passed')
}finally{
 await browser.close()
}
