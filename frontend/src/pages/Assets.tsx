import {useState,useEffect,useRef} from 'react'
import {Link,useLocation,useNavigate} from 'react-router-dom'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import {useData,fields,Form,PageState,Table,act,Show,opts,display,Facts,Files,useMe,call,Empty,cache,toast} from '../ui'
export const identity='category manufacturer number specs:json'
export const conditions=['new','used','refurbished']
export function RulesHelp({cats}:any){
 return <details><summary>Specification format and category rules</summary><p>Select a category to load its attributes. CSV specifications use a JSON object keyed by each exact attribute name, with “value” and “unit” inside. Numeric conversions use only the configured unit factors.</p>
 {cats?.map((c:any)=><article key={c.id}><strong>#{c.id} {c.name} · v{c.version}</strong><Facts row={c.rules}/></article>)}</details>
}
function Import(){
 const [report,set]=useState<any>()
 return <><p>UTF-8 CSV · maximum 5,000 rows. Use numeric location and category IDs. Valid rows are saved individually.</p>
 <code>location,category,manufacturer,number,specs,condition,quantity,bin,visibility</code>
 <p>Use new, used or refurbished and private, approved, peer or network visibility.</p>
 <input type="file" accept=".csv" onChange={async e=>{
  const file=e.target.files?.[0];if(!file)return
  const body=new FormData();body.set('file',file)
  try{set(await call('/inventory/imports',body));cache.invalidateQueries()}catch(e:any){toast(e.message)}
 }}/>{report&&<><p>{report.count} rows saved</p><Table rows={report.errors} cols="row error" empty="No invalid records"/></>}</>
}
export function Assets({type,id}:any){
 const stock=type==='inventory',path='/'+type+(id?'/'+id:'')
 const base=useLocation().pathname,nav=useNavigate()
 const q=useData(path),locations=useData('/locations'),cats=useData('/categories'),me=useMe()
 const [filters,set]=useState<any>({})
 const r=q.data,can=me.permissions.includes(stock?'stock':'maintain')
 const options={location:opts(locations.data),category:opts(cats.data),condition:conditions}
 function edit(x:any={}){
  const schema=fields(stock?identity+' quantity:number condition location bin? visibility:private|approved|peer|network files?:file':'name manufacturer model serial? criticality:standard|high|critical location files?:file',options,{name:'Equipment identifier'})
  return <Show title={x.id?'Edit':stock?'Add inventory':'Register machine'}>{(close:any)=><>{stock&&<RulesHelp cats={cats.data}/>}<Form schema={schema} path={'/'+type+'?id='+(x.id||0)} initial={{...x,specs:x.specs||{},files:undefined}} onDone={close}/></>}</Show>
 }
 if(!r)return <PageState q={q}/>
 if(!id)return <><div className="actions">{can&&edit()}{can&&stock&&<Show title="Import CSV"><RulesHelp cats={cats.data}/><Facts row={{locations:options.location}}/><Import/></Show>}</div>
 <details><summary>Filters</summary><Form schema={fields('location? manufacturer? '+(stock?'category? number? condition?':'criticality?:standard|high|critical'),options)} onDone={set} submit="Filter"/></details>
 <Table rows={r.filter((x:any)=>Object.entries(filters).every(([k,v])=>typeof v==='number'?x[k]===v:String(x[k]).toLowerCase().includes(String(v).toLowerCase())))} exportable cols={stock?'id manufacturer number category location condition available reserved status confirmed':'id name manufacturer model serial criticality location'} actions={(x:any)=><Link to={base+'/'+x.id}>Open</Link>}/></>
 return <><div className="actions"><Link to={'..'} onClick={e=>{e.preventDefault();nav(base.slice(0,base.lastIndexOf('/')))}}>← All {type}</Link>{can&&edit(r)}
 {can&&<button onClick={async()=>{if(await act(path+'/archive',{},'Archive this record?'))nav(base.slice(0,base.lastIndexOf('/')))}}>Archive</button>}</div>
 <div className="panel"><Facts row={r} keys={stock?'manufacturer number category specs location bin available reserved quantity condition visibility confirmed updated':'name manufacturer model serial criticality location updated'}/><Files files={r.files}/></div>
 {stock?<>{can&&<Show title="Adjust or confirm">{(close:any)=><><p>Use a zero adjustment to confirm physical stock.</p><Form path={path+'/adjust'} schema={fields('delta:number reason')} onDone={close}/></>}</Show>}
 <h2>Movements</h2><Table rows={r.movements} cols="created actor delta held reason"/><h2>Reservations</h2><Table rows={r.reservations} cols="id request quantity state expires"/></>:<>
 {can&&<Show title="Associate part">{(close:any)=><><RulesHelp cats={cats.data}/><Form path={'/parts?machine='+id} schema={fields(identity,options)} initial={{specs:{}}} onDone={close}/></>}</Show>}
 <Table rows={r.parts} cols="manufacturer number category specs" actions={can?(x:any)=><button onClick={()=>act('/parts/'+x.id+'/archive',{},'Remove association?')}>Remove</button>:null}/>
 <h2>Breakdown history</h2><Table rows={r.history} cols="title occurred state restored minutes" actions={(x:any)=><Link to={'/app/factory/breakdowns/'+x.id}>Open</Link>}/></>}</>
}
export function Geo({points}:any){
 const ref=useRef<HTMLDivElement>(null),me=useMe()
 const values=points.filter((x:any)=>x?.lat!=null&&x.lon!=null)
 useEffect(()=>{
  if(!ref.current||!values.length||!me.tiles)return
  const map=L.map(ref.current)
  L.tileLayer(me.tiles,{attribution:me.credit}).addTo(map)
  const marks=values.map((p:any)=>{
   const el=document.createElement('span');el.textContent=p.name+' · '+p.address+(p.km!=null?' · '+p.km+' km':'')
   return L.circleMarker([Number(p.lat),Number(p.lon)],{radius:8,color:p.business===me.workspace?'#16a34a':'#2563eb',fillOpacity:.8}).bindPopup(el).addTo(map)
  })
  map.fitBounds(L.featureGroup(marks).getBounds(),{padding:[30,30],maxZoom:15})
  return ()=>{map.remove()}
 },[JSON.stringify(values),me.tiles])
 return !values.length?<Empty text="No confirmed coordinates available."/>:!me.tiles?<p>Map provider unavailable. Use the address list.</p>:<div className="map" ref={ref}/>
}
export function Directory(){
 const [filter,set]=useState<any>({}),[tab,choose]=useState('discover'),[map,toggle]=useState(false)
 const me=useMe(),q=useData('/network?'+new URLSearchParams(filter)),locs=useData('/locations'),cats=useData('/categories')
 const data=q.data?.filter((b:any)=>tab==='discover'||tab==='local'&&b.kind==='dealer'||b.links.some((l:any)=>tab==='peer'?l.kind==='peer':l.state===tab))||[]
 return <><div className="actions">{['discover','approved','local','peer','pending','blocked'].map(t=><button className={t===tab?'btn':''} key={t} onClick={()=>choose(t)}>{t}</button>)}</div>
 <div className="panel"><Form schema={fields('origin? radius?:number category?',{origin:opts(locs.data),category:opts(cats.data)},{radius:'Radius in km from origin'})} onDone={set} submit="Filter network"/></div>
 <button onClick={()=>toggle(!map)}>{map?'Show list':'Show map'}</button><PageState q={q}/>
 {map?<Geo points={[...(locs.data||[]),...data.flatMap((b:any)=>b.locations)]}/>:<Table rows={data} cols="name city kind categories locations" actions={(b:any)=><Show title="Profile"><Facts row={b.profile}/>
 {b.locations.map((x:any)=><article key={x.id}>{x.address} · {x.km==null?'Distance unavailable':x.km+' km'} {me.routing&&filter.origin?<button onClick={async()=>{try{toast(display(await call('/network/route?origin='+filter.origin+'&destination='+x.id)))}catch(e:any){toast(e.message)}}}>Estimate travel</button>:<small>Route estimate unavailable</small>}</article>)}
 <div className="actions">{['vendor','peer'].filter(k=>!b.links.some((l:any)=>l.kind===k&&l.buyer===me.workspace&&!['removed','declined'].includes(l.state))).map(k=><button key={k} onClick={()=>act('/network/'+b.id+'/invite?kind='+k)}>Invite {k}</button>)}</div>
 {b.links.map((l:any)=>{const buyer=l.buyer===me.workspace
 const actions=l.state==='blocked'?buyer?['unblock']:[]:[...(buyer?['block']:[]),...(!buyer&&l.state==='pending'?['accept','decline']:[]),...(buyer&&l.state==='accepted'?['approve']:[]),...(!buyer&&['approved','accepted'].includes(l.state)?[l.share?'private':'share']:[]),'remove']
 return <article key={l.id}>{l.kind} · {l.state} · {l.share?'sharing enabled':'private'}<div className="actions">{actions.map(k=><button key={k} onClick={()=>act('/network/'+l.id+'/change/'+k,{},k+' relationship?')}>{k}</button>)}</div></article>})}</Show>}/>}</>
}
