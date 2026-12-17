import {useEffect,useRef,useState,ReactNode} from 'react'
import {Link,useLocation,useNavigate} from 'react-router-dom'
import {ArrowRight,Factory,Layers,PlayCircle,Compass,ShieldCheck,RotateCcw,Mail,ArrowUpRight} from 'lucide-react'
import {cache,call,signedIn} from '../api/client'
import {Brand} from '../ui'
import {guide,roles,scenarios,tour} from './scenarios'
import './demo.css'

async function request(path:string,csrf=''){
 const r=await fetch('/sandbox/'+path,{method:path==='status'?'GET':'POST',headers:{'X-Demo-Start':'1','X-Demo-CSRF':csrf}})
 const data=await r.json()
 if(!r.ok)throw Error(data.detail||'Sandbox unavailable. Try again.')
 return data
}
export default function Demo({children}:{children:ReactNode}){
 const nav=useNavigate(),path=useLocation().pathname
 const [d,set]=useState<any>(),[busy,working]=useState(''),[error,warn]=useState('')
 const [changing,switching]=useState(false)
 const [destination,target]=useState('')
 const channel=useRef<BroadcastChannel|null>(null)
 useEffect(()=>{
  if(!('BroadcastChannel' in window))return
  const bc=new BroadcastChannel('sparelink-demo-session')
  channel.current=bc
  bc.onmessage=()=>location.replace('/demo')
  return ()=>bc.close()
 },[])
 useEffect(()=>{
  if(destination&&path===destination){target('');switching(false)}
 },[destination,path])
 const [key,choose]=useState(''),[index,touring]=useState(-1),[collapsed,fold]=useState(false)
 const toolbar=useRef<HTMLDivElement>(null), heading=useRef<HTMLHeadingElement>(null)
 const sequence=useRef(0)
 async function refresh(){
  const n=++sequence.current
  const v=await request('status')
  if(n===sequence.current)set(v)
  return v
 }
 useEffect(()=>{
  if(busy)return
  const update=()=>refresh().catch(e=>warn(e.message))
  update()
  const id=setInterval(update,path==='/demo/inbox'||key?2500:12000)
  return ()=>clearInterval(id)
 },[key,path,busy])
 useEffect(()=>{
  const el=toolbar.current
  if(!el)return
  const observer=new ResizeObserver(()=>document.documentElement.style.setProperty('--demo-height',el.offsetHeight+'px'))
  observer.observe(el)
  return ()=>observer.disconnect()
 },[d?.active])
 useEffect(()=>{if(index>=0)heading.current?.focus()},[index])
 async function run(label:string,fn:()=>Promise<any>){
  if(busy)return
  working(label);warn('')
  try{await fn()}catch(e:any){switching(false);warn(e.message);await refresh().catch(()=>{})}
  finally{working('')}
 }
 function stop(){choose('');touring(-1);fold(false)}
 async function identity(role:string,url:string){
  if(d.role!==role){
   switching(true)
   await cache.cancelQueries()
   await request('switch?role='+encodeURIComponent(role),d.csrf)
   cache.clear()
   signedIn(await call('/auth/session'))
   channel.current?.postMessage('changed')
   await refresh()
   target(url)
  }
  await nav(url,{flushSync:true});fold(false)
 }
 function move(role:string,url='/app'){
  return run('Opening workspace',()=>identity(role,url))
 }
 function lifecycle(action:string,repeat=false){
  if(action==='reset'&&!confirm('Reset this entire sandbox? All your demo changes and uploads will be lost.'))return
  run(action==='exit'?'Closing workspace':'Preparing machines, inventory and sourcing records',async()=>{
   switching(true)
   await cache.cancelQueries()
   await request(action,d.csrf)
   await cache.cancelQueries();cache.clear()
   channel.current?.postMessage('changed')
   if(action==='exit'){location.replace(d.public+'/login');return}
   stop();await refresh()
   if(repeat)choose(key)
   target(repeat?'/app':'/demo')
   await nav(repeat?'/app':'/demo',{replace:true,flushSync:true})
  })
 }
 const notice=<>{busy&&<div role="status" className="demoNotice">{busy}…</div>}{error&&<div className="demoNotice" role="alert">{error} <button onClick={()=>{warn('');refresh().catch(e=>warn(e.message))}}>Retry</button></div>}</>
 if(!d?.active)return <main className="demoPage demoWelcome"><Brand/>{notice}
  {d?<div className="demoIntro"><div><span className="kicker">Interactive sandbox · Synthetic data</span>
  <h1>Can you restart the conveyor?</h1>
  <p>A bearing has failed at Northstar Forging. Check internal stock, source a replacement and decide whether the line can restart.</p>
  <div className="actions"><button className="btn" disabled={!!busy} onClick={()=>lifecycle('start')}>Start sandbox <ArrowRight size={17}/></button><a href={d.public}>Back to SpareLink</a></div>
  <p><small>Temporary private workspace. No signup. Use fictional data only. Email, push and geocoding are simulated. No real organizations are contacted.</small></p></div>
  <section className="panel"><Factory size={30}/><h2>Line 4 · Transfer conveyor</h2><p>Critical stop · Two 40 mm bearings needed</p>
  {['Check plant stores','Compare supplier evidence','Lock available stock','Inspect and restore'].map((x,i)=><div className="demoStep" key={x}><b>0{i+1}</b>{x}</div>)}</section></div>:!error&&<p role="status">Checking demo availability…</p>}</main>
 const role=d.role, label=roles[role], scenario=key&&guide(key,d), steps=tour(d), t=steps[index]
 function visit(i:number){
  if(i<0||i>=steps.length){stop();return}
  run('Opening tour step',async()=>{await identity(steps[i][2],'/app/'+steps[i][3]);choose('');touring(i)})
 }
 function begin(k:string){stop();choose(k);const g=guide(k,d);move(g.role,g.path)}
 function hub(){stop();nav('/demo')}
 const free=()=>document.getElementById('demoRoles')?.focus()
 const go=()=>scenario&&move(scenario.role,scenario.path)
 const page=path==='/demo'||path==='/'
 return <div className="demoRoot">
 <div ref={toolbar} className="demoTop">
 <div className="demoTools">
 <button className="demoBadge" onClick={hub}><Layers size={16}/>Demo Mode<span className="demoSynthetic">Synthetic</span></button>
 <select aria-label="Acting identity" value={role||''} disabled={!!busy} onChange={e=>move(e.target.value)}>
 <option value="" disabled>Custom account or guest</option>
 {Object.entries(roles).map(([k,[name,org]])=><option key={k} value={k}>{name} · {org}</option>)}</select>
 <button onClick={hub}>Demo hub</button><button onClick={()=>visit(0)}>Tour</button>
 <Link to="/demo/inbox"><Mail size={15}/> Demo inbox</Link>
 <button onClick={()=>lifecycle('reset')} disabled={!!busy}>Reset</button>
 <button onClick={()=>lifecycle('exit')} disabled={!!busy}>Exit demo</button>
 <span className="demoTime">Synthetic · {Math.ceil(d.seconds/60)}m</span>
 </div>
 {d.seconds<=120&&<div role="status" className="demoNotice">Session ending in {d.seconds} seconds. Finish reviewing your results.</div>}
 {notice}
 {(scenario||t)&&<section className="demoCoach" aria-label="Workflow guide">
 <div className="demoCoachTitle"><b>{t?'Guided tour · '+(index+1)+'/10':scenarios[key][0]+' · '+scenario.n+'/15'}</b>
 <span>{t?t[0]:d.cases[key]?.state||scenarios[key][1]}</span>
 <button onClick={()=>fold(!collapsed)} aria-expanded={!collapsed}>{collapsed?'Show guidance':'Minimize'}</button></div>
 {!collapsed&&(t?<><h2 tabIndex={-1} ref={heading}>{t[0]}</h2><p>{t[1]}</p><div className="actions">
 <button disabled={!index} onClick={()=>visit(index-1)}>Previous</button>
 <button className="btn" onClick={()=>visit(index+1)}>{index===9?'Finish':'Next'}</button>
 <button onClick={hub}>Skip</button><button onClick={()=>visit(0)}>Restart</button><button onClick={stop}>Exit tour</button></div></>:
 <><p><strong>{roles[scenario.role][0]} · {scenario.label}</strong> — {scenario.why}</p>
 <div className="actions">
 {role!==scenario.role?<button data-next className="btn" onClick={go}>Switch to {roles[scenario.role][0]}</button>:
 scenario.run&&<button data-next className="btn" disabled={!!busy} onClick={()=>run('Saving',async()=>{
  await scenario.run!()
  await cache.invalidateQueries()
  const v=await refresh(),next=guide(key,v)
  if(next.role===role)nav(next.path)
  else if(v.cases[key]&&!d.cases[key])nav('/app/factory/breakdowns/'+v.cases[key].id)
  window.scrollTo(0,0)
 })}>Assisted · {scenario.label}</button>}
 {role===scenario.role&&<button onClick={go}>Open step <ArrowUpRight size={14}/></button>}
 {key==='conflict'&&d.conflict[0]==='accepted'&&role==='staff'&&<button onClick={()=>run('Releasing',async()=>{await call('/reservations/'+d.ids.conflict[0]+'/cancel',{reason:'Release for second order'});await refresh();await cache.invalidateQueries()})}>Release first hold</button>}
 {scenario.n===15&&<button onClick={hub}>Finish exercise</button>}
 <button onClick={()=>lifecycle('reset',true)} title="Reset the entire sandbox"><RotateCcw size={14}/> Restart scenario</button>
 <button onClick={stop}>End guide</button></div></>)}
 </section>}
 </div>
 {page?<main className="demoPage">
 <div className="demoHeading"><div><span className="kicker">SpareLink · Judge workspace</span><h1>From breakdown to restart</h1>
 <p>Explore a fictional plant. Every role shares this private exercise. Changes disappear when you exit.</p></div>
 <button className="btn" onClick={()=>move('factory','/app/factory/overview')}>Factory dashboard <ArrowRight size={16}/></button></div>
 <div className="demoGrid">
 <button onClick={()=>visit(0)}><PlayCircle/>Quick guided demo<small>10 stops · About 2–3 minutes</small></button>
 <button onClick={()=>begin('alternative')}><Layers/>Complete workflow simulation<small>Run a bearing replacement across five roles.</small></button>
 <button onClick={free}><Compass/>Free exploration<small>Choose a role and try the real forms.</small></button></div>
 <h2>Choose a scenario</h2><p>Use the original forms or select each assisted action to submit prepared data. Restart resets the whole sandbox.</p>
 <div className="demoGrid demoList">{Object.entries(scenarios).map(([k,[name,desc]],i)=><button key={k} onClick={()=>begin(k)}><b>0{i+1}</b>{name}<small>{desc}</small></button>)}</div>
 <h2 id="demoRoles" tabIndex={-1}>Explore by role</h2>
 <div className="demoGrid demoList">{Object.entries(roles).map(([k,[name,org,desc]])=><button key={k} onClick={()=>move(k)}>{name}<small>{org} · {desc}</small></button>)}</div>
 <div className="panel"><h2><ShieldCheck size={20}/> Try the identity lifecycle</h2><p>Use fictional @example.com addresses and disposable passwords. Verification, invitation and reset messages appear in your private inbox. Location suggestions are simulated.</p>
 <div className="actions"><Link to="/register">Register</Link><Link to="/login">Sign in</Link><Link to="/forgot">Forgot password</Link><Link to="/demo/inbox">Demo inbox</Link></div></div>
 </main>:path==='/demo/inbox'?<main className="demoPage"><h1>Demo inbox</h1><p>Captured email and push previews for this sandbox only. Delivery runs every few seconds. No external messages are sent.</p>
 {d.inbox.length===0&&<p role="status">Waiting for the first message…</p>}
 {d.inbox.map((m:any,i:number)=>{
 const link=m.body.match(/\/(invite|reset|verify)#[a-zA-Z0-9.]+/)?.[0]
 return <article className="panel" key={i}><small>{m.to} · {m.at.slice(0,19)} UTC</small><h2>{m.subject}</h2>
 {link?<Link to={link}>Open {m.subject.toLowerCase()} link</Link>:<p>{m.body}</p>}</article>})}
 <div className="actions"><Link to="/login">Sign in</Link><Link to="/register">Register</Link><Link to="/forgot">Recover access</Link></div></main>:changing?<div className="skeleton" role="status">Updating demo session…</div>:children}
 </div>
}
