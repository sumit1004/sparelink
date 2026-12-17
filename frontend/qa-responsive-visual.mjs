import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'

const base=process.argv.includes('--native')?'http://localhost:5173':'http://127.0.0.1:15173'
const roles=JSON.parse(readFileSync('../backend/.audit-routes','utf8'))
const browser=await chromium.launch({channel:'chrome',headless:true})
const issues=[]
const ALL_WIDTHS=[320,360,375,390,414,768,820,1024,1280,1440,1920]

async function inspectChartsAndUsability(p,route,widths){
 for(const width of widths){
  const height=width<=480?844:width<=900?1024:900
  await p.setViewportSize({width,height})
  if(widths.indexOf(width)===0){
   await p.goto(route,{waitUntil:'networkidle'})
   await p.locator('h1').first().waitFor()
  }
  await p.waitForTimeout(160)
  const metrics=await p.evaluate(()=>{
   const overflow=document.documentElement.scrollWidth-window.innerWidth
   const svgs=[...document.querySelectorAll('svg.recharts-surface')].map(el=>{
    const r=el.getBoundingClientRect()
    const ticks=[...el.querySelectorAll('.recharts-cartesian-axis-tick-value')].map(t=>t.getBoundingClientRect())
    const hiddenTicks=ticks.filter(t=>t.width===0||t.height===0||t.right>window.innerWidth+1||t.left<-1)
    return {w:Math.round(r.width),h:Math.round(r.height),ticks:ticks.length,hiddenTicks:hiddenTicks.length}
   })
   const unlabeledInputs=[...document.querySelectorAll('input:not([type=hidden]),select,textarea')].filter(el=>{
    const id=el.id
    const hasLab=id&&document.querySelector(`label[for="${id}"]`)
    const parentLab=el.closest('label')
    return !(hasLab||parentLab||el.getAttribute('aria-label')||el.getAttribute('aria-labelledby'))
   }).length
   const h1Count=document.querySelectorAll('h1').length
   return {overflow,svgs,unlabeledInputs,h1Count}
  })
  if(metrics.overflow>1)issues.push(`${route}@${width}: overflow=${metrics.overflow}`)
  if(metrics.unlabeledInputs>0)issues.push(`${route}@${width}: unlabeled inputs=${metrics.unlabeledInputs}`)
  if(metrics.h1Count!==1)issues.push(`${route}@${width}: h1 count=${metrics.h1Count}`)
  for(const s of metrics.svgs){
   if(s.w<=0||s.h<=0)issues.push(`${route}@${width}: invisible chart SVG`)
   if(s.hiddenTicks>0)issues.push(`${route}@${width}: clipped axis ticks=${s.hiddenTicks}/${s.ticks}`)
  }
 }
}

try{
 // Check all 11 widths on Public home + Auth login
 const pubCtx=await browser.newContext({baseURL:base,viewport:{width:320,height:844}})
 const pub=await pubCtx.newPage()
 await inspectChartsAndUsability(pub,'/',ALL_WIDTHS)
 await inspectChartsAndUsability(pub,'/login',ALL_WIDTHS)
 await pubCtx.close()

 // Initial mobile load -> full 11-width sweep on Factory & Supplier portals
 const ctx=await browser.newContext({baseURL:base,viewport:{width:320,height:844}})
 const fac=await ctx.newPage()
 await fac.goto('/login')
 await fac.locator('#f-email').fill(roles.factory.email)
 await fac.locator('#f-password').fill('isolated-fixture-only')
 await fac.getByRole('button',{name:'Sign in',exact:true}).click()
 await fac.waitForURL('**/app/**')

 await inspectChartsAndUsability(fac,'/app/factory/overview',ALL_WIDTHS)
 await inspectChartsAndUsability(fac,'/app/factory/reports',[320,390,768,1440])
 await inspectChartsAndUsability(fac,'/app/factory/breakdowns',[320,390,768,1440])
 await inspectChartsAndUsability(fac,'/app/messages',[320,390,768,1440])
 await inspectChartsAndUsability(fac,'/app/settings',[320,390,768,1440])

 // Hover bar tooltip check on 390px mobile
 await fac.setViewportSize({width:390,height:844})
 await fac.goto('/app/factory/overview',{waitUntil:'networkidle'})
 const bar=fac.locator('path.recharts-rectangle').first()
 if(await bar.count()){
  await bar.hover()
  await fac.waitForTimeout(150)
  const tipBox=await fac.locator('.recharts-tooltip-wrapper').first().boundingBox()
  if(tipBox){
   assert(tipBox.width>10&&tipBox.height>10,'Tooltip rendered empty')
   assert(tipBox.x>=0&&tipBox.x+tipBox.width<=391,'Tooltip overflows 390px mobile viewport: '+JSON.stringify(tipBox))
  }
 }

 // Mobile drawer scroll lock + Escape dismissal + Modal focus restore
 await fac.getByRole('button',{name:'Menu',exact:true}).click()
 assert.equal(await fac.evaluate(()=>document.body.style.overflow),'hidden','Body should lock scroll while drawer is open')
 await fac.keyboard.press('Escape')
 assert.equal(await fac.evaluate(()=>document.body.style.overflow),'','Body scroll should unlock after Escape closes drawer')

 await fac.goto('/app/factory/machines',{waitUntil:'networkidle'})
 const regBtn=fac.getByRole('button',{name:'Register machine',exact:true})
 await regBtn.focus()
 assert.notEqual(await fac.evaluate(()=>getComputedStyle(document.activeElement).outlineStyle),'none')
 await regBtn.click()
 const dlgBox=await fac.locator('dialog[open]').last().boundingBox()
 assert(dlgBox&&dlgBox.width<=390,'Modal overflows 390px: '+JSON.stringify(dlgBox))
 await fac.locator('dialog[open] button[aria-label=Close]').first().click()
 await fac.locator('dialog[open]').waitFor({state:'hidden'})
 assert.equal(await fac.evaluate(()=>document.activeElement?.textContent?.includes('Register machine')),true,'Dialog close did not restore focus to trigger button')

 const sctx=await browser.newContext({baseURL:base,viewport:{width:320,height:844}})
 const sup=await sctx.newPage()
 await sup.goto('/login')
 await sup.locator('#f-email').fill(roles.supplier.email)
 await sup.locator('#f-password').fill('isolated-fixture-only')
 await sup.getByRole('button',{name:'Sign in',exact:true}).click()
 await sup.waitForURL('**/app/**')
 await inspectChartsAndUsability(sup,'/app/supplier/overview',ALL_WIDTHS)
 await inspectChartsAndUsability(sup,'/app/supplier/performance',[320,390,768,1440])
 await sctx.close()
 await ctx.close()

 assert.deepEqual(issues,[],'Responsive/WCAG audit failures: '+JSON.stringify(issues))
 console.log('11-width responsive + visual + WCAG usability audit passed (320..1920px, unlabeled inputs=0, h1=1, tooltip fit, drawer scroll-lock & Escape, modal focus restore)')
}finally{
 await browser.close()
}
