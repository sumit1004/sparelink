import {useState} from 'react'
import {Link,useSearchParams} from 'react-router-dom'
import {BarChart,Bar,XAxis,YAxis,ResponsiveContainer,Tooltip} from 'recharts'
import {useData,fields,Form,PageState,Table,act,Show,opts,display,Facts,Files,useMe,call,signedIn,Empty,csv,label} from '../ui'
export function Metrics({items}:any){
 return <div className="metrics">{Object.entries(items).map(([k,v])=><article className="panel" key={k}><small>{label(k)}</small><strong>{display(v)}</strong></article>)}</div>
}
export function Dashboard({side,reports}:any){
 const me=useMe(),[filters,set]=useState('')
 const supplier=side==='supplier'
 const q=useData('/reports?side='+(supplier?'supplier':'buyer')+'&overview='+!reports+'&'+filters)
 const locations=useData('/locations'),cats=useData('/categories'),notes=useData('/notifications')
 const d=q.data
 return <><div className="actions">{!supplier&&me.permissions.some((x:string)=>['maintain','buy'].includes(x))&&<Link className="btn" to="/app/factory/breakdowns/new">+ Report breakdown</Link>}
 <Link to="/app/notifications">{notes.data?.filter((x:any)=>!x.read).length||0} unread notifications</Link></div>
 {reports&&<div className="panel"><Form schema={fields('start?:date end?:date location? category?',{location:opts(locations.data),category:opts(cats.data)})} onDone={(b:any)=>set(new URLSearchParams(b).toString())} submit="Apply filters"/></div>}
 <PageState q={q}/>{d&&<><Metrics items={d.metrics}/>
 <div className="split"><section className="panel"><h2>{supplier?'Enquiries':'Breakdowns'} by month</h2>{d.trends.length?<ResponsiveContainer width="100%" height={220}><BarChart data={d.trends}><XAxis dataKey="date"/><YAxis allowDecimals={false}/><Tooltip/><Bar dataKey="count" fill="#2563eb" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer>:<Empty text="No recorded activity for this period."/>}</section>
 <section className="panel"><h2>Rescue Ladder</h2>{Object.keys(d.pools).length?<Facts row={d.pools}/>:<Empty text="No sourcing targets yet."/>}<h3>Urgency</h3><Facts row={d.urgency}/></section></div>
 <section className="panel"><h2>Performance</h2><p>Times in minutes. Rates in percent. A dash indicates insufficient data.</p><Facts row={d.performance}/>{reports&&<button onClick={()=>csv([{...d.metrics,...d.performance,...d.pools}])}>Export performance</button>}</section>
 <section className="panel"><h2>Upcoming deadlines</h2><Table rows={d.deadlines} cols={supplier?'request deadline':'id title deadline'}/></section>
 {reports&&<><h2>Supply performance</h2><Table rows={d.vendors} exportable cols="name requests responses fulfilled"/>{!supplier&&<><h2>Unsuccessful sourcing</h2><Table rows={d.failures} cols="request reason" exportable/></>}</>}
 <h2>Recent activity</h2><Timeline rows={d.activity}/></>}</>
}
export function Timeline({rows=[]}:any){
 const me=useMe()
 return <div className="timeline">{!rows.length&&<Empty/>}{rows.map((x:any)=><article key={x.id}><small>{display(x.created,me.user.preferences.timezone)} · {x.actor?'User #'+x.actor:'System'}</small><strong>{x.action}</strong>{x.info&&<span>{display(x.info)}</span>}</article>)}</div>
}
function Addresses(){
 const q=useData('/locations'),me=useMe()
 const [points,set]=useState<any[]>([])
 function form(item:any,close:any){
 return <>{me.geocoding?<Form schema={fields('address')} onDone={async(b:any)=>set(await call('/locations/geocode?address='+encodeURIComponent(b.address)))} submit="Find coordinates"/>:<p>Geocoding unavailable. Enter confirmed coordinates manually.</p>}
 {points.map((p,i)=><p key={i}>{p.name} · {p.lat}, {p.lon}</p>)}
 <Form schema={fields('name address lat?:number lon?:number visible?:check',{}, {visible:'Share this address and coordinates with authorized network participants'})} initial={item} path={'/locations?id='+(item.id||0)} onDone={close}/></>
 }
 return <><PageState q={q}/><Table rows={q.data} cols="id name address lat lon visible" actions={(r:any)=><><Show title="Edit">{(close:any)=>form(r,close)}</Show><button onClick={()=>act('/locations/'+r.id+'/archive',{},'Archive this location?')}>Archive</button></>}/>
 <Show title="Add location">{(close:any)=>form({},close)}</Show></>
}
export function SettingsPage(){
 const me=useMe(),q=useData('/businesses/current'),cats=useData('/categories')
 const b=q.data
 if(!b)return <PageState q={q}/>
 const steps=[
 {title:'Identity',schema:fields('name country city')},
 {title:'Contact',schema:fields('contact:email phone')},
 {title:'Locations',schema:[],extra:<p>Use the locations panel above to add at least one site before submitting.</p>},
 {title:'Participation',schema:fields('kind:factory|supplier|dealer|both description?:area hours? delivery? certifications?')},
 {title:'Industry',schema:fields('industry categories?:multi',{categories:opts(cats.data)})},
 {title:'Documents',schema:fields('files?:file')},
 {title:'Preferences',schema:fields('timezone discoverable?:check receiving?:check peers?:check pools:multi urgency?:json review_all?:check',{pools:b.platform.order},{timezone:'IANA time zone',urgency:'Urgency delays in minutes · JSON map, {} inherits platform defaults',review_all:'Require technical approval for every match'})},
 {title:'Verification',schema:fields('submit?:check',{}, {submit:'Submit business for administrator verification'}) ,extra:<p>Changing identity or participation requires verification again. Leave unchecked to save without submitting.</p>}]
 return <><div className="panel"><h2>{b.name} · {b.state}</h2><Link to="/app/notifications">View verification updates</Link>{me.permissions.includes('manage')&&<><h3>Locations</h3><Addresses/><h3>Business onboarding</h3>
 <Form steps={steps} initial={{timezone:'UTC',receiving:true,pools:b.platform.order,urgency:{},...b,...b.profile,...b.policies,submit:b.state!=='verified'}} path="/businesses/current" transform={async({files,...rest}:any)=>{if(files.length)await call('/businesses/documents',{files});return rest}} onDone={()=>location.assign('/app')}/></>}</div>
 <div className="panel"><h2>Notifications & security</h2><p>Email {me.mail?'configured':'unavailable'} · Push {me.push?'configured':'unavailable'}</p>
 <Form schema={fields('timezone email?:check push?:check')} initial={{timezone:b.profile.timezone||'UTC',...me.user.preferences}} path="/users/preferences"/>
 <div className="actions"><Link to="/forgot">Reset password</Link><button onClick={async()=>{if(await act('/users/revoke',{},'Sign out on all devices?')){signedIn(null);location.assign('/login')}}}>Revoke all sessions</button></div></div></>
}
export function Team(){
 const q=useData('/memberships'),d=q.data
 if(!d)return <PageState q={q}/>
 const roles={roles:d.roles}
 return <><Show title="Invite member">{(close:any)=><Form path="/invitations" schema={fields('email:email roles:multi',roles)} onDone={close}/>}</Show>
 <Table rows={d.members} cols="name email roles state" actions={(r:any)=><Show title="Manage">{(close:any)=><Form schema={fields('roles:multi state:active|suspended|removed',roles)} initial={r} path={'/memberships/'+r.id} onDone={close}/>}</Show>}/>
 <h2>Pending invitations</h2><Table rows={d.invitations} cols="email roles expires" actions={(r:any)=>['resend','revoke'].map(x=><button key={x} onClick={()=>act('/invitations/'+r.id+'/'+x)}>{x}</button>)}/><Timeline rows={d.activity}/></>
}
export function Notifications(){
 const q=useData('/notifications'),me=useMe()
 function link(r:any){
  if(r.entity==='messages')return '/app/messages?target='+r.info.target
  if(r.entity==='businesses')return '/app/settings'
  if(r.entity==='business_relationships')return me.permissions.includes('sell')?'/app/supplier/network':'/app/factory/network'
  if(r.entity==='reservations')return '/app/'+(r.side==='supplier'?'supplier':'factory')+'/reservations'
  if(r.entity==='sourcing_targets'&&(r.side==='supplier'||r.action==='Physical confirmation requested')&&r.action!=='Request superseded'&&r.action!=='Request cancelled')return '/app/supplier/requests/'+r.ref
  if(r.side==='supplier'&&r.request)return r.entity==='supplier_responses'?'/app/supplier/offers':'/app/supplier/requests'
  if(r.request)return '/app/factory/breakdowns/'+r.request
  return r.entity==='support_cases'?'/app/support':'/app/team'
 }
 return <><PageState q={q}/><button onClick={()=>act('/notifications/0/read')}>Mark all read</button>
 <Table rows={q.data} cols="action info created read" actions={(r:any)=><><Link to={link(r)} onClick={()=>act('/notifications/'+r.id+'/read')}>Open</Link>{!r.read&&<button onClick={()=>act('/notifications/'+r.id+'/read')}>Mark read</button>}</>}/></>
}
export function Messages({request,target}:any){
 const [params]=useSearchParams()
 const [id,set]=useState(target||Number(params.get('target')))
 const q=useData('/conversations'),m=useData('/messages/'+id,!!id)
 return <div className="panel"><h2>Conversations</h2><PageState q={q}/>{!target&&<Table rows={q.data?.filter((x:any)=>!request||x.request===request)} cols="request name unread" actions={(r:any)=><button onClick={()=>set(r.id)}>Open</button>}/>}
 {id>0&&<><PageState q={m}/>{m.data&&<><button onClick={()=>act('/messages/'+id+'/read')}>Mark read</button>{m.data.map((x:any)=><article key={x.id}><strong>{x.sender}</strong> · {display(x.created)}<p>{x.body}</p><Files files={x.files}/></article>)}<Form key={id+'-'+m.data.length} path={'/messages/'+id} schema={fields('body:area files?:file')} submit="Send message"/></>}</>}</div>
}
export function Support(){
 const q=useData('/support')
 return <><div className="panel"><Form path="/support" schema={fields('category request?:number message:area')} submit="Open case"/></div><PageState q={q}/><Table rows={q.data} cols="id category request message state resolution"/></>
}
