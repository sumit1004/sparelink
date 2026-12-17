import {Link,NavLink,useLocation} from 'react-router-dom'
import {ArrowRight,Boxes,Factory,Store,Warehouse,ChevronDown,Menu,ShieldCheck,Clock3,Network,Lock,FileCheck2} from 'lucide-react'
import {useState} from 'react'
import {Brand,Form,useData,PageState,fields} from '../ui'
import {RescuePreview} from '../components/RescuePreview'

export const pools=['internal','approved','local','peer']
export const ladder=[
 ['Internal stock','Check the factory’s own shelves first. Match the part, verify unallocated quantity and ask inventory staff to confirm it.'],
 ['Approved suppliers','Reach suppliers already approved by your procurement team for the relevant category.'],
 ['Local dealers','Expand the search to verified dealers within the authorized radius of your factory.'],
 ['Peer factories','Ask trusted plants about surplus stock and agreed loans, subject to their sharing permissions.']]
const icons=[Warehouse,Boxes,Store,Factory]

const buyerCopy=[
 ['Keep emergency recovery coordinated','Give maintenance, stores, procurement and technical reviewers a shared record of each breakdown.'],
 ['Capture exact part data at the machine','Attach nameplate photos, dimensional specifications and datasheets alongside target restart deadlines.'],
 ['Search across structured pools','Check internal stock first, notify approved suppliers and authorize regional dealer or peer sourcing on schedule.'],
 ['Control technical substitutions','Route alternative candidates to designated technical reviewers before committing reservations or stock.']
]

const marketing:Record<string,string[][]>={
 'how-it-works':[['From stopped line to recorded restart','Report the machine failure, specify the part and set a deadline. Your Rescue Ladder controls who receives the request and when.'],...ladder,['Assess technical evidence and rank options','Compare documented specifications, confirmation windows, readiness times and pricing in one shortlist.'], ['Reserve, dispatch and verify recovery','Lock stock atomically upon supplier acceptance, track handover and inspection and log machine installation and test results.']],
 'for-factories':buyerCopy,
 'for-buyers':buyerCopy,
 'for-suppliers':[['Respond to qualified industrial demand','Receive structured spare-part requests from verified industrial buyers.'],
 ['Configure reach and specialty categories','Select part categories, declare pickup locations and control visibility with buyer networks.'],
 ['Submit evidence-backed availability','Offer from inventory or manual entries with readiness windows, pricing and specification datasheets.'],
 ['Coordinate reservation and dispatch','Accept reservation terms cleanly, allocate managed stock atomically and log ready and handover milestones.']],
 'security':[['Defense-in-depth workspace isolation','Every SpareLink workflow separates tenant records across verified organizations and role capabilities.'],
 ['Session and transport controls','Passwords use Argon2id hashing; sessions issue HttpOnly SameSite cookies paired with strict CSRF tokens and explicit origin verification.'],
 ['Organization and role access control','Memberships enforce capability boundaries across factory maintenance, procurement, technical approval, inventory, supplier staff and workspace administration.'],
 ['Sandboxed evidence and audit trails','Uploaded PDFs and images undergo magic-byte validation, serve under restrictive sandboxed CSP headers and emit tamper-evident revision snapshots.']],
 about:[['Purpose-built for breakdown recovery','SpareLink brings spare-part sourcing and machine recovery into one traceable workflow.'],
 ['Evidence before assumptions','Photos and datasheets support availability claims. Physical inspection and engineering sign-off remain explicit recorded decisions.'],
 ['Controlled network participation','Organizations decide when to share inventory and which relationships to authorize.'],
 ['Operational scope','The platform coordinates teams and preserves decision history. It does not guarantee physical delivery or unverified part compatibility.']]
}

const staticFaqs=[
 {title:'Does a stock photo guarantee part compatibility?',body:'No. Review the dimensional attributes, condition, and manufacturer documentation. Uncertain alternatives are routed to a technical reviewer before reservation.'},
 {title:'Who can view our internal stock?',body:'Inventory listings remain private to your workspace unless authorized staff explicitly expose visibility to approved networks, peers, or sourcing offers.'},
 {title:'How are duplicate reservations prevented?',body:'When a supplier accepts a reservation backed by managed inventory, SpareLink locks and updates reserved stock atomically in MySQL inside a row-locked transaction.'},
 {title:'When are onboarding confirmation emails sent?',body:'Draft section saves persist directly without sending emails. One confirmation notification is dispatched after final submission transitions to awaiting verification.'}
]

