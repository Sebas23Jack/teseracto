import {createServer} from 'node:http'
import {DatabaseSync} from 'node:sqlite'
import {readFileSync, createReadStream, mkdirSync, writeFileSync, unlinkSync, statSync, openSync, closeSync, writeSync, existsSync} from 'node:fs'
import {randomBytes,scryptSync,timingSafeEqual,createHash} from 'node:crypto'
const {PORT='8080', ORIGIN='http://localhost:8080', DATA_DIR='data'} = process.env
const id = () => randomBytes(24).toString('hex')
const directory = DATA_DIR + '/files/'
mkdirSync(directory,{recursive:true})
const credentials = DATA_DIR + '/credentials'
if(process.argv[2]==='password'){
  const chunks=[]
  for await(const part of process.stdin) chunks.push(part)
  const password=Buffer.concat(chunks).toString().trim()
  if(password.length<14 || password.length>200) throw Error('Usa de 14 a 200 caracteres.')
  const salt=id()
  writeFileSync(credentials,salt+':'+scryptSync(password,salt,64).toString('hex'),{mode:0o600})
  console.log('Clave guardada. Reinicia el servicio.')
  process.exit()
}
const db=new DatabaseSync(DATA_DIR+'/portal.sqlite')
db.exec(`PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS apps(id TEXT PRIMARY KEY, detail TEXT, updated INTEGER);
CREATE TABLE IF NOT EXISTS files(name TEXT PRIMARY KEY, digest TEXT);`)
const save=db.prepare('INSERT OR REPLACE INTO apps VALUES(?,?,?)')
const apps=()=>db.prepare('SELECT * FROM apps ORDER BY updated DESC').all().map(row=>{
  const {name,description,features,status,price,version,images}=JSON.parse(row.detail)
  return {id:row.id,name,description,features,status,price,version,images}
})
const sessions=new Map(), limits=new Map()
setInterval(()=>{for(const m of [sessions,limits])for(const [k,v] of m)if(v.until<Date.now())m.delete(k)},60000).unref()
function check(ok,message='Datos incorrectos',code=400){
  if(!ok)throw Object.assign(Error(message),{codeHTTP:code})
}
function rate(key,max){
  let v=limits.get(key)
  if(!v||v.until<Date.now())limits.set(key,v={until:Date.now()+600000,n:0})
  check(++v.n<=max,'Demasiados intentos. Vuelve en 10 minutos.',429)
}
function field(s,min=0,max=120){
  const v=typeof s==='string'?s.trim():''
  check(v.length>=min && v.length<=max,'Revisa la longitud de los campos.')
  return v
}
const formats={jpg:'image/jpeg',png:'image/png',webp:'image/webp',css:'text/css',js:'text/javascript',html:'text/html',svg:'image/svg+xml'}
async function upload(req,ext){
  check(['png','jpg','webp'].includes(ext))
  const limit=5*1024*1024
  check(Number(req.headers['content-length'])<=limit,'Archivo demasiado grande.',413)
  const name=id()+'.'+ext,path=directory+name
  const digest=createHash('sha256')
  let size=0,head=Buffer.alloc(0)
  try{
    const fd=openSync(path,'wx')
    try{
      for await(const part of req){
        size+=part.length
        check(size<=limit,'Tamaño excedido',413)
        if(head.length<16)head=Buffer.concat([head,part.subarray(0,16)])
        digest.update(part)
        for(let n=0;n<part.length;)n+=writeSync(fd,part,n)
      }
    }finally{closeSync(fd)}
    const sig={jpg:'ffd8ff',png:'89504e470d0a1a0a',webp:'52494646'}
    check(head.toString('hex').startsWith(sig[ext])&&(ext!=='webp'||head.toString('ascii',8,12)==='WEBP'),'El archivo no coincide con el formato.')
    db.prepare('INSERT INTO files VALUES (?,?)').run(name,digest.digest('hex'))
    return {name}
  }catch(e){if(existsSync(path))unlinkSync(path);throw e}
}
function parseApp(b){
  const {images,status}=b
  check(['Borrador','Próximamente','Publicada'].includes(status))
  check(Array.isArray(images)&&images.length<=8,'Máximo 8 imágenes.')
  for(const file of images){
    check(typeof file==='string'&&/^[a-f0-9]{48}\.(png|jpg|webp)$/.test(file)&&existsSync(directory+file))
  }
  const features=field(b.features,1,2400).split('\n').map(x=>x.trim()).filter(Boolean)
  return {name:field(b.name,2,80),description:field(b.description,5,1800),price:field(b.price,0,40),version:field(b.version,0,32),features,images,status}
}
createServer(async(req,res)=>{
  const json=(data={ok:true})=>{res.setHeader('Content-Type','application/json');res.end(JSON.stringify(data))}
  res.setHeader('Cache-Control','no-store')
  res.setHeader('X-Content-Type-Options','nosniff')
  res.setHeader('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'")
  res.setHeader('Referrer-Policy','strict-origin-when-cross-origin')
  const token=req.headers.cookie?.match(/(?:^|; )teseracto=([a-f0-9]{48})(?:;|$)/)?.[1]
  const admin=sessions.get(token)?.until>Date.now()
  const ip=process.env.TRUST_CADDY==='1'?req.headers['x-forwarded-for']?.split(',').at(-1).trim()||req.socket.remoteAddress:req.socket.remoteAddress
  try{
    const path=req.url.split('?')[0]
    if(req.method==='GET'){
      if(path==='/api/apps')return json(apps().filter(x=>x.status!=='Borrador'))
      if(path==='/api/admin'){
        check(admin,'Inicia sesión',401)
        return json({apps:apps()})
      }
      let file
      if(/^\/files\/[a-f0-9]{48}\.(png|jpg|webp)$/.test(path)){
        const name=path.slice(7)
        check(admin||apps().some(x=>x.status!=='Borrador'&&x.images.includes(name)),'No disponible',404)
        file=directory+name
      }else if(['/app.js','/site.css','/logo.webp'].includes(path))file='public'+path
      else if(/^\/(microapps(\/[a-z0-9-]+)?|admin)?$/.test(path))file='public/index.html'
      check(file&&existsSync(file),'No encontrado',404)
      res.setHeader('Content-Type',formats[file.split('.').pop()])
      res.setHeader('Content-Length',statSync(file).size)
      return createReadStream(file).on('error',()=>res.destroy()).pipe(res)
    }
    check(req.method==='POST'&&req.headers.origin===ORIGIN,'Origen no permitido',403)
    if(path.startsWith('/api/upload/')){
      check(admin,'Inicia sesión',401)
      return json(await upload(req,path.split('/').pop()))
    }
    check(req.headers['content-type']==='application/json')
    let raw=''
    req.setEncoding('utf8')
    for await(const part of req){raw+=part;check(raw.length<20000)}
    let b
    try{b=JSON.parse(raw)}catch{check(false)}
    check(b&&typeof b==='object')
    if(path==='/api/login'){
      rate('login'+ip,8)
      check(existsSync(credentials),'Administrador pendiente de configuración.',503)
      const [salt,key]=readFileSync(credentials,'utf8').split(':')
      check(timingSafeEqual(scryptSync(field(b.password,1,200),salt,64),Buffer.from(key,'hex')),'Clave incorrecta',401)
      const t=id()
      sessions.set(t,{until:Date.now()+8*3600000})
      res.setHeader('Set-Cookie','teseracto='+t+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800'+(ORIGIN.startsWith('https:')?'; Secure':''))
      return json()
    }
    check(admin,'Inicia sesión',401)
    if(path==='/api/logout')sessions.delete(token)
    else if(path==='/api/save'){
      check(!b.id||apps().some(x=>x.id===b.id),'Ficha inexistente')
      save.run(b.id||id(),JSON.stringify(parseApp(b)),Date.now())
    }else if(path==='/api/delete')db.prepare('DELETE FROM apps WHERE id=?').run(b.id)
    else check(false,'No encontrado',404)
    json()
  }catch(e){
    if(!e.codeHTTP)console.error(e.message)
    res.statusCode=e.codeHTTP||500
    json({error:e.codeHTTP?e.message:'No se pudo completar la operación.'})
  }
}).listen(Number(PORT),process.env.HOST||'127.0.0.1')
