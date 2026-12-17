import {useState} from 'react'
import {Link,useNavigate} from 'react-router-dom'
import {fields,Form,Table,PageState,useData,useMe,Files,Facts,Show,opts,call,act,display,label,csv,toast,Empty} from '../ui'
import {identity,RulesHelp,conditions,Geo} from './Assets'
import {Messages,Timeline} from './Workspace'

const base='/app/factory/breakdowns'
const active=['submitted','sourcing','eligible offers available','awaiting technical review']
const states=['draft',...active,'reservation pending','reserved','fulfillment in progress','received','restoration pending','unsuccessful','restored','closed','cancelled']

export function Breakdowns(){
 const me=useMe()
 const [filters,set]=useState<any>({sort:'-created'}),[page,go]=useState(1)
 const path='/breakdowns?'+new URLSearchParams(filters)
 const q=useData(path+'&page='+page),b=useData('/businesses/current'),m=useData('/machines'),l=useData('/locations')
 return <>
 <div className="panel">
  <div className="panel-head"><h2>Search &amp; filters</h2>{me.permissions.some((p:string)=>['maintain','buy'].includes(p))&&<Link className="btn" to={base+'/new'}>+ Report breakdown</Link>}</div>
  <Form schema={fields('search? state? urgency? machine? location? start?:date end?:date sort',{state:states,urgency:Object.keys(b.data?.policy.urgency||{}),machine:opts(m.data),location:opts(l.data),sort:['-created','created','deadline','-deadline','title','urgency','state','severity','owner']})} initial={filters} submit="Search" onDone={(v:any)=>{set(v);go(1)}}/>
 </div>
 <PageState q={q}/>{q.data&&<div className="panel"><Table server rows={q.data.items} cols="id title machine location owner deadline urgency state eligible" actions={(r:any)=><Link to={base+'/'+r.id}>Open</Link>}/>
 <div className="actions" style={{marginTop:12}}><button type="button" disabled={page===1} onClick={()=>go(page-1)}>Previous</button><span className="meta num">Page {page} · {q.data.count} records</span><button type="button" disabled={page*20>=q.data.count} onClick={()=>go(page+1)}>Next</button>
 <button type="button" disabled={!q.data.count} onClick={async()=>{try{csv((await call(path+'&export=true')).items)}catch(e:any){toast(e.message)}}}>Export results</button></div></div>}</>
}

export function ReportForm({row}:any){
 const nav=useNavigate(),me=useMe(),[key]=useState(()=>crypto.randomUUID())
 const b=useData('/businesses/current'),m=useData('/machines'),l=useData('/locations'),c=useData('/categories'),n=useData('/network',me.permissions.includes('network'))
 if(!b.data)return <PageState q={b}/>
 const p=b.data.policy
 const suppliers=opts(n.data?.filter((x:any)=>x.links.some((l:any)=>l.buyer===me.workspace&&l.kind==='vendor'&&l.state==='approved')))
 const steps=[
 {title:'Breakdown',schema:fields('location machine title description:area occurred:datetime-local severity:low|moderate|high|critical urgency deadline:datetime-local impact?',{location:opts(l.data),machine:opts(m.data),urgency:Object.keys(p.urgency)},{impact:'Production impact'}),extra:<Link to="/app/factory/machines">Manage machines</Link>},
 {title:'Part',schema:fields(identity+' reference? quantity:number conditions:multi exact?:check alternatives:none|documented|review files?:file',{category:opts(c.data),conditions},{reference:'Machine reference',exact:'Require exact manufacturer and part number',conditions:'Acceptable conditions'}),extra:<RulesHelp cats={c.data}/>},
 {title:'Sourcing',schema:fields('pools:multi suppliers?:multi radius:number peer_authorized?:check preference:pickup|delivery|either constraints?:area notes?:area'+(row?'':' draft?:check'),{pools:p.order,suppliers},{radius:'Maximum radius in km · limit '+p.radius,suppliers:'Approved suppliers · leave empty for all relevant suppliers',notes:'Notes shared with responders',draft:'Save as draft without sourcing',peer_authorized:'Authorize sharing with peer factories'})}]
 return <section className="panel"><div className="panel-head"><div><h2>{row?'Publish revised requirements':'Report a breakdown'}</h2><small>Times use this device’s local time zone. Attach only authorized documents.</small></div></div>
 <Form steps={steps} review initial={{quantity:1,conditions:['new'],specs:{},alternatives:'none',pools:p.order.filter((x:string)=>x!=='peer'),radius:p.radius,...row?.details}} transform={(v:any)=>({...v,key})} path={'/breakdowns?id='+(row?.id||0)} onDone={(r:any)=>nav(base+'/'+r.id)} submit={row?'Publish revision':'Submit'}/></section>
}

