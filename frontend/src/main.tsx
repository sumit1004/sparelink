import {createRoot} from 'react-dom/client'
import {QueryClientProvider} from '@tanstack/react-query'
import {createBrowserRouter,RouterProvider,Link,Navigate,useLocation,useNavigate,NavLink,useRouteError} from 'react-router-dom'
import {toast,useSession} from './api/client'
import {useEffect,useState,useRef,lazy,Suspense} from 'react'
import {Bell,Menu,LogOut,ChevronRight,LayoutGrid,Factory,Boxes,Network,Activity,Users,Settings,MessagesSquare,ClipboardList,ShieldCheck,Layers,CheckCircle2} from 'lucide-react'
import {Session,useMe,cache,useData,signedIn,call,Brand,Form,fields,PageState,label,prefix} from './ui'
const Public=lazy(()=>import('./pages/Public'))
const Dashboard=lazy(()=>import('./pages/Workspace').then(m=>({default:m.Dashboard})))
const OnboardingPage=lazy(()=>import('./pages/Workspace').then(m=>({default:m.OnboardingPage})))
const SettingsPage=lazy(()=>import('./pages/Workspace').then(m=>({default:m.SettingsPage})))
const Team=lazy(()=>import('./pages/Workspace').then(m=>({default:m.Team})))
const Notifications=lazy(()=>import('./pages/Workspace').then(m=>({default:m.Notifications})))
const Support=lazy(()=>import('./pages/Workspace').then(m=>({default:m.Support})))
const Messages=lazy(()=>import('./pages/Workspace').then(m=>({default:m.Messages})))
const Assets=lazy(()=>import('./pages/Assets').then(m=>({default:m.Assets})))
const Directory=lazy(()=>import('./pages/Assets').then(m=>({default:m.Directory})))
const Breakdowns=lazy(()=>import('./pages/Sourcing').then(m=>({default:m.Breakdowns})))
const Incident=lazy(()=>import('./pages/Sourcing').then(m=>({default:m.Incident})))
const ReportForm=lazy(()=>import('./pages/Sourcing').then(m=>({default:m.ReportForm})))
const Enquiries=lazy(()=>import('./pages/Sourcing').then(m=>({default:m.Enquiries})))
const Offers=lazy(()=>import('./pages/Sourcing').then(m=>({default:m.Offers})))
const Bookings=lazy(()=>import('./pages/Recovery').then(m=>({default:m.Bookings})))
const Admin=lazy(()=>import('./pages/Admin'))
import './styles.css'
import {sandbox,demoURL} from './demoConfig'
const Demo=lazy(()=>import('./pages/Demo'))
function Root(){
 const path=useLocation().pathname
 if(sandbox)return <Suspense fallback={<div role="status">Preparing demo…</div>}><Demo><App/></Demo></Suspense>
 if(demoURL&&path==='/demo')return <main className="wrap steps"><h1>SpareLink Live Demo</h1><p>Explore a temporary industrial workspace with synthetic records and simulated delivery.</p><a className="btn" href={demoURL}>Explore Live Demo</a></main>
 return <App/>
}

