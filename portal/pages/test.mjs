import {readFileSync} from 'node:fs'
import vm from 'node:vm'
import assert from 'node:assert/strict'
const read=s=>readFileSync(new URL(s,import.meta.url),'utf8')
const id='91beb300-3dd3-43eb-a8ea-68e020e040ae'
for(const search of ['','?page=empresa','?page=microapps','?page=microapps&app='+id,'?page=microapps&app=bad','?page=contacto','?page=contacto&tipo=sistema','?page=admin']){
 for(const ready of [true,false]){
  const el={}
  const ctx=vm.createContext({URL,AbortSignal,URLSearchParams,location:{search},document:{querySelector:s=>el[s]??={},querySelectorAll:()=>[]},
    fetch:async(url,opts)=>{
      assert.match(url,/^https:\/\/mock.supabase.co\/rest\/v1\/teseracto_apps/)
      assert.equal(opts.method,undefined)
      assert.doesNotMatch(url,/download_url/)
      return {ok:true,json:async()=>[{id,status:'Publicada',name:'Prueba',description:'<script>',images:[],features:['Detalle']},{status:'Borrador',name:'Privado'}]}
    }})
  ctx.window=ctx
  ctx.catalogConfig=ready?{url:'https://mock.supabase.co',key:'sb_publishable_mock'}:{}
  vm.runInContext(read('supabase.js'),ctx)
  await vm.runInContext(read('../public/app.js'),ctx)
  const html=el.main.innerHTML+(el['#list']?.innerHTML||'')
  assert.doesNotMatch(html,/Contraseña|Administración|Privado|<script>/)
  if(search==='?page=microapps'){
    assert.match(html,/Ver app/)
    assert.ok(html.includes('app='+id))
    assert.doesNotMatch(html,/Detalle|<video|Acerca de esta app|Descargar/)
  }else if(search.endsWith(id)){
    assert.match(html,/Volver al catálogo/)
    assert.match(html,ready?/Detalle/:/Acerca de esta app/)
    assert.doesNotMatch(html,/Ver app/)
  }else if(search.endsWith('app=bad'))assert.match(html,/no está disponible/)
  else if(search.startsWith('?page=contacto')){
    assert.match(html,/Continuar a WhatsApp/)
    ctx.FormData=()=>[]
    vm.runInContext("FormData=class {constructor(){return Object.entries({nombre:'Luz',negocio:'Pan',tipo:'Asesoría',reto:'Cotizar',horario:'lunes'})}};location.assign=x=>location.test=x",ctx)
    el.form.onsubmit({preventDefault(){}})
    assert.match(decodeURIComponent(ctx.location.test),/593958806224.*Cotizar.*lunes/s)
  }else assert.match(html,/<h1>/)
 }
}
console.log('OK: empresa, inicio, catálogo local y remoto simulado, contacto y WhatsApp.')
{
 const ctx=vm.createContext({URL,URLSearchParams,location:{search:''},document:{querySelector:()=>({}),querySelectorAll:()=>[]}})
 vm.runInContext(read('../public/app.js'),ctx)
 const app={name:'Mi Billetera Virtual',status:'Publicada',features:[],download_url:'https://example.org/app',video_url:'https://example.org/video.mp4'}
 assert.doesNotMatch(ctx.product(app),/Descargar|example.org\/app/)
 assert.match(ctx.product(app),/controlslist="nodownload/)
 assert.doesNotMatch(ctx.product({...app,images:['https://example.org/shot.webp']}),/<a href=/)
 assert.match(ctx.product(app),/<video controls/)
 for(const download_url of [null,'','javascript:alert(1)','http://example.org','no válido'])assert.doesNotMatch(ctx.product({...app,download_url}),/Descargar/)
 assert.doesNotMatch(ctx.product({...app,status:'Próximamente'}),/Descargar/)
}