const errors:Record<string,string>={'denied':'Access denied','error':'Something went wrong','maintenance':'Service unavailable','404':'Page not found'}
function Steps(){
 const [active,set]=useState(0)
 return <section className="steps wrap" id="ladder"><span className="eyebrow">The Rescue Ladder</span><h2>Four ordered tiers to recover critical parts</h2>
 <div className="ladder">{ladder.map(([title],i)=>{const Icon=icons[i];return <button type="button" key={title} aria-pressed={active===i} onClick={()=>set(i)}><Icon size={20} strokeWidth={1.75}/><small className="mono">Tier 0{i}</small><strong>{title}</strong></button>})}</div>
 <p>{ladder[active][1]}</p><Link to="/how-it-works">Explore the full workflow →</Link></section>
}
const nav=[['how-it-works','How it works'],['for-buyers','For buyers'],['for-suppliers','For suppliers'],['pricing','Pricing'],['security','Security'],['faq','FAQ'],['about','About']]
import {demoURL} from '../demoConfig'
export default function Public(){
 const page=useLocation().pathname.slice(1)
 const [open,set]=useState(false)
 const content=useData('/public-content')
 const items=(type:string)=>(content.data||[]).filter((i:any)=>i.kind===type)
 const blocks=(type:string)=>items(type).map((x:any)=><article className="panel prose" key={x.id}><h3>{x.title}</h3>{x.body}</article>)
 const cta=<Link className="btn" to={'/register'+(page==='for-suppliers'?'?kind=supplier':'')}>Get started <ArrowRight size={16}/></Link>
 const demo=demoURL&&<a className="btn secondary" href={demoURL}>Explore Live Demo <ArrowRight size={16}/></a>
 const allFaqs=[...items('faq'),...staticFaqs]
 return <div className="public">
 <a className="skip-link" href="#main-content">Skip to main content</a>
 <header><div className="wrap bar" onClick={()=>open&&set(false)}><Brand/><nav aria-label="Primary" className={open?'open':''}>{nav.map(([slug,text])=><NavLink key={slug} to={'/'+slug}>{text}</NavLink>)}{demoURL&&<a href={demoURL}>Demo</a>}</nav><div className="actions"><Link to="/login">Sign in</Link>{cta}<button type="button" className="plain mobile" aria-label="Navigation" aria-expanded={open} onClick={e=>{e.stopPropagation();set(!open)}}><Menu size={20}/></button></div></div></header>
 {!page?<main id="main-content"><section className="hero"><div className="wrap heroGrid"><div><span className="kicker">Industrial breakdown recovery</span><h1>When machines stop, <em>source the exact part.</em></h1>
 <p>Coordinate emergency spare-part sourcing across plant inventory, approved vendors, regional dealers, and peer plants with evidence-backed technical approval.</p>
 <div className="actions">{cta}{demo||<Link className="btn secondary" to="/how-it-works">How it works <ArrowRight size={16}/></Link>}</div>{demo&&<small style={{display:'block',marginTop:12}}>No registration required. Explore an interactive sandbox with sample industrial data.</small>}</div>
 <RescuePreview/></div></section>
 <div className="band"><div className="wrap trio"><div><Network size={18}/>Tiered multi-source escalation</div><div><ShieldCheck size={18}/>Engineering review &amp; evidence lock</div><div><Clock3 size={18}/>Real-time reservation &amp; recovery trail</div></div></div>
 <Steps/><section className="wrap split"><article className="panel"><h3>For plant maintenance and procurement</h3><p>{buyerCopy[0][1]}</p><Link to="/for-buyers">Buyer capabilities →</Link></article><article className="panel"><h3>For verified suppliers and dealers</h3><p>{marketing['for-suppliers'][0][1]}</p><Link to="/for-suppliers">Supplier capabilities →</Link></article></section>
 <section className="wrap steps"><div className="split"><article className="panel"><h2>From stopped line to recorded restart</h2><p>Scattered phone calls hide specification mismatches and stock conflicts. Capture part attributes once, compare documented offers cleanly, and track inspection through machine restart.</p><div className="actions"><Link to="/security"><Lock size={15}/> Security architecture</Link><Link to="/pricing"><FileCheck2 size={15}/> Plans and pricing</Link></div></article><article className="panel"><h2>Frequently asked questions</h2>{allFaqs.map((x,i)=><details key={i}><summary>{x.title}<ChevronDown/></summary><p>{x.body}</p></details>)}</article></div></section></main>:
 <main id="main-content" className="wrap steps narrow">{marketing[page]?<>{marketing[page].map(([t,d],i)=><section key={t}>{i?<h2>{t}</h2>:<h1>{t}</h1>}<p>{d}</p></section>)}<div className="actions">{cta}{demo}</div></>:page==='faq'?<><h1>Frequently asked questions</h1><p>Answers on verification, technical approvals, stock visibility, and reservations.</p>{allFaqs.map((x,i)=><details key={i}><summary>{x.title}<ChevronDown/></summary><p>{x.body}</p></details>)}</>:page==='contact'?<><h1>Contact our team</h1>{blocks('contact')}<Form path="/contact" submit="Send enquiry" schema={fields('name business email:email phone category:Sales|Onboarding|Support|Other message:area consent:check')} /></>:['pricing','terms','privacy'].includes(page)?<><h1>{page}</h1><PageState q={content}/>{blocks(page)}{content.data&&!items(page).length&&<p>{page==='pricing'?'Contact us to discuss commercial deployment for your organization.':'No published document is available yet. Contact our team for details.'}</p>}</>:<><h1>{errors[page]||errors['404']}</h1><p>The requested route could not be resolved or requires different access permissions.</p><Link className="btn" to="/">Return home</Link></>}</main>}
 <footer><div className="wrap"><div className="bar"><Brand/><Link to="/contact">Contact our team →</Link></div><div className="actions">{[...nav,['contact','Contact'],['privacy','Privacy'],['terms','Terms']].map(([slug,text])=><Link key={slug} to={'/'+slug}>{text}</Link>)}</div></div></footer></div>
}