export function ReasonAction({title,path,extra={},schema='reason',initial={},submit}:any){
 return <Show title={title}>{(close:any)=><Form schema={fields(schema)} path={path} initial={initial} onDone={close} transform={(v:any)=>({...v,...extra})} submit={submit||title}/>}</Show>
}

function History({id}:any){
 const q=useData('/offers/'+id+'/history')
 return <><PageState q={q}/>{q.data&&<><Files files={q.data.files}/><Table rows={q.data.versions} cols="version details assessment technical reviewer decision updated"/><Timeline rows={q.data.events}/></>}</>
}

function Candidate({o,request}:any){
 const me=useMe(),can=(x:string)=>me.permissions.includes(x)
 const ok='score' in o.ranking
 const actions=[...(can('review')&&o.technical==='review required'?['approve','reject']:[]),...(can('buy')||can('maintain')?['evidence',...o.technical==='review required'?['review']:[]]:[]),...((can('review')||can('stock'))&&me.workspace!==o.supplier?['inspect']:[])]
 return <article className="panel"><div className="panel-head"><h3>#{o.id} · {o.source}</h3><span className={'badge '+o.technical}>{o.technical}</span></div>
 <Facts row={o} keys="technical assessment evidence confirmed confirmation availability ranking decision reviewer_name"/>
 <details><summary>Requirements and supplier specifications</summary><Facts row={request||o.requirement}/><h3>Offer</h3><Facts row={o.details}/><Facts row={o} keys="pickup managed"/>{o.pickup&&<Geo points={[o.pickup]}/>}</details>
 <Files files={o.files}/><div className="actions"><Show title="History"><History id={o.id}/></Show>
 {o.actionable&&actions.map(x=><ReasonAction key={x} title={({evidence:'Request evidence',review:'Request review',inspect:'Record independent inspection'} as any)[x]||label(x)} path={'/approvals/'+o.id+'/'+x} extra={{version:o.version,rules:o.assessment.rules}} schema={x==='inspect'?'reason files?:file':'reason'}/>)}
 {ok&&can('buy')&&<ReasonAction title="Reserve" path="/reservations" extra={{offer:o.id,version:o.version}} initial={{quantity:request?.quantity||o.requirement?.quantity}} schema="quantity:number terms:area expires:datetime-local"/>}</div></article>
}

function Compare({r}:any){
 const eligible=r.offers.filter((o:any)=>'score' in o.ranking)
 return <><div className="panel"><div className="panel-head"><h2>Eligible shortlist</h2><small>Deadline group first, then weighted score. Reliability requires 3+ completed reservations.</small></div>
 <Table cols="id source manufacturer number quantity condition price currency components ready earliest eta deadline km evidence confirmed confirmation classification reliability score points" rows={eligible.map((o:any)=>({...o,...o.details,...o.ranking,...o.assessment}))}/></div>
 {eligible.map((o:any)=><Candidate key={o.id} o={o} request={r.details}/>)}<h2>Excluded or pending review</h2>
 {r.offers.filter((o:any)=>!('score' in o.ranking)).map((o:any)=><Candidate key={o.id} o={o} request={r.details}/>)}</>
}

