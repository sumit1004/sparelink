import {chromium} from 'playwright-core'
import {randomBytes} from 'node:crypto'
import assert from 'node:assert/strict'

const origin='http://127.0.0.1:8787'
const browser=await chromium.launch({channel:'chrome'})
const p=await browser.newPage({baseURL:origin,viewport:{width:1366,height:940}})
const issues=[]
p.on('pageerror',e=>issues.push(e.name))
p.on('response',r=>{if(r.status()>=400)issues.push([new URL(r.url()).pathname,r.status()])})
const click=async name=>p.getByRole('button',{name,exact:true}).first().click()
const fill=async(k,v)=>p.locator('#f-'+k).fill(v)
const status=async()=>await (await p.request.get('/sandbox/status')).json()
const identity=async r=>{
 await p.getByLabel('Acting identity').selectOption(r)
 await p.locator('.demoNotice[role=status]').waitFor({state:'hidden'})
 await p.locator('.workspace h1').waitFor()
 assert.equal((await status()).role,r)
}
const inbox=async purpose=>{
 await p.goto('/demo/inbox')
 await p.getByRole('link',{name:'Open '+purpose+' link'}).click()
}
try{
 await p.goto('/demo')
 await click('Start sandbox')
 await p.getByText('Explore by role').waitFor({timeout:60000})
 await identity('onboarding')
 for(let i=1;i<=7;i++){
  await p.locator('.stepsBar button.active').filter({hasText:i+'.'}).waitFor()
  if(i===2){
   await fill('contact','onboarding@example.com')
   await fill('phone','0000000000')
  }
  if(i===5)await fill('industry','Conveyor components')
  if(i===6)await p.locator('#f-files').setInputFiles('public/sample-bearing.pdf')
  await click('Save & Continue')
 }
 await p.locator('.stepsBar button.active').filter({hasText:'8.'}).waitFor()
 await p.reload()
 await p.locator('.stepsBar button.active').filter({hasText:'8.'}).waitFor()
 assert(!(await status()).inbox.some(m=>m.to==='onboarding@example.com'))
 await click('Submit for verification')
 await p.locator('.panel-head .badge.submitted').waitFor()
 await identity('admin')
 await p.goto('/app/admin/businesses')
 const row=p.locator('tr',{hasText:'Juniper Press'})
 await row.getByRole('button',{name:'Review'}).click()
 const dialog=p.locator('dialog[open]').last()
 await dialog.getByRole('button',{name:'Verify',exact:true}).click()
 await dialog.locator('[name=reason]').fill('Checked sample submission')
 await dialog.getByRole('button',{name:'Verify',exact:true}).click()
 await row.locator('.badge.verified').first().waitFor()
 assert.equal((await status()).inbox.filter(m=>m.to==='onboarding@example.com').length,1)
 console.log('Eight steps, draft reload, document, single confirmation and admin verification passed')
 await p.goto('/app/admin/overview')
 await click('Sign out')
 await p.waitForURL('**/login')
 const email='guest@example.com',pass=randomBytes(24).toString('hex'),changed=randomBytes(24).toString('hex')
 await p.goto('/register')
 for(const [k,v] of Object.entries({name:'Rowan Gale',email,phone:'0000000000',password:pass,confirm:pass,business:'Fictional gears',country:'India',city:'Pune'}))await fill(k,v)
 await p.locator('[name=consent]').check()
 await click('Create account')
 await p.locator('main').getByText(/Account created/).waitFor()
 await inbox('verify email')
 await click('Verify email')
 await p.getByText(/Email verified/).first().waitFor()
 await p.goto('/forgot')
 await fill('email',email)
 await click('Continue')
 await p.locator('main').getByText(/If eligible/).waitFor()
 await inbox('reset password')
 await fill('password',changed);await fill('confirm',changed)
 await click('Continue')
 await p.locator('main').getByText(/Password changed/).waitFor()
 await p.goto('/login')
 await fill('email',email);await fill('password',changed)
 await click('Sign in')
 await p.waitForURL('**/app/onboarding')
 assert.deepEqual(issues,[])
 console.log('Synthetic registration, inbox links, verification, recovery and sign-in passed')
}finally{
 const d=await status()
 if(d.active)await p.request.post('/sandbox/exit',{headers:{origin,'x-demo-csrf':d.csrf}})
 await browser.close()
}
