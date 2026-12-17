import {useEffect,useState,useRef,Fragment,useId} from 'react'
import {TechnicalFields} from './components/TechnicalFields'
import {useForm} from 'react-hook-form'
import {Link} from 'react-router-dom'
import {Eye,EyeOff,Link2,Inbox,ArrowUpDown,X,Download,Search} from 'lucide-react'
import {cache,call,toast,prefix,useMe} from './api/client'
export * from './api/client'
export type Row=Record<string,any>
export const label=(k:string)=>k.replaceAll('_',' ').replaceAll('-',' ').replace(/^./,s=>s.toUpperCase())
export const opts=(list:Row[]=[],name='name')=>list.map(x=>[x.id,x[name]||'#'+x.id])
export const Brand=()=><Link to="/" className="brand"><span className="brand-mark"><Link2 size={16} strokeWidth={2.2}/></span>Spare<b>Link</b></Link>
export function PageState({q}:any){return q.isLoading?<div className="skeleton" role="status">Loading…</div>:q.error?<p role="alert">{q.error.message} <button type="button" onClick={()=>q.refetch()}>Retry</button></p>:null}
export const Empty=({text='No records yet.'})=><div className="empty"><Inbox size={18} strokeWidth={1.75}/><span>{text}</span></div>
export function Modal({title,children,close}:any){
 const ref=useRef<HTMLDialogElement>(null)
 const prevRef=useRef<HTMLElement|null>(null)
 const headingId=useId()
 useEffect(()=>{
  prevRef.current=document.activeElement as HTMLElement|null
  ref.current?.showModal()
  return ()=>{prevRef.current?.focus?.()}
 },[])
 return <dialog ref={ref} aria-modal="true" aria-labelledby={headingId} onCancel={e=>{e.preventDefault();close()}}><div className="bar"><h2 id={headingId}>{title}</h2><button type="button" aria-label="Close" className="plain" onClick={close}><X size={18}/></button></div>{children}</dialog>
}
export function Show({title,children}:any){
 const [open,set]=useState(false)
 return <><button type="button" onClick={()=>set(true)}>{title}</button>{open&&<Modal title={title} close={()=>set(false)}>{typeof children==='function'?children(()=>set(false)):children}</Modal>}</>
}
export function display(v:any,tz?:string):string{
 if(v===null||v===undefined||v==='')return '—'
 if(typeof v==='boolean')return v?'Yes':'No'
 if(Array.isArray(v))return v.map(x=>display(x,tz)).join(', ')
 if(typeof v==='object')return Object.entries(v).map(([k,x])=>label(k)+' · '+display(x,tz)).join(' / ')
 if(typeof v==='string'&&/^\d{4}-\d\d-\d\dT\d\d:/.test(v)){
  const date=new Date(v+(/Z|[+-]\d\d:\d\d$/.test(v)?'':'Z'))
  if(Number.isFinite(+date))return date.toLocaleString(undefined,{timeZone:tz,dateStyle:'medium',timeStyle:'short'})
 }
 return String(v)
}
export function Facts({row,keys}:any){
 const tz=useMe()?.user.preferences.timezone
 return <dl>{(keys?.split(' ')||Object.keys(row)).map((k:string)=><Fragment key={k}><dt>{label(k)}</dt><dd className={['id','quantity','price','available','reserved','minutes','score','km','version','attempts','count'].includes(k)?'num':undefined}>{display(row[k],tz)}</dd></Fragment>)}</dl>
}
export function csv(records:Row[],name='sparelink'){
 if(!records.length)return
 const keys=Object.keys(records[0])
 const quote=(v:any)=>{const t=typeof v==='object'?JSON.stringify(v):String(v??'');return '"'+(/^[\s=+@-]/.test(t)?"'":'')+t.replaceAll('"','""')+'"'}
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([[keys,...records.map(r=>keys.map(k=>r[k]))].map(row=>row.map(quote).join(',')).join('\r\n')],{type:'text/csv'}))
 a.download=name+'.csv';a.click();URL.revokeObjectURL(a.href)
}
const NUM_COLS=new Set(['id','request','quantity','price','available','reserved','unread','eligible','score','km','version','attempts','count','requests','responses','fulfilled'])
const STATUS_COLS=new Set(['state','urgency','technical','availability','fulfillment'])
export function Table({rows=[],cols,actions,exportable=false,empty,server=false}:any){
 const [query,set]=useState(''),[sort,by]=useState(''),[page,go]=useState(0)
 const tz=useMe()?.user.preferences.timezone
 const columns:string[]=cols.split(' ')
 const data:Row[]=rows.filter((r:Row)=>Object.values(r).some(x=>display(x,tz).toLowerCase().includes(query.toLowerCase())))
 const key=sort.replace(/^-/,'')
 if(key)data.sort((a,b)=>String(a[key]).localeCompare(String(b[key]),undefined,{numeric:true})*(sort.startsWith('-')?-1:1))
 const offset=server?0:Math.min(page,Math.max(0,Math.ceil(data.length/15)-1))*15
 return <div className="table">{!server&&<div className="actions"><label className="search"><Search size={15}/><input value={query} aria-label="Filter records" placeholder="Filter records" onChange={e=>{go(0);set(e.target.value)}}/></label>{exportable&&<button type="button" disabled={!data.length} onClick={()=>csv(data)}><Download size={15}/> Export</button>}</div>}
 {!data.length?<Empty text={empty}/>:<div className="scroll"><table><thead><tr>{columns.map(k=><th key={k}><button type="button" className="plain" onClick={()=>by(sort===k?'-'+k:k)}>{label(k)} <ArrowUpDown size={12}/></button></th>)}{actions&&<th>Actions</th>}</tr></thead>
 <tbody>{data.slice(offset,server?undefined:offset+15).map((r:Row,i)=><tr key={r.id??i}>{columns.map(k=><td key={k} className={NUM_COLS.has(k)?'num':undefined}>{STATUS_COLS.has(k)?<span className={'badge '+r[k]}>{display(r[k],tz)}</span>:display(r[k],tz)}</td>)}{actions&&<td><div className="actions">{actions(r)}</div></td>}</tr>)}</tbody></table></div>}
 {!server&&data.length>15&&<div className="actions"><button type="button" disabled={!offset} onClick={()=>go(offset/15-1)}>Previous</button><span className="meta num">{offset+1}–{Math.min(data.length,offset+15)} of {data.length}</span><button type="button" disabled={offset+15>=data.length} onClick={()=>go(offset/15+1)}>Next</button></div>}</div>
}
export function fields(spec:string,choices:Row={},names:Row={}){
 return spec.split(/\s+/).filter(Boolean).map(entry=>{
 const [raw,t='text']=entry.split(':'),key=raw.replace('?','')
 const options=choices[key]||(t.includes('|')?t.split('|'):undefined)
 return {key,type:t==='multi'?'multi':options?'select':t,optional:raw.includes('?'),options,title:names[key]||({consent:'I consent to processing the supplied information and accept the published terms and privacy policy where available.',specs:'Technical attributes and units',files:'Documents or photos · JPEG, PNG, PDF',number:'Part number'} as Row)[key]||label(key)}
 })
}
export async function upload(file:File){
 const data=new FormData()
 data.set('file',file)
 return (await call('/evidence',data)).id
}
export function parseField(f:any,v:any){
 if(f.type==='file')return v
 if(f.type==='check'){if(!f.optional&&!v)throw Error(f.title+' is required');return !!v}
 if(f.type==='multi'){
  const selected=(Array.isArray(v)?v:v?[v]:[]).map((i:any)=>/^\d+$/.test(i)?Number(i):i)
  if(!f.optional&&!selected.length)throw Error(f.title+' is required')
  return selected
 }
 const clean=typeof v==='string'?v.trim():v
 if(clean===''||clean==null){if(!f.optional)throw Error(f.title+' is required');return undefined}
 if(f.type==='email'&&!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(clean))throw Error(f.title+': enter a valid email address.')
 if(f.type==='json'){try{return JSON.parse(clean)}catch{throw Error('Invalid JSON in '+f.title)}}
 if(f.type==='datetime-local')return new Date(clean).toISOString()
 if(f.type==='number'||f.type==='select'&&/^\d+$/.test(String(clean)))return Number(clean)
 return clean
}
export function FieldList({schema,register,control,category,visible,toggle,idPrefix='f-'}:any){
 return <div className="formGrid">{schema.map(({key,title,type,optional,options}:any)=>{
 const technical=type==='json'&&['specs','attributes'].includes(key)
 const props=technical?{}:register(key)
 const fid=idPrefix+key
 return <div className={['area','json','file','multi','check'].includes(type)?'wide field':'field'} key={key}>
 {type==='multi'?<fieldset><legend>{title}</legend>{!options?.length&&<small>No options available</small>}{options?.map((o:any)=>{const [v,n]=Array.isArray(o)?o:[o,o];return <label key={v}><input type="checkbox" {...props} value={v}/>{n}</label>})}</fieldset>:
 type==='check'?<label><input type="checkbox" {...props}/>{title}</label>:<><label htmlFor={fid}>{title}{!optional&&' *'}</label>
 {technical?<TechnicalFields name={key} control={control} category={(cache.getQueryData<any[]>(['/categories'])||[]).find(c=>c.id===Number(category))}/>:type==='select'?<select id={fid} {...props}><option value="">Select…</option>{options.map((o:any)=>{const [v,n]=Array.isArray(o)?o:[o,o];return <option key={v} value={v}>{n}</option>})}</select>:
 ['area','json'].includes(type)?<textarea rows={type==='json'?5:3} id={fid} {...props}/>:<div className="control"><input type={type==='password'&&visible?'text':type} id={fid} {...props} multiple={type==='file'} accept={type==='file'?'.pdf,.jpg,.jpeg,.png':undefined} step="any"/>{type==='password'&&toggle&&<button className="plain" type="button" aria-label="Toggle password visibility" onClick={()=>toggle(!visible)}>{visible?<EyeOff size={16}/>:<Eye size={16}/>}</button>}</div>}</>}
 </div>})}</div>
}
export function Form({schema,path,initial={},submit='Save',onDone,transform,steps,review=false,onChange,idPrefix='f-',children}:any){
 const [step,next]=useState(0),[maxStep,setMax]=useState(0),[error,fail]=useState(''),[visible,toggle]=useState(false)
 const sections:any[]=steps||[{schema}]
 const all:any[]=sections.flatMap(x=>x.schema)
 const defaults:Row={}
 for(const {key,type} of all){
  if(type==='file'){defaults[key]=undefined;continue}
  let v=initial[key]
  if(type==='json'&&v!==undefined)v=JSON.stringify(v,null,2)
  if(type==='datetime-local'&&v){const d=new Date(v+(!/Z|[+-]\d\d:\d\d$/.test(v)?'Z':''));v=new Date(+d-d.getTimezoneOffset()*60000).toISOString().slice(0,16)}
  defaults[key]=type==='multi'?(v||[]).map(String):v??(type==='check'?false:'')
 }
 const {register,control,watch,handleSubmit,getValues,formState:{isSubmitting}}=useForm({defaultValues:defaults})
 const category=watch('category')
 const end=sections.length-1+Number(review)
 const save=handleSubmit(async values=>{
  fail('')
  try{
   if(step<end){
    sections[step].schema.forEach((f:any)=>parseField(f,values[f.key]))
    const to=step+1
    setMax(m=>Math.max(m,to))
    next(to)
    return
   }
   const body:Row={}
   for(const f of all){
    const value=parseField(f,values[f.key])
    if(f.type==='file'){body[f.key]=[];for(const file of Array.from(value||[]) as File[])body[f.key].push(await upload(file))}
    else if(value!==undefined)body[f.key]=value
   }
   if(body.password&&('confirm' in body)&&(body.password.length<12||body.password!==body.confirm))throw Error('Enter matching passwords of at least 12 characters')
   const payload=transform?await transform(body):body
   const result=path?await call(path,payload):payload
   if(path){toast(result?.message||'Saved');if(!path.startsWith('/auth/')&&path!=='/invitations/accept')await cache.invalidateQueries()}
   await onDone?.(result,body)
  }catch(e:any){fail(e.message)}
 })
 const navSteps=steps?[...sections,...(review?[{title:'Review'}]:[])]:[]
 return <form onSubmit={save} onChange={()=>onChange?.(getValues())} noValidate>
 {steps&&<div className="stepsBar" role="tablist" aria-label="Form steps">{navSteps.map((x,i)=>{
  const locked=i>maxStep
  return <button type="button" key={i} role="tab" aria-selected={i===step} aria-current={i===step?'step':undefined} data-locked={locked?'true':undefined} title={locked?'Complete step '+(maxStep+1)+' ('+navSteps[maxStep].title+') first':undefined} className={i===step?'active':locked?'locked':'done'} onClick={()=>{
   if(i===step)return
   if(locked){fail('Complete step '+(maxStep+1)+' ('+navSteps[maxStep].title+') and select Continue before opening '+x.title+'.');return}
   fail('');next(i)
  }}>{i+1}. {x.title}</button>
 })}</div>}
 {sections.map((section,i)=><div key={i} hidden={i!==step}><FieldList schema={section.schema} register={register} control={control} category={category} visible={visible} toggle={toggle} idPrefix={idPrefix}/>{section.extra}</div>)}
 {step===sections.length&&<Facts row={Object.fromEntries(all.map(f=>[f.title,f.type==='file'?Array.from(getValues(f.key)||[]).map((x:any)=>x.name):getValues(f.key)]))}/>}
 {children}{error&&<p role="alert">{error}</p>}<div className="actions">{step>0&&<button disabled={isSubmitting} type="button" onClick={()=>{fail('');next(step-1)}}>Back</button>}<button className="btn" disabled={isSubmitting}>{isSubmitting?'Saving…':step<end?'Continue':submit}</button></div></form>
}
export function Files({files=[]}:any){
 return <div className="actions">{files.map((f:any)=><a key={f.id} href={prefix+'/evidence/'+f.id} target="_blank" rel="noreferrer">{f.mime.startsWith('image')&&<img className="thumb" alt={f.name} src={prefix+'/evidence/'+f.id}/>} {f.name} · {display(f.created)}</a>)}</div>
}
