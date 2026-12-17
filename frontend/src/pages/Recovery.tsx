import {Link} from 'react-router-dom'
import {useData,useMe,PageState,Table,Show,label,Facts,Files} from '../ui'
import {ReasonAction} from './Sourcing'
import {Timeline} from './Workspace'

const transitions:any={
 'awaiting preparation':['ready'],ready:['collection arranged','dispatched','handed over'],
 'collection arranged':['dispatched','handed over'],dispatched:['in transit','received'],
 'handed over':['received'],'in transit':['received'],received:['inspection pending'],'inspection pending':['accepted','rejected']}
const recovery:any={pending:['installed','installation failed'],installed:['test passed','test failed'],'test passed':['restored','not restored']}

export function Bookings({area,page}:any){
 const supplier=area==='supplier',me=useMe()
 const q=useData((page==='restoration'?'/restorations':page==='fulfillment'?'/fulfillments':'/reservations')+'?side='+(supplier?'supplier':'buyer'))
 const has=(...p:string[])=>p.some(k=>me.permissions.includes(k))
 function actions(r:any){
  const sell=r.supplier===me.workspace&&has('stock','sell'),buy=r.buyer===me.workspace&&has('buy')
  const transfer=r.buyer===me.workspace&&has('buy','stock','maintain')
  return <Show title={'Manage #'+r.id}>
  <Facts row={r} keys="request source part quantity terms state expires fulfillment handover received inspection restoration"/>
  <p>{r.terms.managed?'SpareLink-managed stock. Allocation begins on acceptance.':'Supplier-confirmed only. External sales channels are outside the reservation lock.'}</p>
  <Files files={r.files}/><div className="actions">
  {r.buyer===me.workspace&&<Link to={'/app/factory/breakdowns/'+r.request}>Open request</Link>}
  {r.state==='pending'&&sell&&['accept','reject'].map(k=><ReasonAction key={k} title={k==='accept'?'Accept terms and expiry':'Reject'} path={'/reservations/'+r.id+'/'+k}/>)}
  {(sell||buy)&&!r.handover&&['pending','accepted'].includes(r.state)&&<ReasonAction title="Cancel reservation" path={'/reservations/'+r.id+'/cancel'}/>}
  {r.state==='accepted'&&transitions[r.fulfillment]?.filter((x:string)=>['ready','dispatched','handed over','in transit'].includes(x)?sell:transfer).map((x:string)=><ReasonAction key={x} title={label(x)} path={'/fulfillments/'+r.id+'/'+encodeURIComponent(x)} schema={'reason files?:file '+(['accepted','rejected'].includes(x)?'quantity:number condition':'tracking? transport?')}/>)}
  {r.state==='fulfilled'&&r.buyer===me.workspace&&has('maintain')&&recovery[r.restoration]?.map((x:string)=><ReasonAction key={x} title={label(x)} path={'/restorations/'+r.id+'/'+encodeURIComponent(x)} schema="reason files?:file"/>)}
  <Link to="/app/support">Report an issue</Link></div><h3>History</h3><Timeline rows={r.history}/></Show>
 }
 return <div className="panel"><div className="panel-head"><h2>{label(page)} registry</h2><span className="num meta">{q.data?.length||0} records</span></div><PageState q={q}/><Table rows={q.data?.filter((r:any)=>page!=='fulfillment'||r.accepted)} cols="id request source part quantity expires state fulfillment restoration" actions={actions}/></div>
}
