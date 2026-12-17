import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'

const base=process.argv.includes('--native')?'http://localhost:5173':'http://127.0.0.1:15173'
const browser=await chromium.launch({channel:'chrome',headless:true})
const p=await browser.newPage({baseURL:base,viewport:{width:1440,height:960}})
p.setDefaultTimeout(20000)

const apiErrors=[]
p.on('pageerror',e=>apiErrors.push('pageerror:'+e.message))
p.on('response',async r=>{
 if(r.status()>=500)apiErrors.push(r.status()+' '+r.url())
 if(r.status()===422&&r.url().includes('/businesses/current'))console.log('422 businesses/current:',await r.text().catch(()=>''))
})

const run=Date.now()
const email=`onboard-${run}@example.com`
const password='isolated-fixture-only'
const fill=(k,v)=>p.locator('#f-'+k).fill(v)
const tab=name=>p.locator('.stepsBar button',{hasText:name})

try{
 // 1. Register new business account and sign in
 await p.goto('/register')
 for(const [k,v] of Object.entries({name:'Wizard Tester',email,phone:'9999999999',password,confirm:password,business:'Wizard Co '+run,country:'IN',city:'Pune'})){
  await fill(k,v)
 }
 await p.locator('[name=consent]').check()
 await p.getByRole('button',{name:'Create account'}).click()
 await p.getByText(/Account created/).first().waitFor()

 await p.goto('/login')
 await fill('email',email)
 await fill('password',password)
 await p.getByRole('button',{name:'Sign in',exact:true}).click()
 await p.waitForURL('**/app/onboarding')

 // 2. Verify Step 1 active and future Steps 2..8 locked with clear explanation on click
 await p.locator('.stepsBar button.active').getByText('1. Identity').waitFor()
 await tab('2. Contact').click()
 await p.getByText(/Complete and save Step 1 \(Identity\) before opening Step 2 \(Contact\)/).waitFor()
 await tab('8. Verification').click()
 await p.getByText(/Complete and save Step 1 \(Identity\) before opening Step 8 \(Verification\)/).waitFor()

 // 3. Step 1 (Identity): edit city and Save & Continue -> Step 2
 await fill('city','Mumbai')
 await p.getByRole('button',{name:'Save & Continue',exact:true}).click()
 await p.locator('.stepsBar button.active').getByText('2. Contact').waitFor()
 assert.equal(await p.locator('#f-contact').isVisible(),true)

 // 4. Step 2 (Contact): test email validation, whitespace trim + Save button, then Save & Continue -> Step 3
 await fill('contact','bad-email')
 await fill('phone','9876543210')
 await p.getByRole('button',{name:'Save & Continue',exact:true}).click()
 await p.getByText('Business contact email: enter a valid email address.').waitFor()
 await fill('contact','  '+email+'  ')
 await p.getByRole('button',{name:'Save',exact:true}).click()
 await p.getByText('Saved Contact.').waitFor()
 await p.locator('.stepsBar button.active').getByText('2. Contact').waitFor()
 await p.getByRole('button',{name:'Save & Continue',exact:true}).click()
 await p.locator('.stepsBar button.active').getByText('3. Locations').waitFor()

 // 4b. Verify Messages and Settings show distinct routes/content while unverified, plus Back/Forward/Reload
 await p.getByRole('link',{name:'Messages',exact:true}).click()
 await p.waitForURL('**/app/messages')
 await p.getByText('Sourcing & Business Messages').waitFor()
 await p.getByText('Messaging unlocks after administrator verification.').waitFor()
 await p.getByRole('link',{name:'Settings',exact:true}).click()
 await p.waitForURL('**/app/settings')
 await p.getByText('Account profile').waitFor()
 await p.getByText('Notifications & security').waitFor()
 await p.goBack()
 await p.waitForURL('**/app/messages')
 await p.reload()
 await p.getByText('Sourcing & Business Messages').waitFor()
 await p.goto('/app/onboarding')
 await p.waitForURL('**/app/onboarding')
 await p.locator('.stepsBar button.active').getByText('3. Locations').waitFor()

 // 5. Step 3 (Locations): blocked with 0 locations; persists across reload
 await p.getByRole('button',{name:'Save & Continue',exact:true}).click()
 await p.getByText('Add at least one business location before continuing.').waitFor()
 await p.reload()
 await p.locator('.stepsBar button.active').getByText('3. Locations').waitFor()
 // Reloading restores Step 3; verify Step 1 & Step 2 preserved values across reload
 await tab('1. Identity').click()
 await p.getByRole('button',{name:'Save & Continue',exact:true}).click()
 await tab('2. Contact').click()
 assert.equal(await p.locator('#f-contact').inputValue(),email)
 assert.equal(await p.locator('#f-phone').inputValue(),'9876543210')
 await tab('3. Locations').click()

 // Jump back to Step 1 & Step 2 via step tabs and verify persisted values
 await tab('1. Identity').click()
 assert.equal(await p.locator('#f-city').inputValue(),'Mumbai')
 await tab('2. Contact').click()
 assert.equal(await p.locator('#f-contact').inputValue(),email)
 assert.equal(await p.locator('#f-phone').inputValue(),'9876543210')
 await tab('3. Locations').click()

 // Add location via modal inside Step 3, then Save & Continue -> Step 4
 await p.getByRole('button',{name:'Add location',exact:true}).click()
 const dlg=p.locator('dialog[open]')
 await dlg.locator('#f-name').fill('Main Plant')
 await dlg.locator('#f-address').fill('Plot 42, MIDC')
 await dlg.locator('#f-lat').fill('18.5204')
 await dlg.locator('#f-lon').fill('73.8567')
 await dlg.getByRole('button',{name:'Save',exact:true}).click()
 await p.locator('dialog[open]').waitFor({state:'hidden'})
 await p.getByText('Business locations (1)').waitFor()
 await p.getByRole('button',{name:'Save & Continue',exact:true}).click()
 await p.locator('.stepsBar button.active').getByText('4. Participation').waitFor()

 // 6. Step 4 (Participation): Back preserves entered data, Save & Continue -> Step 5
 await fill('description','Industrial valve plant')
 await fill('hours','24/7')
 await p.getByRole('button',{name:'Back',exact:true}).click()
 await p.locator('.stepsBar button.active').getByText('3. Locations').waitFor()
 await tab('4. Participation').click()
 assert.equal(await p.locator('#f-description').inputValue(),'Industrial valve plant')
 assert.equal(await p.locator('#f-hours').inputValue(),'24/7')
 await p.getByRole('button',{name:'Save & Continue',exact:true}).click()
 await p.locator('.stepsBar button.active').getByText('5. Industry').waitFor()

 // 7. Step 5 (Industry): required industry validation, then Save & Continue -> Step 6
 await p.getByRole('button',{name:'Save & Continue',exact:true}).click()
 await p.getByText('Industry is required').waitFor()
 await fill('industry','Precision Bearings')
 await p.getByRole('button',{name:'Save & Continue',exact:true}).click()
 await p.locator('.stepsBar button.active').getByText('6. Documents').waitFor()

 // 8. Step 6 (Documents): upload PDF, Save & Continue -> Step 7, verify file persisted
 await p.locator('#f-files').setInputFiles({name:'registration-cert.pdf',mimeType:'application/pdf',buffer:Buffer.from('%PDF-1.4\n%%EOF')})
 await p.getByRole('button',{name:'Save & Continue',exact:true}).click()
 await p.locator('.stepsBar button.active').getByText('7. Preferences').waitFor()
 await tab('6. Documents').click()
 await p.getByText('Uploaded documents (1)').waitFor()
 await p.getByText('registration-cert.pdf').waitFor()
 await tab('7. Preferences').click()

 // 9. Step 7 (Preferences): edit timezone and Save & Continue -> Step 8
 await fill('timezone','Asia/Kolkata')
 await p.locator('[name=discoverable]').check()
 await p.getByRole('button',{name:'Save & Continue',exact:true}).click()
 await p.locator('.stepsBar button.active').getByText('8. Verification').waitFor()

 // 10. Logout & re-login -> verify all onboarding progress and state restored from MySQL
 await p.getByTitle('Sign out').click()
 await p.waitForURL('**/login')
 await fill('email',email)
 await fill('password',password)
 await p.getByRole('button',{name:'Sign in',exact:true}).click()
 await p.waitForURL('**/app/onboarding')
 await p.locator('.stepsBar button.active').getByText('8. Verification').waitFor()
 await p.getByText('Mumbai').waitFor()
 await p.getByText('Precision Bearings').waitFor()
 await p.getByText('Asia/Kolkata',{exact:true}).waitFor()
 await tab('1. Identity').click()
 assert.equal(await p.locator('#f-city').inputValue(),'Mumbai')
 await tab('8. Verification').click()

 // 11. Submit for verification -> state becomes submitted, still cannot bypass to factory overview
 await p.getByRole('button',{name:'Submit for verification',exact:true}).click()
 await p.getByText(/Verification status:/).waitFor()
 await p.locator('.panel-head .badge.submitted').waitFor()
 await p.goto('/app/factory/overview')
 await p.waitForURL('**/app/onboarding')

 assert.equal(apiErrors.length,0,JSON.stringify(apiErrors))
 console.log('Full 8-step Business Onboarding Wizard E2E audit passed')
}finally{
 await browser.close()
}