export function Incident({id,sub}:any){
 const q=useData('/breakdowns/'+id),me=useMe(),r=q.data
 if(!r)return <PageState q={q}/>
 if(sub==='edit')return <ReportForm row={r}/>
 if(sub==='compare')return <><div className="actions"><Link to={base+'/'+id}>← Request #{id}</Link></div><Compare r={r}/></>
 const buy=me.permissions.includes('buy'),write=buy||me.permissions.includes('maintain'),open=active.includes(r.state)
 const actions=write?[...open&&buy?['escalate',...r.state==='eligible offers available'?['stop']:[]]:[],...r.state==='unsuccessful'?['resume']:[],...open||['unsuccessful','draft'].includes(r.state)?['cancel']:[],...r.state==='restored'?['close']:[]]:[]
 return <><section className="panel"><div className="panel-head"><div><small className="mono">REQUEST #{id} · REVISION {r.version}</small><h2>{r.title}</h2></div><span className={'badge '+r.state}>{r.state}</span></div>
 <Facts row={r} keys="site machine_name urgency severity state deadline minutes"/>
 <div className="actions"><Link className="btn" to={base+'/'+id+'/compare'}>Compare offers</Link>
 {write&&(open||['draft','unsuccessful'].includes(r.state))&&<Link to={base+'/'+id+'/edit'}>Revise requirements or scope</Link>}
 {actions.map(x=><ReasonAction key={x} title={x==='stop'?'Stop outstanding outreach':label(x)} path={'/breakdowns/'+id+'/'+x}/>)}</div>
 <details open><summary>Requirements</summary><Facts row={r.details}/><Files files={r.files}/></details>
 <details><summary>Revision history</summary><Table rows={r.versions} cols="version created actor snapshot" actions={(v:any)=><Files files={v.documents}/>}/></details></section>
 <section className="panel"><div className="panel-head"><h2>Rescue Ladder</h2><small>Four-tier escalation sequence</small></div><div className="ladder">{r.policy.order.map((k:string,i:number)=><article key={k} className={r.stages[k]?'reached':''}><small className="mono">Tier 0{i} · {k}</small><strong>{r.stages[k]?r.stages[k].contacted+' contacted':r.details.pools.includes(k)?'Waiting':'Excluded'}</strong></article>)}</div>
 <Table rows={r.targets} cols="name pool version deadline state reason candidates" actions={(x:any)=>x.pool==='internal'&&me.permissions.includes('stock')?<Link to={'/app/supplier/requests/'+x.id}>Confirm stock</Link>:null}/></section>
 <Compare r={r}/><div className="panel"><h2>Reservations and recovery</h2><Table rows={r.reservations} cols="id quantity state fulfillment restoration inspection" actions={()=><Link to="/app/factory/reservations">Manage</Link>}/></div>
 <Messages request={r.id}/><div className="panel"><h2>Activity</h2><Timeline rows={r.activity}/></div></>
}

