import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {mkdirSync} from 'node:fs'

const base=process.argv.includes('--native')?'http://localhost:5173':'http://127.0.0.1:15173'
const shotDir='../docs/qa/screenshots'
mkdirSync(shotDir,{recursive:true})

const browser=await chromium.launch({channel:'chrome',headless:true})
const p=await browser.newPage({baseURL:base,viewport:{width:1920,height:1080}})
p.setDefaultTimeout(20000)

const consoleErrors=[],pageErrors=[],serverErrors=[],unexpected4xx=[]
let allowExpected4xx=false
p.on('console',m=>{
 if(m.type()==='error'&&!allowExpected4xx)consoleErrors.push(p.url()+' :: '+m.text())
})
p.on('pageerror',e=>pageErrors.push(p.url()+' :: '+e.message))
p.on('response',r=>{
 if(r.status()>=500&&!(allowExpected4xx&&r.status()===503&&r.url().endsWith('/auth/recovery')))serverErrors.push(r.status()+' '+r.url())
 else if(r.status()>=400&&r.status()<500&&!allowExpected4xx&&r.url().includes('/api/'))unexpected4xx.push(r.status()+' '+r.url())
})

const viewports=[[1920,1080],[1366,768],[768,1024],[390,844]]
async function checkLayout(route){
 for(const [w,h] of viewports){
  await p.setViewportSize({width:w,height:h})
  await p.waitForTimeout(80)
  const metrics=await p.evaluate(()=>{
   const overflow=document.documentElement.scrollWidth-window.innerWidth
   const brokenImgs=[...document.images].filter(i=>!i.complete||i.naturalWidth===0).map(i=>i.src)
   return {overflow,brokenImgs}
  })
  assert(metrics.overflow<=1,`Horizontal overflow on ${route} at ${w}x${h}: ${metrics.overflow}`)
  assert.equal(metrics.brokenImgs.length,0,`Broken images on ${route}: ${metrics.brokenImgs}`)
 }
 await p.setViewportSize({width:1920,height:1080})
}

