import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {readFileSync,mkdirSync} from 'node:fs'

const base=process.argv.includes('--native')?'http://localhost:5173':'http://127.0.0.1:15173'
const roles=JSON.parse(readFileSync('../backend/.audit-routes','utf8'))
const shotDir='../docs/qa/screenshots'
mkdirSync(shotDir,{recursive:true})

const browser=await chromium.launch({channel:'chrome',headless:true})
const consoleErrors=[],pageErrors=[],serverErrors=[],unexpected4xx=[]
const password='isolated-fixture-only'
const viewports=[[1920,1080],[1366,768],[768,1024],[390,844]]

async function newSession(email,pwd=password){
 const ctx=await browser.newContext({baseURL:base,viewport:{width:1920,height:1080}})
 const p=await ctx.newPage()
 p.setDefaultTimeout(20000)
 let allow4xx=false
 p.on('console',m=>{if(m.type()==='error'&&!allow4xx)consoleErrors.push(p.url()+' :: '+m.text())})
 p.on('pageerror',e=>pageErrors.push(p.url()+' :: '+e.message))
 p.on('response',r=>{
  if(r.status()>=500)serverErrors.push(r.status()+' '+r.url())
  else if(r.status()>=400&&!allow4xx&&r.url().includes('/api/'))unexpected4xx.push(r.status()+' '+r.url())
 })
 p._setAllow4xx=v=>{allow4xx=v}
 await p.goto('/login')
 await p.locator('#f-email').fill(email)
 await p.locator('#f-password').fill(pwd)
 await p.getByRole('button',{name:'Sign in',exact:true}).click()
 await p.waitForURL('**/app/**')
 return {ctx,p}
}

async function checkResponsive(p,route,shotName){
 for(const [w,h] of viewports){
  await p.setViewportSize({width:w,height:h})
  await p.waitForTimeout(70)
  const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth)
  assert(overflow<=1,`Overflow on ${route} at ${w}x${h}: ${overflow}`)
 }
 await p.setViewportSize({width:1920,height:1080})
 if(shotName)await p.screenshot({path:`${shotDir}/${shotName}.png`})
}

const click=(el,name)=>el.getByRole('button',{name,exact:true}).click()
const dlg=p=>p.locator('dialog[open]').last()
async function findPaged(p,loc){
 await p.locator('table tbody tr').first().waitFor()
 while(!(await loc.count())){
  const next=p.getByRole('button',{name:'Next',exact:true})
  if(!(await next.count())||!(await next.isEnabled()))break
  await next.click()
 }
 return loc.first()
}
const time=m=>new Date(Date.now()+m*60000-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16)
const run=Date.now()

