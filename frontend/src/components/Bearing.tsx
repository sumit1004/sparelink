// Orthographic cutaway assembled from annular races, cage and rolling elements.
export function Bearing(){
 const ring=(r:number,i:number)=>'M'+r+',0A'+r+','+r+' 0 1 1 -'+r+',0A'+r+','+r+' 0 1 1 '+r+',0 M'+i+',0A'+i+','+i+' 0 1 0 -'+i+',0A'+i+','+i+' 0 1 0 '+i+',0'
 const race=(r:number,i:number)=><g>
   <path d={ring(r,i)} fill="url(#face)" stroke="#40516e" strokeWidth="1.3"/>
   {[r-2,r-4,i+2,i+4].map(n=><circle key={n} r={n} stroke={n%4?'#fff':'#7d8a99'} fill="none" opacity=".8"/>)}
   {Array.from({length:16},(_,j)=><circle key={j} r={i+5+j*(r-i-10)/16} stroke="#fff" strokeWidth=".45" opacity=".4" fill="none"/>)}
 </g>
 return <svg className="bearing" viewBox="0 0 610 500" role="img" aria-label="Illustration of a precision ball bearing with engineering reference lines">
 <defs>
 {Object.entries({rim:['#26374f','#7387a1','#283850','#111c30','#354967','#8ea2bc','#f8fcff','#7c8eac','#364c69','#1e324b','#97aac3','#eff6ff','#526681'],face:['#68788d','#eaf2fc','#b1c1d5','#f9fdff','#c6cfdd','#73849b','#dce9f7','#a4b5ca','#fff','#8095ab'],inside:['#17243b','#7e91aa','#34445b','#111c2c','#586f8a','#dce8f6','#657587','#122037']}).map(([id,colors])=><linearGradient id={id} key={id} x1="0" y1="0" x2={id==='face'?'.82':'0'} y2="1">{colors.map((c,i)=><stop key={i} offset={i/(colors.length-1)} stopColor={c}/>)}</linearGradient>)}
 <radialGradient id="ball" cx=".31" cy=".2" r=".8">{['#fff','#f1f7ff','#7589a3','#27364c','#081227','#57708e','#d2dbe6','#324866'].map((c,i)=><stop key={i} offset={[0,.13,.32,.54,.7,.86,.97,1][i]} stopColor={c}/>)}</radialGradient>
 <filter id="shadow"><feGaussianBlur stdDeviation="12"/></filter>
 </defs>
 <g stroke="#759dd7" strokeWidth=".8" fill="none">
 <circle cx="303" cy="247" r="223" strokeDasharray="4 6"/><circle cx="303" cy="247" r="235" strokeDasharray="1 9" strokeWidth="6"/>
 <path d="M44 247H572M303 0V493M66 32V468M54 42H276M54 449H304M59 49l14 -14M59 456l14 -14"/>
 </g>
 <ellipse cx="288" cy="439" rx="162" ry="21" fill="#203550" opacity=".25" filter="url(#shadow)"/>
 <g transform="translate(341 231) rotate(-24)">
 {[203,165,113,78].map((n,k)=><g key={n}>
 <path d={`M0,-${n}h-87a${n*.79},${n} 0 0 0 0,${n*2}h87a${n*.79},${n} 0 0 1 0,-${2*n}`} fill={k%2?'url(#inside)':'url(#rim)'} stroke="#435572"/>
 {k===0&&[-84,-81,-7,-4].map(x=><ellipse key={x} cx={x} rx={n*.79} ry={n} fill="none" stroke="#fff" opacity=".42"/>)}
 </g>)}
 <g transform="scale(.79 1)">
 <path d={ring(171,106)} fill="#101d30"/>
 <path d={ring(159,119)} fill="url(#inside)"/>
 {Array.from({length:14},(_,i)=><g key={i} transform={`rotate(${i*360/14})`}><circle cx="139" r="29" fill="#0b1424" stroke="#97a5b6" strokeWidth="2"/><circle cx="139" cy="31" r="5" fill="url(#inside)" stroke="#bbcddd"/></g>)}
 {Array.from({length:14},(_,i)=><circle key={i} cx={139*Math.cos(i*Math.PI/7)} cy={139*Math.sin(i*Math.PI/7)} r="26" fill="url(#ball)"/>)}
 {race(203,166)}{race(113,78)}
 <path id="label" d="M-184 0A184 184 0 0 1 184 0" fill="none"/>
 <text fontSize="12" letterSpacing="3" fill="#41536a"><textPath href="#label" startOffset="22%">SPARELINK   /   PRECISION SERIES</textPath></text>
 </g></g>
 <g fill="none" stroke="#2563eb" strokeWidth="1.4"><path d="M434 136l67 -72h92M182 307l-66 64H18"/>{[[434,136],[182,307]].map(([x,y])=><g key={x}><circle cx={x} cy={y} r="10" fill="white" opacity=".6"/><circle cx={x} cy={y} r="4" fill="#2563eb"/></g>)}</g>
 <g fill="#1e56ba" fontFamily="monospace" fontSize="11" letterSpacing="1"><text x="501" y="55">OUTER RACE</text><text x="18" y="362">INNER RACE</text><text x="27" y="265" transform="rotate(-90 27 265)">Ø D</text></g>
 </svg>
}
