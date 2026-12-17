import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
const native=process.argv.includes('--native')
const base=native?'http://localhost:5173':'http://127.0.0.1:15173'
const browser=await chromium.launch({channel:'chrome',headless:true})
const failures=[],widths=[360,768,1024,1440,1920]
let views=0,checks=0
const log=(...args)=>console.log(...args)
async function page(){
 const p=await browser.newPage({baseURL:base,viewport:{width:1440,height:960}})
 p.setDefaultTimeout(25000)
 p.on('pageerror',e=>failures.push([p.url().split('#')[0],e.name]))
 p.on('console',m=>{if(m.type()==='error'&&!m.text().includes('Failed to load resource'))failures.push([new URL(p.url()).pathname,m.text().slice(0,90)])})
 p.on('response',r=>{if(r.status()>=400&&r.url().includes('/api/')&&!(r.status()===401&&r.url().endsWith('/users/me')))failures.push([new URL(r.url()).pathname,r.status()])})
 return p
}
async function check(p,path,reload=false){
 if(reload)await p.reload()
 else await p.goto(path)
 await p.locator('h1').first().waitFor().catch(e=>{log('failed path',path);throw e})
 await p.locator('.skeleton').first().waitFor({state:'detached'})
 await p.waitForTimeout(120)
 const title=await p.locator('h1').first().innerText()
 const alerts=await p.locator('[role=alert]').count()
 if(title.includes('Unable to display')||alerts||new URL(p.url()).pathname!==path)failures.push([path,title,alerts,new URL(p.url()).pathname])
 views++
 for(const width of widths){
  await p.setViewportSize({width,height:840})
  const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth)
  if(overflow>1)failures.push([path,width,overflow])
  checks++
 }
}
async function login(p,email){
 await p.goto('/login')
 await p.locator('#f-email').fill(email)
 await p.locator('#f-password').fill('isolated-fixture-only')
 await p.getByRole('button',{name:'Sign in',exact:true}).click()
 await p.waitForURL('**/app/**')
 await p.locator('h1').waitFor()
}
try{
 if(native){
 const p=await page()
 await p.goto('/')
 await p.getByText('Sign in',{exact:true}).first().click()
 await p.getByText('Sign in to SpareLink').waitFor()
 await p.getByText('Register',{exact:true}).click()
 await p.getByText('Create your workspace').waitFor()
 await p.goBack()
 await p.getByText('Sign in to SpareLink').waitFor()
 await p.goForward()
 await p.getByText('Create your workspace').waitFor()
 await p.goto('/app/factory/overview')
 await p.waitForURL('**/login')
 log('First navigation, back, forward and guest redirect completed')
 for(const path of ['','how-it-works','for-factories','for-suppliers','pricing','about','contact','terms','privacy','denied','maintenance','error','404','login','register','forgot','verify','reset','invite']){
 await check(p,'/'+path)
 await check(p,'/'+path,true)
 }
 }else{
 const args=JSON.parse((await import('node:fs')).readFileSync('../backend/.audit-routes','utf8'))
 for(const [role,spec] of Object.entries(args)){
 const p=await page()
 await login(p,spec.email)
 for(const path of spec.paths){
 await check(p,path)
 await check(p,path,true)
 }
 log('browser routes',role,spec.paths.length)
 await p.close()
 }
 }
}finally{
 log(JSON.stringify({views,checks,failures:failures.slice(0,24),totalFailures:failures.length}))
 await browser.close()
}
assert.equal(failures.length,0)