export function home(m:any){
 if(!m)return '/login'
 if(m.user.admin&&!m.workspace)return '/app/admin/overview'
 const b=m.memberships.find((b:any)=>b.id===m.workspace)
 if(!b)return '/app/workspaces'
 if(b.state!=='verified')return '/app/onboarding'
 return '/app/'+(b.kind==='supplier'||b.kind==='dealer'||m.permissions.includes('sell')&&!m.permissions.some((p:string)=>['buy','maintain','review'].includes(p))?'supplier':'factory')+'/overview'
}
function Auth({page}:any){
 const nav=useNavigate(),me=useMe()
 const invite=page==='invite',reg=page==='register',login=page==='login'
 const token=useLocation().hash.slice(1)
 const titles:any={login:'Sign in to SpareLink',register:'Create your workspace',forgot:'Recover access',reset:'Choose a new password',verify:'Verify your email',invite:'Join your team'}
 const [done,set]=useState('')
 const spec=reg?'name email:email phone password:password confirm:password business kind:factory|supplier|dealer|both country city consent:check':login?'email:email password:password remember?:check':page==='forgot'?'email:email purpose:reset|verify':page==='reset'?'password:password confirm:password':invite&&!me?'email:email password:password':''
 const path=reg?'/auth/register':login||invite&&!me?'/auth/login':page==='forgot'?'/auth/recovery':invite?'/invitations/accept':'/auth/redeem/'+page
 const names={name:'Full name',kind:'Business participation',email:'Work email',confirm:'Confirm password',remember:'Remember this device for 21 days',purpose:'Email link type'}
 async function success(r:any){
  if(r.user){
   signedIn(r)
   if(invite&&!me)return
   nav(home(r),{replace:true})
  }else set(r.message)
 }
 return <div className="authShell">
  <aside className="authAside">
   <div>
    <Brand/>
    <h2 style={{marginTop:32}}>Industrial emergency spare-parts orchestration</h2>
    <p>Coordinated breakdown reporting, structured Rescue Ladder sourcing, technical verification, and atomic inventory reservations in one multi-tenant workspace.</p>
    <div className="authAside-list">
     <div className="authAside-item"><Layers size={18}/><span><strong>Ordered Rescue Ladder</strong> · Check internal stores, approved vendors, regional dealers, and authorized peer plants.</span></div>
     <div className="authAside-item"><ShieldCheck size={18}/><span><strong>Organization Isolation</strong> · Strict role permissions across maintenance, procurement, technical reviewers, and suppliers.</span></div>
     <div className="authAside-item"><CheckCircle2 size={18}/><span><strong>Verification Gate</strong> · Businesses complete onboarding verification before participating in live sourcing networks.</span></div>
    </div>
   </div>
   <small style={{color:'#94a3b8'}}>SpareLink Operations Platform · Authenticated Access</small>
  </aside>
  <main className="authMain" id="main-content">
   <div className="authPanel">
    <div style={{marginBottom:20}}><Brand/></div>
    <h1>{titles[page]}</h1>
    {demoURL&&(login||reg)&&<p><a href={demoURL}>Explore Live Demo</a> without registering.</p>}
    {sandbox&&<p>Use only fictional details and @example.com addresses. Open Demo inbox for links.</p>}
    {done?<><p role="status">{done}</p><Link className="btn" to="/login">Sign in →</Link></>:<>
     {reg&&<p>Passwords require at least 12 characters. Select your organization participation role below.</p>}
     {login&&<p>Use your registered work email and password to open your organization workspace.</p>}
     {page==='verify'&&<p>{token?'Click below to confirm your email address.':<>Open the verification link from your email, or <Link to="/forgot">request a new link</Link>.</>}</p>}
     {page==='reset'&&!token&&<p>Open the password reset link from your email, or <Link to="/forgot">request a new link</Link>.</p>}
     <Form key={path} path={path} schema={fields(spec,{},names)} initial={{kind:new URLSearchParams(location.search).get('kind')||'factory',purpose:'reset'}} transform={(b:any)=>['reset','verify','invite'].includes(page)?{...b,token}:b} onDone={success} submit={login||invite&&!me?'Sign in':invite?'Accept invitation':reg?'Create account':page==='verify'?'Verify email':'Continue'}/>
     {invite&&!me&&<details><summary>Register with invitation</summary><Form path="/auth/register" schema={fields('name phone email:email password:password confirm:password consent:check',{},names)} transform={(b:any)=>({...b,invitation:token})} onDone={success} submit="Join team"/></details>}
     <div className="bar">{login?<><Link to="/forgot">Forgot password or verify email</Link><Link to="/register">Register</Link></>:<Link to="/login">Back to sign in</Link>}</div>
     {reg&&<div className="actions" style={{marginTop:12}}><Link to="/privacy">Privacy</Link><Link to="/terms">Terms</Link><Link to="/security">Security</Link></div>}
    </>}
   </div>
  </main>
 </div>
}
const factory='overview breakdowns machines inventory network reservations fulfillment approvals restoration reports'
const supplier='overview requests offers inventory network reservations fulfillment performance'
const admin='overview businesses users categories routing requests reservations jobs support content audit'
const shared='messages notifications team settings support'
const titles:any={overview:'Command center',requests:'Incoming requests',breakdowns:'Breakdowns',network:'Supplier network',approvals:'Technical approvals',routing:'Rescue Ladder',offers:'My offers',audit:'Audit logs'}
const icons:any={overview:LayoutGrid,breakdowns:Activity,inventory:Boxes,network:Network,machines:Factory,team:Users,settings:Settings,messages:MessagesSquare,notifications:Bell}
function Shell(){
 const me=useMe(),nav=useNavigate(),path=useLocation().pathname
 const [open,toggle]=useState(false)
 const live=useRef<EventSource|null>(null)
 const [, ,area,key,id,sub]=path.split('/')
 const portal=['factory','supplier','admin'].includes(area)
 const page=portal?key:area
 const root='/app/'+area
 const b=me.memberships.find((x:any)=>x.id===me.workspace)
 const perms:string[]=me.permissions
 const has=(...p:string[])=>p.some(k=>perms.includes(k))
 const isAdmin=area==='admin'
 const notes=useData('/notifications',!!b)
 const unread=notes.data?.filter((e:any)=>!e.read).length
 const canFactory=b&&['factory','both'].includes(b.kind)
 const canSupplier=has('stock','sell','manage')
 const sections=isAdmin?admin:b?.state==='verified'?(area==='supplier'?supplier:canFactory?factory:supplier):''
 const visible=(n:string)=>!['team','reports','performance','network','approvals','requests','offers'].includes(n)||isAdmin||(
 n==='team'?has('manage'):n==='network'?has('network'):n==='approvals'?has('buy','review'):['requests','offers'].includes(n)?canSupplier:has('report'))
 async function change(id:string){
  try{const m=await call('/businesses/'+id+'/switch',{})
  signedIn(m);nav(home(m))}catch(e:any){toast(e.message)}
 }
 useEffect(()=>{toggle(false);window.scrollTo(0,0)},[path])
 useEffect(()=>{
  if(!open)return
  document.body.style.overflow='hidden'
  const onKey=(e:KeyboardEvent)=>{if(e.key==='Escape')toggle(false)}
  window.addEventListener('keydown',onKey)
  return ()=>{document.body.style.overflow='';window.removeEventListener('keydown',onKey)}
 },[open])
 useEffect(()=>{
  if(!b&&!me.user.admin)return
  const stream=new EventSource(prefix+'/events')
  live.current=stream
  let timer:any
  stream.onmessage=()=>{clearTimeout(timer);timer=setTimeout(()=>cache.invalidateQueries(),280)}
  stream.onerror=()=>{cache.invalidateQueries({queryKey:['/users/me']})}
  return ()=>{stream.close();live.current=null;clearTimeout(timer)}
 },[me.workspace])
 function links(text:string,base:string){
  return text.split(' ').filter(n=>n&&visible(n)).map(n=>{const Icon=icons[n]||ClipboardList
   return <NavLink key={n} to={base+'/'+n}><Icon size={16} strokeWidth={1.75}/>{isAdmin?label(n):titles[n]||label(n)}</NavLink>})
 }
 const title=isAdmin?label(page||'overview'):titles[page]||label(page||'Workspace')
 function body(){
  if(isAdmin&&!me.user.admin)return <Navigate to="/denied" replace/>
  if(isAdmin&&me.user.admin&&admin.split(' ').includes(page))return <Admin section={page}/>
  if(!b||page==='workspaces')return <div className="panel"><h2>Select a workspace</h2><div className="actions">{me.memberships.map((m:any)=><button type="button" key={m.id} onClick={()=>change(m.id)}>{m.name}</button>)}</div>{!me.memberships.length&&<p>No active membership. Use a team invitation or contact your administrator.</p>}</div>
  if(page==='onboarding')return <OnboardingPage/>
  if(page==='settings')return <SettingsPage/>
  if(page==='messages')return <Messages/>
  if(page==='notifications')return <Notifications/>
  if(page==='team'&&visible(page))return <Team/>
  if(page==='support'&&!isAdmin)return <Support/>
  if(b.state!=='verified')return <Navigate replace to="/app/onboarding"/>
  if(!portal||isAdmin||!sections.split(' ').includes(page)||!visible(page)||area==='factory'&&!canFactory||area==='supplier'&&!canSupplier)return <Navigate to="/denied"/>
  switch(page){
   case 'reports':case 'performance':case 'overview': return <Dashboard side={area} reports={page!=='overview'}/>
   case 'machines':case 'inventory':return <Assets type={page} id={id}/>
   case 'network':return <Directory/>
   case 'breakdowns':return !id?<Breakdowns/>:id==='new'?<ReportForm/>:<Incident id={id} sub={sub}/>
   case 'requests':return <Enquiries id={id}/>
   case 'approvals':case 'offers':return <Offers buyer={page==='approvals'}/>
   default:return <Bookings area={area} page={page}/>
  }
 }
 return <div className="workspace">
 <a className="skip-link" href="#main-content">Skip to main workspace</a>
 <div className={open?'drawer-backdrop open':'drawer-backdrop'} onClick={()=>toggle(false)} aria-hidden="true"/>
 <aside className={open?'open':''} aria-label="Workspace navigation"><Brand/>
 {b&&<select aria-label="Workspace" value={me.workspace} onChange={e=>change(e.target.value)}>{me.memberships.map((m:any)=><option key={m.id} value={m.id}>{m.name}</option>)}</select>}
 {b?.state==='verified'&&<div className="switch">{canFactory&&<Link className={area==='factory'?'active':''} to="/app/factory/overview">Factory</Link>}{canSupplier&&<Link className={area==='supplier'?'active':''} to="/app/supplier/overview">Supply</Link>}</div>}
 {me.user.admin&&<Link className={isAdmin?'portal-btn active':'portal-btn'} to="/app/admin/overview">Administration</Link>}
 <nav>{links(sections,portal?root:canFactory?'/app/factory':'/app/supplier')}{b&&<><div className="nav-group">Workspace</div>{links(shared,'/app')}</>}</nav></aside>
 <div className="area"><header className="bar"><button type="button" className="mobile plain" onClick={()=>toggle(!open)} aria-label="Menu" aria-expanded={open}><Menu size={20}/></button><div className="crumb"><Link to={home(me)}>{b?.name||'Platform'}</Link><ChevronRight size={14}/><span>{title}</span></div><div className="actions">{b&&<Link to="/app/notifications" aria-label="Notifications"><Bell size={17}/>{unread?<span className="num">{unread}</span>:''}</Link>}<Link to={b?'/app/settings':'/app/admin/users'}>{me.user.name}</Link><button type="button" className="plain" title="Sign out" aria-label="Sign out" onClick={async()=>{try{live.current?.close();await cache.cancelQueries();await call('/auth/logout',{});signedIn(null);nav('/login')}catch(e:any){toast(e.message);await cache.invalidateQueries()}}}><LogOut size={16}/></button></div></header>
 <main id="main-content" key={path}><div className="page-header"><h1>{title}</h1>{b&&<span className={'badge '+b.state}>{b.state}</span>}</div><Suspense fallback={<div className="skeleton" role="status">Loading…</div>}>{body()}</Suspense></main></div></div>
}
function App(){
 const path=useLocation().pathname
 const [message,set]=useState('')
 const auth=['login','register','forgot','reset','verify','invite'].includes(path.slice(1))
 const privatePage=path==='/app'||path.startsWith('/app/')
 const {q,state}=useSession(privatePage||auth)
 useEffect(()=>{let t:any;function handle(e:any){set(e.detail);clearTimeout(t);t=setTimeout(()=>set(''),4400)}
 window.addEventListener('toast',handle);return ()=>{clearTimeout(t);window.removeEventListener('toast',handle)}},[])
 useEffect(()=>{window.scrollTo(0,0)},[path])
 if((auth||privatePage)&&state==='initializing')return <div className="skeleton" role="status">Checking session…</div>
 if(privatePage&&state==='connection-error')return <PageState q={q}/>
 return <Session.Provider value={q.data}>{message&&<div role="status" className="toast">{message}</div>}
 {auth&&state==='connection-error'&&<PageState q={q}/>}
 {privatePage?(!q.data||path==='/app'?<Navigate to={home(q.data)} replace/>:<Shell key={q.data.user.id+'-'+q.data.workspace}/>):auth?<Auth page={path.slice(1)} key={path}/>:<Suspense fallback={<div className="skeleton" role="status">Loading…</div>}><Public key={path}/></Suspense>}</Session.Provider>
}
function RouteFailure(){
 const error=useRouteError()
 useEffect(()=>{if(import.meta.env.DEV)console.error('Route rendering failed',error)},[error])
 return <main role="alert" className="wrap steps"><h1>Unable to display this page</h1><button type="button" onClick={()=>location.reload()}>Retry</button> <a href="/">Return home</a></main>
}
const router=createBrowserRouter([{path:'*',element:<Root/>,errorElement:<RouteFailure/>}])
createRoot(document.getElementById('root')!).render(<QueryClientProvider client={cache}><RouterProvider router={router}/></QueryClientProvider>)
