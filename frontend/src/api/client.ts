import {QueryClient,useQuery} from '@tanstack/react-query'
import {createContext,useContext} from 'react'
export const cache=new QueryClient({defaultOptions:{queries:{retry:false,staleTime:12000}}})
export const prefix='/api/v1'
export const Session=createContext<any>(null)
export const useMe=()=>useContext(Session)
export const toast=(message:string)=>window.dispatchEvent(new CustomEvent('toast',{detail:message}))
export async function call(path:string,body?:any,signal?:AbortSignal){
 const me:any=cache.getQueryData(['/users/me'])
 const file=body instanceof FormData
 const r=await fetch(prefix+path,{signal,credentials:'same-origin',method:body===undefined?'GET':'POST',headers:{...(file?{}:{'Content-Type':'application/json'}),'X-CSRF':me?.csrf||'','X-Workspace':String(me?.workspace||'')},body:file?body:JSON.stringify(body)})
 const value=await r.json().catch(()=>null)
 if(r.ok&&value===null&&!r.headers.get('content-type')?.includes('application/json'))throw Error('Invalid API response. Check the backend and proxy.')
 if(!r.ok){
   if(r.status===401&&path==='/users/me')return null
   if(r.status===401&&me&&!path.startsWith('/auth/')&&me.csrf===cache.getQueryData<any>(['/users/me'])?.csrf)signedIn(null)
   throw Object.assign(new Error(typeof value?.detail==='string'?value.detail:'Service unavailable. Please try again.'),{status:r.status})
 }
 return value
}
export function useData(path:string,enabled=true){
 return useQuery<any>({queryKey:[path],queryFn:({signal})=>call(path,undefined,signal),enabled})
}
export function useSession(enabled:boolean){
 const q=useQuery<any>({queryKey:['/users/me'],queryFn:({signal})=>call('/auth/session',undefined,signal),enabled,retry:false,refetchOnReconnect:true,staleTime:0})
 const state=q.isError?'connection-error':q.isPending?'initializing':q.data?'authenticated':'unauthenticated'
 return {q,state}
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
