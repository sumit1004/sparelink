import {useState} from 'react'
import {fields,Form,Table,PageState,useData,useMe,Files,Facts,Show,label,act} from '../ui'
import {Metrics,Timeline} from './Workspace'
import {ReasonAction} from './Sourcing'

const columns:any={businesses:'id name kind city country state submitted',users:'id name email verified suspended memberships',categories:'id name version archived rules',requests:'id business state urgency deadline stages next_run',reservations:'id buyer supplier request state fulfillment expires handover received',support:'id business category request assigned state created',jobs:'id kind ref state attempts due error',content:'id kind title published updated',audit:'created actor business action entity ref request fields'}

export default function Admin({section}:any){
 const path='/admin/'+section,[search,set]=useState(''),[page,go]=useState(1),me=useMe()
 const q=useData(path+'?page='+page+'&search='+encodeURIComponent(search))
 const d=q.data
 if(!d)return <PageState q={q}/>
 if(section==='overview')return <><Metrics items={d.metrics}/><div className="panel"><div className="panel-head"><h2>Administrative activity</h2><span className="meta">Platform operations</span></div><Timeline rows={d.activity}/></div></>
 if(section==='routing')return <><section className="panel"><div className="panel-head"><h2>Rescue Ladder policy</h2><span className="meta">v{d.current?.version||0}</span></div><p>Order defines enabled sourcing tiers. Urgency maps names to escalation delays in minutes (0 launches tiers in parallel). Response and confirmation windows use minutes.</p>
 <Form path={path} schema={fields('order:json urgency:json response:number confirmation:number radius:number retries:number weights:json')} initial={d.current} submit="Publish routing policy"/></section><div className="panel"><h2>Policy version history</h2><Table rows={d.history} cols="created actor version snapshot"/></div></>
 function editor(x:any={}){
  const cat=section==='categories'
  return <Show title={x.id?'Edit':'Create'}>{(close:any)=><>{cat&&<p>Add the attributes for this category. Map unit names to positive multipliers in JSON. Leave {} for dimensionless values. A tolerance requires a documented authority.</p>}
  <Form path={path+'?id='+(x.id||0)} schema={fields(cat?'name attributes:json documentation?:check archived?:check':'kind:pricing|privacy|terms|contact|faq title body:area published?:check',{}, {documentation:'Require manufacturer PDF'})} initial={{attributes:[],...x,...x.rules}} onDone={close}/></>}</Show>
 }
 function actions(x:any){
  if(['content','categories'].includes(section))return editor(x)
  if(section==='jobs')return x.state==='failed'?<button type="button" onClick={()=>act(path+'/'+x.id+'/retry')}>Retry</button>:null
  if(section==='support')return <Show title="Resolve">{(close:any)=><><Facts row={x}/><Form path={path+'/'+x.id} initial={x} schema={fields('state:open|assigned|investigating|resolved|closed notes:area resolution?:area')} submit="Assign to me and save" onDone={close}/></>}</Show>
  const user=section==='users'
  const actions=user?x.id===me.user.id?[]:['revoke',x.suspended?'reactivate':'suspend']:x.state==='suspended'?['reactivate']:['suspend',...x.state==='submitted'?['verify','reject','documents']:[]]
  return <Show title="Review"><Facts row={x}/><Files files={x.files}/><div className="actions">{actions.map(k=><ReasonAction key={k} title={label(k)} path={path+'/'+x.id+'/'+k}/>)}</div></Show>
 }
 return <div className="panel">
  {['content','categories'].includes(section)&&<div className="panel-head"><h2>{label(section)}</h2>{editor()}</div>}
  {section==='audit'&&<Form schema={fields('search?',{},{search:'Action, entity, actor ID, organization ID or request ID'})} submit="Filter" onDone={(b:any)=>{set(b.search||'');go(1)}}/>}
  <Table server={section==='audit'} rows={d.items||d} cols={columns[section]} actions={['requests','reservations','audit'].includes(section)?undefined:actions}/>
  {section==='audit'&&<div className="actions" style={{marginTop:12}}><button type="button" disabled={page<=1} onClick={()=>go(page-1)}>Previous</button><span className="meta num">{page} · {d.count} events</span><button type="button" disabled={page*30>=d.count} onClick={()=>go(page+1)}>Next</button></div>}
  {d.history&&<><h2>Version history</h2><Table rows={d.history} cols="ref version actor created snapshot"/></>}
 </div>
}
