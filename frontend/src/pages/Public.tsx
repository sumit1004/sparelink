import {Link,NavLink,useLocation} from 'react-router-dom'
import {ArrowRight,Boxes,Factory,Store,Warehouse,ChevronDown,Menu,ShieldCheck,Clock3,Network} from 'lucide-react'
import {useState} from 'react'
import {Brand,Form,useData,PageState,fields} from '../ui'
import {Bearing} from '../components/Bearing'
export const pools=['internal','approved','local','peer']
export const ladder=[
 ['Internal stock','Check the factory’s own shelves first. Match the part, check unallocated quantity and ask inventory staff to confirm it.'],
 ['Approved suppliers','Reach suppliers already approved by your procurement team for the relevant category.'],
 ['Local dealers','Expand the search to verified dealers within the authorized radius of your factory.'],
 ['Peer factories','Ask trusted plants about surplus stock and agreed loans, subject to their sharing permissions.']]
const icons=[Warehouse,Boxes,Store,Factory]
const marketing:Record<string,string[][]>={
 'how-it-works':[['From breakdown to restart','Report the machine failure, specify the part and set a deadline. Your Rescue Ladder controls who gets the request and when.'],...ladder,['Assess and compare','Check specifications, review replacement documents and weigh availability evidence alongside cost and readiness.'],['Reserve and recover','Agree terms, coordinate dispatch, inspect the part and record installation, testing and restoration.']],
 'for-factories':[['Keep recovery coordinated','Give maintenance, stores and procurement a shared record of each breakdown.'],['Report at the machine','Attach label photos, dimensions and datasheets. Capture impact and the time by which the part is needed.'],['Use your network','Check internal stock, invite approved suppliers and authorize local or peer sourcing.'],['Control substitutions','Route alternatives to technical reviewers. Compare eligible options before committing inventory.']],
 'for-suppliers':[['Respond to industrial demand','Receive relevant emergency enquiries from verified businesses.'],['Set your reach','Choose part categories, list your locations and manage network relationships.'],['Confirm stock','Offer from inventory or enter a specific part. Include evidence, commercial terms and an availability window.'],['Coordinate handover','Accept a reservation, confirm readiness and share dispatch and handover records.']],
 about:[['Purpose-built for breakdown recovery','SpareLink brings spare-part sourcing and machine recovery into one traceable workflow.'],['Evidence before assumptions','A photo supports an availability claim. Physical inspection and engineering sign-off are separate decisions.'],['Controlled participation','Businesses choose where to share stock and who can act. Coverage depends on participating organizations.'],['Scope','The platform coordinates people and records their decisions. It cannot certify compatibility, guarantee stock or promise a restart time.']]}
const errors:Record<string,string>={'denied':'Access denied','error':'Something went wrong','maintenance':'Service unavailable','404':'Page not found'}
function Steps(){
 const [active,set]=useState(0)
 return <section className="steps wrap" id="ladder"><div className="eyebrow">The Rescue Ladder</div><h2>Four ways to find the right part</h2>
 <div className="ladder">{ladder.map(([title],i)=>{const Icon=icons[i];return <button key={title} aria-pressed={active===i} onClick={()=>set(i)}><Icon/><small>LEVEL 0{i}</small><strong>{title}</strong></button>})}</div>
 <p>{ladder[active][1]}</p><Link to="/how-it-works">Explore the full workflow →</Link></section>
}
const nav=['how-it-works','for-factories','for-suppliers','pricing','about']
export default function Public(){
 const page=useLocation().pathname.slice(1)
 const [open,set]=useState(false)
 const content=useData('/public-content')
 const items=(type:string)=>(content.data||[]).filter((i:any)=>i.kind===type)
 const blocks=(type:string)=>items(type).map((x:any)=><article className="panel prose" key={x.id}><h3>{x.title}</h3>{x.body}</article>)
 const cta=<Link className="btn" to={'/register'+(page==='for-suppliers'?'?kind=supplier':'')}>Get started <ArrowRight size={17}/></Link>
 return <div className="public"><header><div className="wrap bar" onClick={()=>open&&set(false)}><Brand/><nav className={open?'open':''}>{nav.map(n=><NavLink key={n} to={'/'+n}>{n.replaceAll('-',' ')}</NavLink>)}</nav><div className="actions"><Link to="/login">Sign in</Link>{cta}<button className="plain mobile" aria-label="Navigation" onClick={e=>{e.stopPropagation();set(!open)}}><Menu/></button></div></div></header>
 {!page?<><section className="hero"><div className="wrap heroGrid"><div><span className="kicker"><i/> Industrial breakdown recovery</span><h1>When machines stop, <em>find the part.</em></h1>
 <p>Coordinate emergency spare-part sourcing across your inventory, trusted suppliers and nearby factories. Track every step through to restart.</p>
 <div className="actions">{cta}<Link className="btn secondary" to="/how-it-works">How it works <ArrowRight size={17}/></Link></div></div>
 <div className="blueprint"><Bearing/><small>FIG. 01 &nbsp; / &nbsp; BALL BEARING</small></div></div></section>
 <div className="band"><div className="wrap trio">{[[Network,'Multi-source search'],[ShieldCheck,'Technical review'],[Clock3,'Real-time coordination']].map(([Icon,text]:any)=><div key={text}><Icon/>{text}</div>)}</div></div>
 <Steps/><section className="wrap split">{nav.slice(1,3).map(n=><article className="panel" key={n}><h3>{marketing[n][0][0]}</h3><p>{marketing[n][0][1]}</p><Link to={'/'+n}>{n==='for-factories'?'For factories':'For suppliers'} →</Link></article>)}</section>
 <section className="wrap steps"><h2>From a stopped line to a recorded restart</h2><p>Scattered calls make it difficult to tell which part fits or who has it on hand. Report the failure once, review technical evidence, reserve the selected part and record receipt, installation and testing.</p>
 <h2>Frequently asked questions</h2>{[...items('faq'),{title:'Does a stock photo guarantee a match?',body:'No. Review the specifications and confirm availability. A qualified person must assess uncertain alternatives.'},{title:'Who can see our stock?',body:'Inventory stays within your workspace. Authorized staff choose which offers to share with a requesting business.'}].map((x,i)=><details key={i}><summary>{x.title}<ChevronDown/></summary><p>{x.body}</p></details>)}</section></>:
 <main className="wrap steps narrow">{marketing[page]?<>{marketing[page].map(([t,d],i)=><section key={t}>{i?<h2>{t}</h2>:<h1>{t}</h1>}<p>{d}</p></section>)}{cta}</>:page==='contact'?<><h1>Contact us</h1>{blocks('contact')}<Form path="/contact" submit="Send enquiry" schema={fields('name business email:email phone category:Sales|Onboarding|Support|Other message:area consent:check')} /></>:['pricing','terms','privacy'].includes(page)?<><h1>{page}</h1><PageState q={content}/>{blocks(page)}{content.data&&!items(page).length&&<p>{page==='pricing'?'Contact us to discuss pricing for your business.':'No published document is available yet. Contact us for details.'}</p>}</>:<><h1>{errors[page]||errors['404']}</h1><Link to="/">Return home</Link></>}</main>}
 <footer><div className="wrap"><div className="bar"><Brand/><Link to="/contact">Contact our team →</Link></div><div className="actions">{[...nav,'contact','privacy','terms'].map(n=><Link key={n} to={'/'+n}>{n.replaceAll('-',' ')}</Link>)}</div></div></footer></div>
}
