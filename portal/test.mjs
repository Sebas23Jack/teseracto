import assert from 'node:assert/strict'
import {spawn,execFileSync} from 'node:child_process'
import {mkdtempSync,readFileSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {randomUUID} from 'node:crypto'
import {setTimeout as delay} from 'node:timers/promises'
import vm from 'node:vm'
const origin='http://127.0.0.1:4747'
const dir=mkdtempSync(tmpdir()+'/portal-')
const env={...process.env,DATA_DIR:dir,PORT:'4747',HOST:'127.0.0.1',ORIGIN:origin}
const password=randomUUID()
execFileSync(process.execPath,['server.mjs','password'],{env,input:password})
const proc=spawn(process.execPath,['server.mjs'],{env,stdio:'inherit'})
let cookie=''
const call=(path,data,source=origin)=>fetch(origin+path,{method:data?'POST':'GET',headers:{cookie,origin:source,'content-type':'application/json'},body:Buffer.isBuffer(data)?data:JSON.stringify(data)})
try{
  for(let i=0;i<50;i++){
    try{await call('/');break}catch{await delay(50)}
  }
  for(const pathname of ['/','/microapps','/cotizar','/asesoria','/contacto','/admin']){
    assert.equal((await call(pathname)).status,200)
    const el={}
    const document={querySelector:s=>el[s]??={},querySelectorAll:()=>[]}
    await vm.runInNewContext(readFileSync('public/app.js','utf8'),{document,location:{pathname},fetch:url=>call(url),File,URLSearchParams})
    assert.match(el.main.innerHTML,/<h[12]>/)
  }
  assert.equal((await call('/api/admin')).status,401)
  assert.equal((await call('/api/save',{})).status,401)
  assert.equal((await call('/api/login',{password},'https://example.org')).status,403)
  const info={name:'Prueba',phone:'0999999999',message:'Solicitud de prueba',date:'2037-09-08T16:00'}
  for(const kind of ['Asesoría','Cotización','Contacto'])assert.equal((await call('/api/leads',{...info,kind})).status,200)
  assert.equal((await call('/api/leads',{...info,kind:'Asesoría',date:'2000-01-01T00:00'})).status,400)
  const login=await call('/api/login',{password})
  cookie=login.headers.get('set-cookie').split(';')[0]
  assert.equal((await (await call('/api/admin')).json()).leads.length,3)
  const img=await (await call('/api/upload/webp',readFileSync('public/logo.webp'))).json()
  const app={name:'Prueba',features:'Función',description:'Testing',images:[img.name],status:'Publicada'}
  assert.equal((await call('/api/save',app)).status,400)
  assert.equal((await call('/api/upload/apk',Buffer.from('falso'))).status,400)
  app.link='https://example.org/app'
  assert.equal((await call('/api/save',app)).status,200)
  app.id=(await (await call('/api/apps')).json()).find(a=>a.name==='Prueba').id
  const auth=cookie
  cookie=''
  assert.equal((await call('/files/'+img.name)).status,200)
  cookie=auth
  assert.equal((await call('/api/save',{...app,status:'Borrador'})).status,200)
  await call('/api/logout',{})
  assert.equal((await call('/files/'+img.name)).status,404)
  assert.equal((await call('/api/admin')).status,401)
  console.log('OK: páginas, permisos, formularios, archivos, publicación y cierre de sesión.')
}finally{proc.kill();rmSync(dir,{recursive:true,force:true})}
