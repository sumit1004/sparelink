import {defineConfig} from 'vite'
import {createServer} from 'node:http'
import react from '@vitejs/plugin-react'
// Windows may resolve localhost exclusively to ::1. Keep one cookie origin
// and redirect IPv4 browser navigations without binding to the LAN.
const loopbackAlias={
 name:'sparelink-loopback-alias',
 configureServer({httpServer,config}){
  if(!httpServer||config.server.host!=='localhost')return
  httpServer.once('listening',()=>{
   const bound=httpServer.address()
   if(bound?.address!=='::1'||bound.port!==5173)return
   const alias=createServer((req,res)=>{
    if(!['GET','HEAD'].includes(req.method)){
     res.writeHead(405).end('Use http://localhost:5173 for writes.')
     return
    }
    const path=req.url.startsWith('/')?req.url:'/'
    res.writeHead(307,{Location:'http://localhost:5173'+path,'Cache-Control':'no-store'}).end()
   })
   alias.on('error',e=>config.logger.warn('IPv4 loopback alias unavailable: '+e.code))
   alias.listen(bound.port,'127.0.0.1')
   httpServer.once('close',()=>alias.close())
  })
 }
}
export default defineConfig({plugins:[react(),loopbackAlias],server:{host:'localhost',strictPort:true,proxy:{'/api':process.env.SPARELINK_API||'http://127.0.0.1:8000'}}})