function Proposal({target,offer,done}:any){
 const inv=useData('/inventory'),cats=useData('/categories'),locations=useData('/locations')
 const [stock,set]=useState<number|undefined>(offer?.stock)
 const item=inv.data?.find((v:any)=>v.id===stock)
 const t=target?.id||offer.target
 const spec=identity+' condition quantity:number location price?:number currency? components? available?:check identity_confirmed?:check ready:datetime-local earliest?:datetime-local eta?:datetime-local expires:datetime-local confirmation:datetime-local files?:file documentation?:check arrangement:purchase|internal transfer|loan notes?:area'
 const schema=fields(spec.replace('arrangement:purchase|internal transfer|loan','arrangement'),{arrangement:['purchase','internal transfer','loan'],category:opts(cats.data),condition:conditions,location:opts(locations.data)},{confirmation:'Stock confirmation expiry',expires:'Offer expiry',ready:'Pickup readiness',eta:'Latest delivery estimate',earliest:'Earliest delivery estimate',price:'Unit price',currency:'Three-letter currency',available:'I confirm physical availability',identity_confirmed:'I confirm manufacturer and part number',documentation:'Manufacturer documentation attached'})
 return <><label>Inventory listing<select value={stock||''} onChange={e=>set(Number(e.target.value)||undefined)}><option value="">Manual offer</option>{inv.data?.map((x:any)=><option key={x.id} value={x.id}>#{x.id} · {x.number} · {x.available} available</option>)}</select></label>
 <RulesHelp cats={cats.data}/><p>Use local time. Reattach evidence when revising. External stock is supplier-confirmed only.</p>
 <Form key={String(stock)+!!item} path={'/offers?id='+(offer?.id||0)} schema={schema} initial={{specs:{},arrangement:target?.pool==='internal'?'internal transfer':'purchase',...offer?.details,...item,quantity:offer?.quantity||target?.requirement.quantity,available:false,identity_confirmed:false,documentation:false}} transform={(b:any)=>({...b,stock,target:t})} onDone={done} submit="Submit offer"/></>
}

export function Enquiries({id}:any){
 const q=useData('/sourcing-targets')
 if(!q.data)return <PageState q={q}/>
 if(!id)return <div className="panel"><div className="panel-head"><h2>Sourcing queue</h2><span className="num meta">{q.data.length} requests</span></div><Table rows={q.data.map((x:any)=>({...x,...x.requirement}))} cols="request buyer number quantity urgency preference deadline respond_by state request_state" actions={(r:any)=><Link to={'/app/supplier/requests/'+r.id}>Open</Link>}/></div>
 const x=q.data.find((v:any)=>v.id===Number(id))
 if(!x)return <Empty text="Request unavailable"/>
 return <><div className="panel"><div className="panel-head"><h2>#{x.request} · {x.buyer}</h2><span className={'badge '+x.state}>{x.state}</span></div><Facts row={x} keys="pool respond_by confirmation_minutes request_state state candidates"/><Facts row={x.requirement}/><Files files={x.files}/>
 <div className="actions">{['sent','reviewed'].includes(x.state)&&<><button type="button" onClick={()=>act('/sourcing-targets/'+id+'/review',{reason:'Reviewed'})}>Mark reviewed</button><ReasonAction title="Decline" path={'/sourcing-targets/'+id+'/decline'}/></>}
 {['sent','reviewed','responded'].includes(x.state)&&active.includes(x.request_state)&&<Show title="Submit offer">{(close:any)=><Proposal target={x} done={close}/>}</Show>}</div></div>
 <div className="panel"><h2>Submitted offers</h2><Table rows={x.offers} cols="id details technical evidence availability"/></div><Messages target={x.id}/></>
}

export function Offers({buyer}:any){
 const q=useData(buyer?'/assessments':'/offers')
 return <div className="panel"><div className="panel-head"><h2>{buyer?'Candidate technical review':'Offer submissions'}</h2></div><PageState q={q}/><Table rows={q.data} cols={buyer?'id request source technical decision reviewer_name':'id request quantity price currency availability technical evidence expires selection request_state'} actions={(o:any)=>buyer?<Show title="Assess"><Candidate o={o}/></Show>:<>
 <Show title="Details"><Facts row={o.details}/><Files files={o.files}/><History id={o.id}/></Show>
 {o.actionable&&o.availability!=='withdrawn'&&<><Show title="Revise">{(close:any)=><Proposal offer={o} done={close}/>}</Show>
 {['withdraw','unavailable'].map(k=><ReasonAction key={k} path={'/offers/'+o.id+'/'+k} title={label(k)} extra={{version:o.version}}/>)}</>}</>}/></div>
}