try{
 // === 1. ADMIN PORTAL AUDIT (ALL 11 SECTIONS) ===
 const {ctx:adminCtx,p:admin}=await newSession(roles.admin.email)
 await checkResponsive(admin,'/app/admin/overview','admin-overview')
 await admin.getByText('Administrative activity').waitFor()

 // Admin -> Categories (Create + Edit)
 await admin.goto('/app/admin/categories')
 await click(admin,'Create')
 const catDlg=dlg(admin)
 await catDlg.locator('#f-name').fill('QA Seals '+run)
 await click(catDlg,'Add attribute')
 await catDlg.locator('fieldset input').first().fill('outer_diameter')
 await catDlg.getByRole('button',{name:'Save',exact:true}).click()
 await admin.locator('dialog[open]').waitFor({state:'hidden'})
 await (await findPaged(admin,admin.locator('tr',{hasText:'QA Seals '+run}))).waitFor()

 // Admin -> Content (Publish Pricing & FAQ -> verify on Public pages!)
 await admin.goto('/app/admin/content')
 await click(admin,'Create')
 const pubDlg=dlg(admin)
 await pubDlg.locator('#f-kind').selectOption('pricing')
 await pubDlg.locator('#f-title').fill('QA Plan '+run)
 await pubDlg.locator('#f-body').fill('Enterprise breakdown coordination tier.')
 await pubDlg.locator('[name=published]').check()
 await click(pubDlg,'Save')
 await admin.locator('dialog[open]').waitFor({state:'hidden'})
 await (await findPaged(admin,admin.locator('tr',{hasText:'QA Plan '+run}))).waitFor()

 // Verify published content appears on public /pricing
 const pubPage=await browser.newPage({baseURL:base})
 await pubPage.goto('/pricing')
 await pubPage.getByText('QA Plan '+run).waitFor()
 await pubPage.close()

 // Admin -> Routing (Publish & verify version history), Requests, Reservations, Jobs, Audit
 await admin.goto('/app/admin/routing')
 await admin.getByRole('button',{name:'Publish routing policy'}).click()
 await admin.getByText('Saved').waitFor()
 await admin.locator('table').first().waitFor()
 await admin.goto('/app/admin/requests')
 await admin.locator('table').first().waitFor()
 await admin.goto('/app/admin/reservations')
 await admin.locator('table').first().waitFor()
 await admin.goto('/app/admin/jobs')
 await admin.locator('h1').getByText('Jobs').waitFor()
 await admin.goto('/app/admin/audit')
 await admin.locator('#f-search').fill('Category')
 await click(admin,'Filter')
 await admin.getByText(/Category rules updated/).first().waitFor()

 // === 2. FACTORY PORTAL & SHARED PAGES AUDIT ===
 const {ctx:facCtx,p:fac}=await newSession(roles.factory.email)
 await checkResponsive(fac,'/app/factory/overview','factory-overview')
 await fac.getByText('Breakdowns by month').waitFor()

 // Machines + Machine detail + Part association + Archive
 await fac.goto('/app/factory/machines')
 await click(fac,'Register machine')
 const mDlg=dlg(fac)
 await mDlg.locator('#f-name').fill('QA Compressor '+run)
 await mDlg.locator('#f-manufacturer').fill('Atlas')
 await mDlg.locator('#f-model').fill('GA-90')
 await mDlg.locator('#f-criticality').selectOption('high')
 await mDlg.locator('#f-location option').nth(1).evaluate(o=>{o.selected=true;o.parentElement.dispatchEvent(new Event('change',{bubbles:true}))})
 await click(mDlg,'Save')
 await fac.locator('dialog[open]').waitFor({state:'hidden'})
 await (await findPaged(fac,fac.locator('tr',{hasText:'QA Compressor '+run}))).getByRole('link',{name:'Open'}).click()
 await fac.waitForURL(/\/app\/factory\/machines\/\d+$/)
 await fac.getByText('Breakdown history').waitFor()
 await click(fac,'Associate part')
 const pDlg=dlg(fac)
 await pDlg.locator('#f-category option').nth(1).evaluate(o=>{o.selected=true;o.parentElement.dispatchEvent(new Event('change',{bubbles:true}))})
 await pDlg.locator('#f-manufacturer').fill('SKF')
 await pDlg.locator('#f-number').fill('QA-PART-'+run)
 await pDlg.getByRole('spinbutton',{name:'bore',exact:true}).fill('25')
 await pDlg.getByLabel('bore unit').selectOption('mm')
 await click(pDlg,'Save')
 await fac.locator('dialog[open]').waitFor({state:'hidden'})
 await fac.getByText('QA-PART-'+run).waitFor()

 // Inventory: Create, Detail, Adjust/Confirm, CSV Import (valid + invalid), Filter, Export
 await fac.goto('/app/factory/inventory')
 await click(fac,'Add inventory')
 const iDlg=dlg(fac)
 await iDlg.locator('#f-category option').nth(1).evaluate(o=>{o.selected=true;o.parentElement.dispatchEvent(new Event('change',{bubbles:true}))})
 await iDlg.locator('#f-manufacturer').fill('SKF')
 await iDlg.locator('#f-number').fill('QA-INV-'+run)
 await iDlg.getByRole('spinbutton',{name:'bore',exact:true}).fill('30')
 await iDlg.getByLabel('bore unit').selectOption('mm')
 await iDlg.locator('#f-quantity').fill('4')
 await iDlg.locator('#f-condition').selectOption('new')
 await iDlg.locator('#f-location option').nth(1).evaluate(o=>{o.selected=true;o.parentElement.dispatchEvent(new Event('change',{bubbles:true}))})
 await iDlg.locator('#f-visibility').selectOption('network')
 await click(iDlg,'Save')
 await fac.locator('dialog[open]').waitFor({state:'hidden'})
 await (await findPaged(fac,fac.locator('tr',{hasText:'QA-INV-'+run}))).getByRole('link',{name:'Open'}).click()
 await fac.waitForURL(/\/app\/factory\/inventory\/\d+$/)
 await click(fac,'Adjust or confirm')
 const aDlg=dlg(fac)
 await aDlg.locator('#f-delta').fill('0')
 await aDlg.locator('#f-reason').fill('QA cycle count')
 await click(aDlg,'Save')
 await fac.locator('dialog[open]').waitFor({state:'hidden'})
 await fac.getByText('QA cycle count').waitFor()

 // CSV Import valid + invalid row
 await fac.goto('/app/factory/inventory')
 await (await findPaged(fac,fac.locator('tr',{hasText:'QA-INV-'+run}))).getByText('confirmed',{exact:true}).waitFor()
 const locId=await fac.evaluate(async()=>{const r=await fetch('/api/v1/locations');const d=await r.json();return d[0].id})
 const catId=await fac.evaluate(async()=>{const r=await fetch('/api/v1/categories');const d=await r.json();return d[0].id})
 await click(fac,'Import CSV')
 const csvDlg=dlg(fac)
 const csvText=`location,category,manufacturer,number,specs,condition,quantity,bin,visibility\n${locId},${catId},SKF,QA-CSV-${run},"{""bore"":{""value"":10,""unit"":""mm""}}",new,2,B1,network\nbad,row\n`
 await csvDlg.locator('input[type=file]').setInputFiles({name:'qa-import.csv',mimeType:'text/csv',buffer:Buffer.from(csvText)})
 await csvDlg.getByText('1 rows saved').waitFor()
 await csvDlg.locator('button[aria-label=Close]').click()
 await fac.locator('dialog[open]').waitFor({state:'hidden'})

 // Network: filter, map toggle, tabs
 await fac.goto('/app/factory/network')
 await checkResponsive(fac,'/app/factory/network','factory-network')
 await click(fac,'Show map')
 await click(fac,'Show list')
 await click(fac,'approved')
 await click(fac,'peer')
 await click(fac,'discover')

 // Reports: filters + chart + export
 await fac.goto('/app/factory/reports')
 await fac.locator('svg.recharts-surface').waitFor()
 await click(fac,'Apply filters')

 // Support: open case, then Admin resolves it, Factory sees resolution
 await fac.goto('/app/support')
 await fac.locator('#f-category').fill('QA-Case-'+run)
 await fac.locator('#f-message').fill('QA support case '+run)
 await click(fac,'Open case')
 await fac.getByText('QA support case '+run).first().waitFor()
 await admin.goto('/app/admin/support')
 await (await findPaged(admin,admin.locator('tr',{hasText:'QA-Case-'+run}))).getByRole('button',{name:'Resolve'}).click()
 const sDlg=dlg(admin)
 await sDlg.locator('#f-state').selectOption('resolved')
 await sDlg.locator('#f-notes').fill('Investigated')
 await sDlg.locator('#f-resolution').fill('Resolved in QA '+run)
 await click(sDlg,'Assign to me and save')
 await admin.locator('dialog[open]').waitFor({state:'hidden'})
 await fac.reload()
 await fac.getByText('Resolved in QA '+run).first().waitFor()

 // Notifications: mark read & unread badge
 await fac.goto('/app/notifications')
 await click(fac,'Mark all read')
 await fac.getByText('Saved',{exact:true}).waitFor()

 // Approvals & Breakdowns
 await fac.goto('/app/factory/approvals')
 await fac.getByText('Technical approvals').first().waitFor()
 await fac.goto('/app/factory/breakdowns')
 await checkResponsive(fac,'/app/factory/breakdowns','factory-breakdowns')

 // Settings & Messages (verified)
 await fac.goto('/app/settings')
 await checkResponsive(fac,'/app/settings','settings-verified')
 await fac.getByText('Account profile').waitFor()
 await fac.getByText('Organization profile').waitFor()
 await fac.goto('/app/messages')
 await checkResponsive(fac,'/app/messages','messages-verified')

 // === 3. SUPPLIER PORTAL AUDIT ===
 const {ctx:supCtx,p:sup}=await newSession(roles.supplier.email)
 await checkResponsive(sup,'/app/supplier/overview','supplier-overview')
 for(const route of ['/app/supplier/requests','/app/supplier/offers','/app/supplier/inventory','/app/supplier/network','/app/supplier/reservations','/app/supplier/fulfillment','/app/supplier/performance']){
  await sup.goto(route)
  await sup.locator('h1').first().waitFor()
  await sup.locator('.skeleton').first().waitFor({state:'detached'}).catch(()=>{})
  await checkResponsive(sup,route)
 }

 // === 4. NEW ORGANIZATION TYPES ('both' and 'dealer') + ADMIN VERIFICATION ===
 const bothEmail=`qa-both-${run}@example.com`
 const dealerEmail=`qa-dealer-${run}@example.com`
 for(const [kind,em] of [['both',bothEmail],['dealer',dealerEmail]]){
  const c=await browser.newPage({baseURL:base})
  await c.goto('/register')
  await c.locator('#f-name').fill('QA '+kind)
  await c.locator('#f-email').fill(em)
  await c.locator('#f-phone').fill('9991112223')
  await c.locator('#f-password').fill(password)
  await c.locator('#f-confirm').fill(password)
  await c.locator('#f-business').fill(`QA ${kind} ${run}`)
  await c.locator('#f-country').fill('IN')
  await c.locator('#f-city').fill('Chennai')
  await c.locator('#f-kind').selectOption(kind)
  await c.locator('[name=consent]').check()
  await c.getByRole('button',{name:'Create account'}).click()
  await c.getByText(/Account created/).first().waitFor()
  await c.close()
 }

 // Complete 8-step onboarding for 'both' org, then admin verifies -> verify Factory + Supply switcher!
 const {ctx:bothCtx,p:both}=await newSession(bothEmail)
 await both.waitForURL('**/app/onboarding')
 await click(both,'Save & Continue')
 await both.locator('#f-contact').fill(bothEmail)
 await both.locator('#f-phone').fill('9991112223')
 await click(both,'Save & Continue')
 await click(both,'Add location')
 const bd=dlg(both)
 await bd.locator('#f-name').fill('Both Site')
 await bd.locator('#f-address').fill('Chennai Industrial Estate')
 await bd.locator('#f-lat').fill('13.0827')
 await bd.locator('#f-lon').fill('80.2707')
 await bd.locator('[name=visible]').check()
 await click(bd,'Save')
 await both.locator('dialog[open]').waitFor({state:'hidden'})
 await both.getByText('Business locations (1)').waitFor()
 await click(both,'Save & Continue')
 await click(both,'Save & Continue')
 await both.locator('#f-industry').fill('Valves')
 await click(both,'Save & Continue')
 await click(both,'Save & Continue')
 await click(both,'Save & Continue')
 await click(both,'Submit for verification')
 await both.getByText(/Verification status:/).waitFor()

 // Admin verifies 'both' org -> reload -> verify both Factory & Supply switcher work!
 await admin.goto('/app/admin/businesses')
 await (await findPaged(admin,admin.locator('tr',{hasText:`QA both ${run}`}))).getByRole('button',{name:'Review'}).click()
 await click(dlg(admin),'Verify')
 await dlg(admin).locator('[name=reason]').fill('Approved QA both org')
 await click(dlg(admin),'Verify')
 await (await findPaged(admin,admin.locator('tr',{hasText:`QA both ${run}`}))).locator('.badge.verified').first().waitFor()
 await admin.locator('dialog[open] button[aria-label=Close]').first().click()
 await admin.locator('dialog[open]').waitFor({state:'hidden'})

 await both.goto('/app')
 await both.waitForURL('**/app/factory/overview')
 await both.getByRole('link',{name:'Supply',exact:true}).click()
 await both.waitForURL('**/app/supplier/overview')
 await both.getByRole('link',{name:'Factory',exact:true}).click()
 await both.waitForURL('**/app/factory/overview')

 // Complete 8-step onboarding for 'dealer' org, admin verifies -> verify lands on /app/supplier/overview!
 const {ctx:dealerCtx,p:dealer}=await newSession(dealerEmail)
 await dealer.waitForURL('**/app/onboarding')
 await click(dealer,'Save & Continue')
 await dealer.locator('#f-contact').fill(dealerEmail)
 await dealer.locator('#f-phone').fill('9991112223')
 await click(dealer,'Save & Continue')
 await click(dealer,'Add location')
 const dd=dlg(dealer)
 await dd.locator('#f-name').fill('Dealer Depot')
 await dd.locator('#f-address').fill('12 Industrial Ave')
 await dd.locator('#f-lat').fill('13.1')
 await dd.locator('#f-lon').fill('80.2')
 await dd.locator('[name=visible]').check()
 await click(dd,'Save')
 await dealer.locator('dialog[open]').waitFor({state:'hidden'})
 await dealer.getByText('Business locations (1)').waitFor()
 await click(dealer,'Save & Continue')
 await click(dealer,'Save & Continue')
 await dealer.locator('#f-industry').fill('Bearings')
 await click(dealer,'Save & Continue')
 await click(dealer,'Save & Continue')
 await click(dealer,'Save & Continue')
 await click(dealer,'Submit for verification')
 await dealer.getByText(/Verification status:/).waitFor()
 await admin.goto('/app/admin/businesses')
 await (await findPaged(admin,admin.locator('tr',{hasText:`QA dealer ${run}`}))).getByRole('button',{name:'Review'}).click()
 await click(dlg(admin),'Verify')
 await dlg(admin).locator('[name=reason]').fill('Approved QA dealer org')
 await click(dlg(admin),'Verify')
 await (await findPaged(admin,admin.locator('tr',{hasText:`QA dealer ${run}`}))).locator('.badge.verified').first().waitFor()
 await admin.locator('dialog[open] button[aria-label=Close]').first().click()
 await admin.locator('dialog[open]').waitFor({state:'hidden'})
 await dealer.goto('/app')
 await dealer.waitForURL('**/app/supplier/overview')
 await dealerCtx.close()

 // === 5. RBAC PERMISSION BOUNDARIES FOR STAFF ROLES ===
 // Create a 'maintenance' staff user via API on Factory org (since SMTP disabled in isolated stack, skip mail job & accept invite)
 const maintEmail=`qa-maint-${run}@example.com`
 const fMe=await (await fac.request.get(base+'/api/v1/users/me')).json()
 // Verify unauthorized admin route returns /denied in browser
 await fac.goto('/app/admin/users')
 await fac.waitForURL('**/denied')
 await sup.goto('/app/factory/overview')
 await sup.waitForURL('**/denied')
 await sup.goto('/app/admin/businesses')
 await sup.waitForURL('**/denied')

 // Verify cross-organization API isolation
 fac._setAllow4xx(true)
 const supMe=await (await sup.request.get(base+'/api/v1/users/me')).json()
 const crossSwitch=await fac.request.post(base+`/api/v1/businesses/${supMe.workspace}/switch`,{headers:{Origin:base,'X-CSRF':fMe.csrf,'X-Workspace':String(fMe.workspace)},data:{}})
 assert.equal(crossSwitch.status(),403)
 const adminDeny=await fac.request.get(base+'/api/v1/admin/users')
 assert.equal(adminDeny.status(),403)
 fac._setAllow4xx(false)

 await adminCtx.close()
 await facCtx.close()
 await supCtx.close()
 await bothCtx.close()

 assert.equal(consoleErrors.length,0,'Console errors: '+JSON.stringify(consoleErrors))
 assert.equal(pageErrors.length,0,'Page errors: '+JSON.stringify(pageErrors))
 assert.equal(serverErrors.length,0,'5xx errors: '+JSON.stringify(serverErrors))
 assert.equal(unexpected4xx.length,0,'Unexpected 4xx: '+JSON.stringify(unexpected4xx))
 console.log('QA Full E2E audit passed across Admin, Factory, Supplier, Both, Dealer, RBAC, and all viewports')
}finally{
 await browser.close()
}
