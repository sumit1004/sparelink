import { chromium } from 'playwright-core'
import { readFileSync } from 'node:fs'
import { strict as assert } from 'node:assert'
const roles=JSON.parse(readFileSync('../backend/.audit-routes','utf8'))
const browser=await chromium.launch({channel:'chrome',headless:true})
const baseURL='http://127.0.0.1:15173', password='isolated-fixture-only'
async function session(email){
 const p=await browser.newPage({baseURL})
 p.setDefaultTimeout(18000)
 await p.goto('/login')
 await p.locator('#f-email').fill(email)
 await p.locator('#f-password').fill(password)
 await p.getByRole('button',{name:'Sign in',exact:true}).click()
 await p.waitForURL('**/app/**')
 const cookie=(await p.context().cookies()).find(c=>c.name==='session')
 assert(cookie&&cookie.httpOnly&&cookie.path==='/'&&cookie.sameSite==='Lax'&&!cookie.secure)
 await p.reload()
 await p.locator('.workspace').waitFor()
 return p
}
try{
 const a=await session(roles.factory.email),b=await session(roles.supplier.email)
 const target=roles.supplier.paths.find(x=>x.includes('/requests/')).split('/').at(-1)
 const url='/app/messages?target='+target
 for(const p of [a,b]){
  await p.goto(url)
  await p.locator('#f-body').waitFor()
 }
 async function send(p,recipient,msg){
  const value=msg+Date.now()
  await p.locator('#f-body').fill(value)
  await p.getByRole('button',{name:'Send message'}).click()
  await recipient.getByText(value,{exact:true}).waitFor()
 }
 await send(a,b,'audit buyer ')
 await send(b,a,'audit supplier ')
 console.log('Both browser sessions saw messages without reload')
 await a.context().setOffline(true)
 await a.waitForTimeout(1400)
 await b.locator('#f-body').fill('offline audit '+target)
 await b.getByRole('button',{name:'Send message'}).click()
 await b.getByText('offline audit '+target,{exact:true}).first().waitFor()
 await a.context().setOffline(false)
 await a.getByText('offline audit '+target,{exact:true}).first().waitFor()
 console.log('Reconnect retrieved persisted message')
 await a.getByTitle('Sign out').click()
 await a.waitForURL('**/login')
 await a.goto('/app')
 await a.waitForURL('**/login')
 const email='audit-ui-'+Date.now()+'@example.com'
 await a.goto('/register')
 for(const [k,v] of Object.entries({name:'Browser Audit',email,phone:'0000000000',password,confirm:password,business:'Isolated UI audit',country:'IN',city:'Audit'}))await a.locator('#f-'+k).fill(v)
 await a.locator('[name=consent]').check()
 await a.getByRole('button',{name:'Create account'}).click()
 await a.getByText(/Account created/).first().waitFor()
 await a.waitForTimeout(800)
 const c=await session(email)
 await c.waitForURL('**/app/onboarding')
 console.log('Logout, registration, first sign in and onboarding passed')
}finally{await browser.close()}
