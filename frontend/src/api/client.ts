import {QueryClient,useQuery} from '@tanstack/react-query'
import {createContext,useContext} from 'react'
export const cache=new QueryClient({defaultOptions:{queries:{retry:false,staleTime:12000}}})
export const prefix='/api/v1'
export const Session=createContext<any>(null)
export const useMe=()=>useContext(Session)
export const toast=(message:string)=>window.dispatchEvent(new CustomEvent('toast',{detail:message}))
export async function call(path:string,body?:any){
 const me:any=cache.getQueryData(['/users/me'])
 const file=body instanceof FormData
 const r=await fetch(prefix+path,{method:body===undefined?'GET':'POST',headers:{...(file?{}:{'Content-Type':'application/json'}),'X-CSRF':me?.csrf||'','X-Workspace':String(me?.workspace||'')},body:file?body:JSON.stringify(body)})
 const value=await r.json().catch(()=>null)
 if(!r.ok){
   if(r.status===401&&me)cache.setQueryData(['/users/me'],null)
   throw Object.assign(new Error(typeof value?.detail==='string'?value.detail:'Service unavailable. Please try again.'),{status:r.status})
 }
 return value
}
export function useData(path:string,enabled=true){
 return useQuery<any>({queryKey:[path],queryFn:()=>call(path),enabled})
}
export function signedIn(me:any){
 cache.cancelQueries()
 cache.removeQueries({predicate:q=>q.queryKey[0]!=='/users/me'})
 cache.setQueryData(['/users/me'],me)
}
export async function act(path:string,body:any={},question?:string){
 if(question&&!confirm(question))return
 try{
  const result=await call(path,body)
  toast(result?.message||'Saved')
  await cache.invalidateQueries()
  return result??true
 }catch(e:any){toast(e.message)}
}