const run=Date.now()
try{
 // 1. Public pages & interactive controls
 const publicRoutes=['/','/how-it-works','/for-factories','/for-buyers','/for-suppliers','/pricing','/faq','/security','/about','/contact','/privacy','/terms','/404','/denied','/error','/maintenance']
 for(const route of publicRoutes){
  await p.goto(route)
  await p.locator('h1').first().waitFor()
  await p.locator('.skeleton').first().waitFor({state:'detached'}).catch(()=>{})
  await checkLayout(route)
 }
 // Unknown route fallback
 await p.goto('/nonexistent-qa-route-'+run)
 await p.getByRole('heading',{name:'Page not found'}).waitFor()

 // Landing page Rescue Ladder tabs + FAQ + screenshot
 await p.goto('/')
 await p.screenshot({path:`${shotDir}/public-home.png`,fullPage:false})
 await p.getByRole('button',{name:/Local dealers/}).click()
 await p.getByText(/verified dealers within the authorized radius/).waitFor()
 await p.getByRole('button',{name:/Peer factories/}).click()
 await p.getByText(/surplus stock and agreed loans/).waitFor()
 await p.locator('details summary').first().click()
 // Verify Rescue Ladder hero preview is present on landing page
 await p.getByRole('region',{name:/Illustrative Rescue Ladder sourcing workflow preview/}).waitFor()
 // Mobile menu toggle
 await p.setViewportSize({width:390,height:844})
 await p.getByRole('button',{name:'Navigation'}).click()
 await p.locator('header nav.open').waitFor()
 await p.screenshot({path:`${shotDir}/mobile-home.png`,fullPage:false})
 await p.setViewportSize({width:1920,height:1080})

 // Contact form validation & submission
 await p.goto('/contact')
 await p.getByRole('button',{name:'Send enquiry'}).click()
 await p.getByRole('alert').waitFor()
 await p.locator('#f-name').fill('QA Contact')
 await p.locator('#f-business').fill('QA Plant')
 await p.locator('#f-email').fill(`qa-contact-${run}@example.com`)
 await p.locator('#f-phone').fill('9876543210')
 await p.locator('#f-category').selectOption('Support')
 await p.locator('#f-message').fill('Autonomous QA verification enquiry.')
 await p.locator('[name=consent]').check()
 await p.getByRole('button',{name:'Send enquiry'}).click()
 await p.getByText(/Enquiry received/).waitFor()

 // 2. Guest protection & auth pages
 await p.goto('/app/factory/overview')
 await p.waitForURL('**/login')
 await p.screenshot({path:`${shotDir}/auth-login.png`})

 // Register validation: short password, mismatched password, valid registration, duplicate 409
 const qaEmail=`qa-auth-${run}@example.com`
 const pwd='qa-isolated-password-123'
 await p.goto('/register')
 await p.locator('#f-name').fill('QA Auth')
 await p.locator('#f-email').fill(qaEmail)
 await p.locator('#f-phone').fill('9998887776')
 await p.locator('#f-password').fill('short')
 await p.locator('#f-confirm').fill('short')
 await p.locator('#f-business').fill('QA Auth Plant '+run)
 await p.locator('#f-country').fill('IN')
 await p.locator('#f-city').fill('Pune')
 await p.locator('[name=consent]').check()
 await p.getByRole('button',{name:'Create account'}).click()
 await p.getByText('Enter matching passwords of at least 12 characters').waitFor()

 await p.locator('#f-password').fill(pwd)
 await p.locator('#f-confirm').fill(pwd+'x')
 await p.getByRole('button',{name:'Create account'}).click()
 await p.getByText('Enter matching passwords of at least 12 characters').waitFor()

 await p.locator('#f-confirm').fill(pwd)
 await p.getByRole('button',{name:'Create account'}).click()
 await p.getByText(/Account created/).first().waitFor()

 // Duplicate registration -> 409
 allowExpected4xx=true
 await p.goto('/register')
 await p.locator('#f-name').fill('QA Auth')
 await p.locator('#f-email').fill(qaEmail)
 await p.locator('#f-phone').fill('9998887776')
 await p.locator('#f-password').fill(pwd)
 await p.locator('#f-confirm').fill(pwd)
 await p.locator('#f-business').fill('QA Auth Plant '+run)
 await p.locator('#f-country').fill('IN')
 await p.locator('#f-city').fill('Pune')
 await p.locator('[name=consent]').check()
 await p.getByRole('button',{name:'Create account'}).click()
 await p.getByText(/Account unavailable/).waitFor()

 // Login: invalid credentials -> 401, valid -> /app/onboarding, reload persists
 await p.goto('/login')
 await p.locator('#f-email').fill(qaEmail)
 await p.locator('#f-password').fill('wrong-password')
 await p.getByRole('button',{name:'Sign in',exact:true}).click()
 await p.getByText(/Invalid credentials/).waitFor()
 allowExpected4xx=false

 await p.locator('#f-password').fill(pwd)
 await p.getByRole('button',{name:'Sign in',exact:true}).click()
 await p.waitForURL('**/app/onboarding')
 await p.reload()
 await p.waitForURL('**/app/onboarding')

 // Check browser storage hygiene (no secrets, tokens, or business records in localStorage/sessionStorage)
 const storageKeys=await p.evaluate(()=>({local:Object.keys(localStorage),session:Object.keys(sessionStorage)}))
 assert.equal(storageKeys.local.length,0,'localStorage must not persist business records')
 assert.equal(storageKeys.session.length,0,'sessionStorage must be empty')

 // Logout -> /login, /app redirects to /login
 await p.getByTitle('Sign out').click()
 await p.waitForURL('**/login')
 await p.goto('/app/settings')
 await p.waitForURL('**/login')

 // Invalid token handling on /verify and /reset, plus /forgot handling when SMTP disabled in isolated stack
 allowExpected4xx=true
 await p.goto('/verify#999999.invalid')
 await p.getByRole('button',{name:'Verify email'}).click()
 await p.getByText(/Link expired or invalid|Record unavailable/).waitFor()
 await p.goto('/reset#999999.invalid')
 await p.locator('#f-password').fill(pwd)
 await p.locator('#f-confirm').fill(pwd)
 await p.getByRole('button',{name:'Continue'}).click()
 await p.getByText(/Link expired or invalid|Record unavailable/).waitFor()
 await p.goto('/forgot')
 await p.locator('#f-email').fill(qaEmail)
 await p.getByRole('button',{name:'Continue'}).click()
 await p.getByText('Email delivery is not configured').waitFor()
 allowExpected4xx=false

 assert.equal(consoleErrors.length,0,'Console errors: '+JSON.stringify(consoleErrors))
 assert.equal(pageErrors.length,0,'Page errors: '+JSON.stringify(pageErrors))
 assert.equal(serverErrors.length,0,'5xx errors: '+JSON.stringify(serverErrors))
 assert.equal(unexpected4xx.length,0,'Unexpected 4xx: '+JSON.stringify(unexpected4xx))
 console.log('QA Public & Auth audit passed across all 14 public/fallback routes and 6 auth/identity routes')
}finally{
 await browser.close()
}
