// Vista local del sitio estático. Sin API de escritura ni inicio de sesión.
import {createServer} from 'node:http'
import {readFileSync} from 'node:fs'
const routes=new Map([
  ['/',['../index.html','text/html']],
  ['/portal/public/app.js',['public/app.js','text/javascript']],
  ['/portal/public/site.css',['public/site.css','text/css']],
  ['/portal/public/logo.webp',['public/logo.webp','image/webp']],
  ['/portal/pages/config.js',['pages/config.js','text/javascript']],
  ['/portal/pages/supabase.js',['pages/supabase.js','text/javascript']]
])
createServer((req,res)=>{
  const item=routes.get(req.url.split('?')[0])
  if(!item||req.method!=='GET'){res.writeHead(404);res.end();return}
  res.writeHead(200,{'Content-Type':item[1]})
  res.end(readFileSync(new URL(item[0],import.meta.url)))
}).listen(Number(process.env.PORT||8080),process.env.HOST||'127.0.0.1')
