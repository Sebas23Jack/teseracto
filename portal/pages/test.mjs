import {readFileSync} from 'node:fs'
import vm from 'node:vm'
import assert from 'node:assert/strict'
const read=s=>readFileSync(new URL(s,import.meta.url),'utf8')
for(const search of ['','?page=empresa','?page=microapps','?page=contacto','?page=contacto&tipo=sistema','?page=admin']){
 for(const ready of [true,false]){
  const el={}
  const ctx=vm.createContext({URL,AbortSignal,URLSearchParams,location:{search},document:{querySelector:s=>el[s]??={},querySelectorAll:()=>[]},
    fetch:async(url,opts)=>{
      assert.match(url,/^https:\/\/mock.supabase.co\/rest\/v1\/teseracto_apps/)
      assert.equal(opts.method,undefined)
      return {ok:true,json:async()=>[{status:'Publicada',name:'Prueba',description:'<script>',images:[],features:['Detalle']},{status:'Borrador',name:'Privado'}]}
    }})
  ctx.window=ctx
  ctx.catalogConfig=ready?{url:'https://mock.supabase.co',key:'sb_publishable_mock'}:{}
  vm.runInContext(read('supabase.js'),ctx)
  await vm.runInContext(read('../public/app.js'),ctx)
  const html=el.main.innerHTML+(el['#list']?.innerHTML||'')
  assert.doesNotMatch(html,/Contraseña|Administración|Privado|<script>/)
  if(search==='?page=microapps')assert.match(html,ready?/Detalle/:/Próximamente.*Finanzas personales/s)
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
