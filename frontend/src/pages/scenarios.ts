import {call} from '../api/client'

export const roles:Record<string,string[]>={
 factory:['Factory administrator','Northstar Forging','Manage the plant and review recovery reports.'],
 maintenance:['Maintenance','Northstar Forging','Report equipment failures and record restarts.'],
 technical:['Technical','Northstar Forging','Approve or reject engineering alternatives.'],
 procurement:['Procurement','Northstar Forging','Compare offers and request reservations.'],
 inventory:['Inventory','Northstar Forging','Confirm shelf stock and manage transfers.'],
 supplier:['Supplier administrator','Vela Motion','Manage incoming requests, teams and stock.'],
 staff:['Supplier staff','Vela Motion','Offer stock, accept holds and dispatch parts.'],
 dealer:['Dealer','Relay Industrial','Respond to local sourcing requests.'],
 dual:['Dual business','Harbor Works','Switch between factory and supply or lend to a peer.'],
 admin:['Platform administrator','Demo administration','Verify businesses and inspect routing, jobs and audit logs.'],
 onboarding:['New factory','Juniper Press','Complete eight onboarding steps.'],
 applicant:['Submitted supplier','Quartz Drives','Review a pending application.']
}
export const scenarios:Record<string,string[]>={
 alternative:['Alternative bearing','Review a documented replacement, lock stock and restart Line 4.'],
 internal:['Internal stock','Transfer two pumps from your own stores.'],
 supplier:['Approved supplier','Source the exact conveyor motor from an approved vendor.'],
 timeout:['Supplier timeout','Watch an accelerated one-minute window trigger local sourcing.'],
 peer:['Peer assistance','Borrow two bearings from a verified peer plant.'],
 conflict:['Competing reservations','Try to allocate the last two motors twice, then release them.'],
 onboarding:['Business verification','Submit an eight-step application and inspect it as administrator.']
}
export const tour=(d:any)=>[
 ['Why a stopped line matters','A missing bearing can stop an entire shift. Start with the plant’s open incidents and reported downtime.','factory','factory/overview'],
 ['Check stores first','Compare the machine specification with available quantities before asking another business.','inventory','factory/inventory'],
 ['Know the machine','Maintenance links engineering requirements to specific machines and locations.','maintenance','factory/machines'],
 ['Report the failure','Record the occurrence, deadline and acceptable conditions. The workflow exercise supplies a prefilled example.','maintenance','factory/breakdowns/new'],
 ['Follow the Rescue Ladder','Inspect the source pools, contacts and deadlines. A critical request can reach several pools immediately.','procurement','factory/breakdowns/'+d.ids.review],
 ['Provide evidence','A supplier confirms identity, quantity, readiness and the availability window.','staff','supplier/offers'],
 ['Review the substitution','A different part number requires a decision on this exact revision. Inspect its engineering assessment.','technical','factory/approvals'],
 ['Protect scarce stock','Procurement requests a hold. Acceptance locks managed stock until handover or release.','supplier','supplier/reservations'],
 ['Record recovery','Inspect the delivery, install it and test the machine before declaring restoration.','maintenance','factory/breakdowns/'+d.ids.completed],
 ['Check the outcome','Reports use actual sandbox records. Switch to platform administrator afterwards to inspect audit logs.','factory','factory/reports']
]
const when=(m:number)=>new Date(Date.now()+m*60000).toISOString()
const reason={reason:'Checked against the synthetic shift record'}
export function guide(key:string,d:any){
 const r=d.cases[key], b=r?.booking, o=r?.offer, f='factory/', s='supplier/'
 function step(n:number,role:string,path:string,label:string,why:string,run?:()=>Promise<any>){
  return {n,role,path:'/app/'+path,label,why,run}
 }
 if(key==='onboarding'){
  const state=d.applicant
  return state==='verified'?step(15,'onboarding',f+'overview','Verified','The new factory can now participate.'):
   state==='submitted'?step(9,'admin','admin/businesses','Review Juniper Press','Check the submitted profile and select Verify on the business page.'):
   step(1,'onboarding','onboarding','Complete onboarding','Use onboarding@example.com and fictional contact details. Save each step and submit for review.')
 }
 if(key==='conflict'){
  const [a,c]=d.conflict,[first,second]=d.ids.conflict
  const hold=(i:number)=>call('/reservations/'+i+'/accept',reason)
  if(a==='pending')return step(1,'staff',s+'reservations','Accept hold #'+first,'Two motors remain for two competing requests.',()=>hold(first))
  if(a==='accepted')return step(6,'staff',s+'reservations','Try second hold','A conflict should block the second allocation. Then cancel the first hold to release stock.',()=>hold(second))
  if(c==='pending')return step(11,'staff',s+'reservations','Accept released stock','Check that the second order can now claim the motors.',()=>hold(second))
  return step(15,'staff',s+'inventory','Review allocation','Inspect the current reserved quantity in the listing.')
 }
 const internal=key==='internal', peer=key==='peer', timed=key==='timeout', alt=key==='alternative'
 const pool=internal?'internal':peer?'peer':timed?'local':'approved'
 const who=internal?'inventory':peer?'dual':timed?'dealer':'staff'
 const source=d.ids[who==='staff'?'supplier':internal?'factory':who]
 const number=internal?'HP-210':key==='supplier'?'CM-11':'BR-6208'
 const stockNumber=alt?'AX-6208':number
 const target=r?.targets[pool], factory=d.ids.factory
 const incident=f+'breakdowns/'+r?.id
 if(!r)return step(1,'maintenance',f+'breakdowns/new','Submit sample breakdown',
  'Report a critical stop requiring two '+number+' units. Check the machine and stock first, or submit the prepared case.',
  ()=>call('/breakdowns',{...d.parts[number],title:scenarios[key][0]+' · Emergency stop',description:'Drive shut down on vibration alarm',
   occurred:when(-18),deadline:when(120),location:factory.site,machine:factory.machines[number],urgency:timed?'urgent':'critical',
   severity:'critical',quantity:2,conditions:['new'],alternatives:alt?'documented':'none',exact:!alt,
   pools:timed?['approved','local']:internal?['internal']:['internal',pool],radius:120,peer_authorized:peer,preference:'pickup',key:'training-'+key}))
 if(r.state==='closed')return step(15,'factory',f+'reports','Recovery complete','Review recorded downtime and sourcing results. The case is closed.')
 if(['cancelled','unsuccessful'].includes(r.state)||target?.state==='expired'&&!o)
  return step(2,'procurement',incident,'Review sourcing','This route has ended. Inspect the timeline or restart the scenario.')
 if(!target)return step(2,'procurement',incident,'Watch the ladder',timed?'Accelerated demo timing. After one minute, the scheduler expires the supplier and contacts a local dealer on its next pass.':'Check routing, pool eligibility and sharing permissions.')
 if(!o||o.technical==='rejected')return step(3,who,s+'requests/'+target.id,o?'Revise offer':'Submit '+stockNumber+' offer',
  (alt?'Attach a sample data sheet for the 40 mm replacement. ':peer?'Offer a peer loan. ':internal?'Confirm the physical shelf count. ':'Confirm managed stock. ')+ 'Two new units, ready in 5 minutes, held price for 90 minutes.',
  async()=>{
   const files:number[]=[]
   if(alt){
    const form=new FormData()
    form.append('file',new Blob([await (await fetch('/sample-bearing.pdf')).arrayBuffer()],{type:'application/pdf'}),'AX-6208.pdf')
    files.push((await call('/evidence',form)).id)
   }
   return call('/offers?id='+(o?.id||0),{...d.parts[stockNumber],target:target.id,stock:source.stock[stockNumber],location:source.site,
    quantity:2,condition:'new',identity_confirmed:true,available:true,price:internal||peer?0:3400,currency:'INR',ready:when(5),
    expires:when(120),confirmation:when(90),arrangement:internal?'internal transfer':peer?'loan':'purchase',files,documentation:alt})
  })
 if(o.technical==='review required')return step(4,'technical',incident+'/compare','Approve replacement',
  'Compare the bore, part number and attached evidence. Approve this revision only if it meets the requirement. You can also reject it on the page.',
  ()=>call('/approvals/'+o.id+'/approve',{version:o.version,rules:o.rules,reason:'40 mm bore and sample substitution sheet reviewed'}))
 if(!b||['expired','cancelled','rejected'].includes(b.state))return step(5,'procurement',incident+'/compare','Request reservation',
  'Check ranking and terms. Request two units for 30 minutes. Supplier acceptance is still required.',
  ()=>call('/reservations',{offer:o.id,version:o.version,quantity:2,terms:'Two units at Bay 1',expires:when(30)}))
 if(b.state==='pending')return step(6,who,s+'reservations','Accept and lock stock','The database checks free quantity under lock before accepting the hold.',
  ()=>call('/reservations/'+b.id+'/accept',reason))
 if(b.state==='accepted'){
  const action=({'awaiting preparation':'ready',ready:internal?'handed over':'dispatched', 'collection arranged':'handed over',
    dispatched:'in transit','in transit':'received','handed over':'received',received:'inspection pending','inspection pending':'accepted'} as any)[b.fulfillment]
  const inbound=['received','inspection pending','accepted'].includes(action)
  return step(7+['ready','dispatched','in transit','received','inspection pending','accepted'].indexOf(action),
   inbound?'inventory':who,(inbound?f:s)+'fulfillment','Record '+action,
   inbound?'Check the count and condition of both units before accepting delivery.':'At handover, the inventory ledger deducts the reserved quantity.',
   ()=>call('/fulfillments/'+b.id+'/'+action,{...reason,quantity:2,condition:'good'}))
 }
 if(b.restoration==='restored')return step(14,'maintenance',incident,'Close breakdown','The line is running. Close the case to preserve the recovery history.',()=>call('/breakdowns/'+r.id+'/close',reason))
 const action=({'pending':'installed','installed':'test passed','test passed':'restored'} as any)[b.restoration]
 return step(13,'maintenance',f+'restoration','Record '+action,'Confirm installation, a successful test and then restoration in order.',
  ()=>call('/restorations/'+b.id+'/'+action,reason))
}
