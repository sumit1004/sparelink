import {useState} from 'react'
import {Controller} from 'react-hook-form'

type Row=Record<string,any>
function parsed(value:any,fallback:any){
 try{return JSON.parse(value)}catch{return fallback}
}
function Specifications({field,category}:any){
 const current=parsed(field.value,{})
 const definitions=category?.rules?.attributes||[]
 if(!definitions.length)return <><small>{category?'No named attributes configured. Additional values can be entered as JSON.':'Choose a category to load the required fields.'}</small><textarea {...field} id="f-specs"/></>
 return <div className="formGrid">{definitions.map((r:Row)=>{
  const entry=current[r.name]||{}
  const units=Object.keys(r.units||{})
  function change(diff:Row){
   const next={...current,[r.name]:{unit:units[0]||'',value:null,...entry,...diff}}
   field.onChange(JSON.stringify(next))
  }
  return <div key={r.name}><label>{r.name} {r.mandatory?'*':''} · {r.critical?'critical':r.match}</label>
   <div className="control">{r.type==='boolean'?<select aria-label={r.name} value={String(entry.value??'')} onChange={e=>change({value:e.target.value===''?null:e.target.value==='true'})}><option value="">Unknown</option><option value="true">Yes</option><option value="false">No</option></select>:
   <input aria-label={r.name} value={entry.value??''} type={r.type==='number'?'number':'text'} step="any" onChange={e=>change({value:e.target.value})}/>}
   {!!units.length&&<select aria-label={r.name+' unit'} value={entry.unit??units[0]} onChange={e=>change({unit:e.target.value})}>{units.map(k=><option key={k}>{k}</option>)}</select>}</div></div>
 })}</div>
}
function DefinitionList({field}:any){
 const rules:Row[]=parsed(field.value,[])
 function save(next:Row[]){field.onChange(JSON.stringify(next))}
 return <>{rules.map((r,i)=>{
 function edit(diff:Row){save(rules.map((x,j)=>j===i?{...x,...diff}:x))}
 return <fieldset key={i}><legend>Attribute {i+1}</legend>
 <div className="formGrid"><label>Attribute name<input value={r.name} onChange={e=>edit({name:e.target.value})}/></label>
 <label>Type<select value={r.type} onChange={e=>edit({type:e.target.value,match:'exact',units:{}})}>{['number','text','boolean'].map(k=><option key={k}>{k}</option>)}</select></label>
 <label><input type="checkbox" checked={r.mandatory} onChange={e=>edit({mandatory:e.target.checked})}/>Mandatory</label>
 <label><input type="checkbox" checked={r.critical} onChange={e=>edit({critical:e.target.checked})}/>Reject conflicts</label>
 {r.type==='number'&&<><label>Matching rule<select value={r.match} onChange={e=>edit({match:e.target.value})}>{['exact','minimum','maximum','tolerance'].map(k=><option key={k}>{k}</option>)}</select></label>
 <label>Unit factors · JSON object<textarea defaultValue={JSON.stringify(r.units)} onChange={e=>edit({units:parsed(e.target.value,null)})}/></label>
 {r.match==='tolerance'&&<><label>Absolute tolerance<input type="number" defaultValue={r.tolerance} onChange={e=>edit({tolerance:e.target.value})}/></label>
 <label>Authority or document reference<input value={r.authority||''} onChange={e=>edit({authority:e.target.value})}/></label></>}</>}</div>
 <button type="button" onClick={()=>save(rules.filter((_,j)=>j!==i))}>Remove attribute</button></fieldset>
 })}<button type="button" onClick={()=>save([...rules,{name:'',units:{},mandatory:true,critical:true,type:'number',match:'exact',tolerance:0}])}>Add attribute</button></>
}
export function TechnicalFields({name,category,control}:any){
 return <Controller name={name} control={control} render={({field})=>name==='specs'?<Specifications field={field} category={category}/>:<DefinitionList field={field}/>}/>
}
