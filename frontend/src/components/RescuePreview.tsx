import {ShieldCheck,CheckCircle2,Clock3,Lock} from 'lucide-react'

const tiers=[
 {code:'00 · Internal',name:'Internal plant stores',detail:'Warehouse B · 2 unallocated units matched specs',state:'Eligible',tone:'eligible'},
 {code:'01 · Approved',name:'Approved vendor panel',detail:'2 category-qualified suppliers notified · PDF evidence ready',state:'Active',tone:'available'},
 {code:'02 · Local',name:'Verified regional dealers',detail:'Radius 120 km · Scheduled if approved vendors lapse',state:'Queued',tone:'pending'},
 {code:'03 · Peer',name:'Peer factory network',detail:'Surplus loan pool · Disabled unless peer sharing authorized',state:'Excluded',tone:'draft'},
]

export function RescuePreview(){
 return (
  <div className="preview-frame" role="region" aria-label="Illustrative Rescue Ladder sourcing workflow preview">
   <div className="preview-bar">
    <strong>Rescue Ladder · Sample Incident Sequence</strong>
    <span className="preview-tag">Illustrative preview</span>
   </div>
   <div className="preview-body">
    <div className="preview-incident">
     <div>
      <strong>6308-2RS Deep Groove Bearing</strong>
      <small>Line 4 Main Drive · Exact match or documented alternative</small>
     </div>
     <span className="badge critical">Critical</span>
    </div>
    <div className="preview-tiers">
     {tiers.map((t,i)=>(
      <div key={t.code} className={`preview-tier ${i===0?'done':i===1?'active':i===2?'waiting':''}`}>
       <span className="mono">{t.code.split(' ')[0]}</span>
       <div>
        <strong>{t.name}</strong>
        <div className="meta">{t.detail}</div>
       </div>
       <span className={`badge ${t.tone}`}>{t.state}</span>
      </div>
     ))}
    </div>
    <div className="preview-footer">
     <span><ShieldCheck size={14}/> Spec review → Reservation → Recovery log</span>
     <span><CheckCircle2 size={14}/> Audit trail recorded</span>
    </div>
    <small className="meta"><Clock3 size={12}/> Illustrative workflow preview only, not live customer data · <Lock size={12}/> Cross-org isolation enforced</small>
   </div>
  </div>
 )
}
