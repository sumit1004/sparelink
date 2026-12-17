import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'

const base=process.argv.includes('--native')?'http://localhost:5173':'http://127.0.0.1:15173'
const roles=JSON.parse(readFileSync('../backend/.audit-routes','utf8'))
const browser=await chromium.launch({channel:'chrome',headless:true})
const issues=[]

async function inspectChartsAndUsability(p,route,width,height){
 await p.setViewportSize({width,height})
 await p.goto(route,{waitUntil:'networkidle'})
 await p.locator('h1').first().waitFor()
 await p.waitForTimeout(200)
 const metrics=await p.evaluate(()=>{
  const overflow=document.documentElement.scrollWidth-window.innerWidth
  const svgs=[...document.querySelectorAll('svg.recharts-surface')].map(el=>{
   const pr=el.closest('.panel')?.getBoundingClientRect()
   const r=el.getBoundingClientRect()
   const ticks=[...el.querySelectorAll('.recharts-cartesian-axis-tick-value')].map(t=>t.getBoundingClientRect())
   const hiddenTicks=ticks.filter(t=>t.width===0||t.height===0||t.right>window.innerWidth+1||t.left<-1)
   return {w:Math.round(r.width),h:Math.round(r.height),pw:Math.round(pr?.width||0),ticks:ticks.length,hiddenTicks:hiddenTicks.length}
  })
  const btns=[...document.querySelectorAll('table button, table a')].slice(0,5).map(el=>{
   const r=el.getBoundingClientRect()
   return {text:el.textContent?.trim(),vis:r.width>0&&r.height>0}
  })
  return {overflow,svgs,btns}
 })
 if(metrics.overflow>1)issues.push(`${route}@${width}: overflow=${metrics.overflow}`)
 for(const s of metrics.svgs){
  if(s.w<=0||s.h<=0)issues.push(`${route}@${width}: invisible chart SVG`)
  if(s.hiddenTicks>0)issues.push(`${route}@${width}: clipped axis ticks=${s.hiddenTicks}/${s.ticks}`)
 }
 for(const b of metrics.btns)if(!b.vis)issues.push(`${route}@${width}: hidden table action ${b.text}`)
 // Test desktop -> mobile resize live
 if(width>=1366){
  await p.setViewportSize({width:360,height:800})
  await p.waitForTimeout(300)
  const mobOv=await p.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth)
  if(mobOv>1)issues.push(`${route} resize->360: overflow=${mobOv}`)
 }
}

try{
 const ctx=await browser.newContext({baseURL:base,viewport:{width:390,height:844}})
 const fac=await ctx.newPage()
 await fac.goto('/login')
 await fac.locator('#f-email').fill(roles.factory.email)
 await fac.locator('#f-password').fill('isolated-fixture-only')
 await fac.getByRole('button',{name:'Sign in',exact:true}).click()
 await fac.waitForURL('**/app/**')

 // Initial mobile load on chart & interactive pages
 await inspectChartsAndUsability(fac,'/app/factory/overview',360,800)
 await inspectChartsAndUsability(fac,'/app/factory/reports',390,844)
 // Hover over Recharts bar on mobile to verify Tooltip is visible and not clipped off-screen
 await fac.goto('/app/factory/overview',{waitUntil:'networkidle'})
 const bar=fac.locator('path.recharts-rectangle').first()
 if(await bar.count()){
  await bar.hover()
  await fac.waitForTimeout(150)
  const tipBox=await fac.locator('.recharts-tooltip-wrapper').first().boundingBox()
  if(tipBox){
   assert(tipBox.width>10&&tipBox.height>10,'Tooltip rendered with zero size')
   assert(tipBox.x>=0&&tipBox.x+tipBox.width<=391,'Tooltip clipped outside 390px viewport: '+JSON.stringify(tipBox))
  }
 }
 await fac.screenshot({path:'../docs/qa/screenshots/mobile-factory-overview.png',fullPage:true})

 // Desktop -> Mobile live resize + focus indicator check + modal open on mobile
 await inspectChartsAndUsability(fac,'/app/factory/overview',1440,900)
 await inspectChartsAndUsability(fac,'/app/factory/reports',1440,900)
 await inspectChartsAndUsability(fac,'/app/factory/breakdowns',390,844)
 // Verify focus-visible outline renders cleanly & table actions work inside .scroll
 await fac.setViewportSize({width:390,height:844})
 await fac.goto('/app/factory/machines',{waitUntil:'networkidle'})
 await fac.getByRole('button',{name:'Register machine',exact:true}).focus()
 const outline=await fac.evaluate(()=>getComputedStyle(document.activeElement).outlineStyle)
 assert.notEqual(outline,'none','Focus outline missing on focused button')
 await fac.getByRole('button',{name:'Register machine',exact:true}).click()
 const dlgBox=await fac.locator('dialog[open]').last().boundingBox()
 assert(dlgBox&&dlgBox.width<=390,'Modal overflows 390px mobile viewport: '+JSON.stringify(dlgBox))
 await fac.locator('dialog[open] button[aria-label=Close]').first().click()

 const sctx=await browser.newContext({baseURL:base,viewport:{width:360,height:800}})
 const sup=await sctx.newPage()
 await sup.goto('/login')
 await sup.locator('#f-email').fill(roles.supplier.email)
 await sup.locator('#f-password').fill('isolated-fixture-only')
 await sup.getByRole('button',{name:'Sign in',exact:true}).click()
 await sup.waitForURL('**/app/**')
 await inspectChartsAndUsability(sup,'/app/supplier/overview',360,800)
 await inspectChartsAndUsability(sup,'/app/supplier/performance',1440,900)
 await sctx.close()
 await ctx.close()
 assert.deepEqual(issues,[],'Responsive visual clipping issues: '+JSON.stringify(issues))
 console.log('Responsive visual & clipping usability audit passed (360/390/1440 initial + resize, chart ticks, tooltip bounds, modal fit, focus visibility, table actions)')
}finally{
 await browser.close()
}
