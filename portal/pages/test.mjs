import {readFileSync} from 'node:fs'
import vm from 'node:vm'
import assert from 'node:assert/strict'
const read=s=>readFileSync(new URL(s,import.meta.url),'utf8')
for(const ready of [false,true]){
 for(const search of ['','?page=microapps','?page=microapps&id=demo','?page=admin']){
  const el={}
  const ctx=vm.createContext({File,URLSearchParams,location:{search},document:{querySelector:s=>el[s]??={},querySelectorAll:()=>[]},
    fetch:async url=>{
      assert.match(url,/^https:\/\/mock.supabase.co\/rest\/v1\/teseracto_apps/)
      return {ok:true,text:async()=>JSON.stringify([{id:'demo',status:'Publicada',name:'Prueba',description:'Una ficha',images:[],features:['Detalle']}])}
    }})
  ctx.window=ctx
  vm.runInContext(read('config.js'),ctx)
  if(ready)ctx.catalogConfig={url:'https://mock.supabase.co',key:'sb_publishable_mock'}
  vm.runInContext(read('supabase.js'),ctx)
  await vm.runInContext(read('../public/app.js'),ctx)
  const html=el.main.innerHTML+(el['#latest']?.innerHTML||'')
  assert.doesNotMatch(html,/No se pudo cargar|src="\//)
  if(search.includes('admin'))assert.match(html,ready?/type="email"/:/no está habilitado/)
  else if(ready)assert.match(html,search.includes('id=')?/Detalle/:/page=microapps&amp;id=demo/)
  else assert.match(html,/Pronto|Ficha no disponible/)
 }
}
console.log('OK: rutas de Pages con y sin configuración. API simulada.')
