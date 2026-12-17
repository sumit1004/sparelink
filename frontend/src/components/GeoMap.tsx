import {useEffect,useRef} from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import {Empty,useMe} from '../ui'

export default function GeoMap({points}:any){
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
