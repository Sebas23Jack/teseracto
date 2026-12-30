const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const path=require('node:path')
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM || undefined,args:['--no-sandbox']})
 try{
 const page=await browser.newPage()
 const id='91beb300-3dd3-43eb-a8ea-68e020e040ae'
 const root=path.resolve(__dirname,'../..')
 const base='https://rbphdbgzqkozffanziuf.supabase.co/'
 await page.route('https://local.test/**',r=>r.fulfill({path:path.join(root,new URL(r.request().url()).pathname)}))
 await page.route(base+'**',r=>{
   if(!r.request().url().includes('functions/v1/catalogo'))return r.abort()
   return r.fulfill({headers:{'Access-Control-Allow-Origin':'*'},json:[{id,name:'Mi Billetera Virtual',category:'Finanzas personales',status:'Próximamente',icon_url:base+'icon',video_url:base+'video',images:[1,2,3,4].map(i=>base+i),description:'Con Mi Billetera Virtual puedes registrar cada gasto, saber cuánto dinero te queda y seguir el avance de tus metas de ahorro.',features:['Registra ingresos y gastos por categoría','Consulta el saldo de cada cuenta','Revisa tu historial de movimientos','Crea metas de ahorro y registra tus aportes']}]})
 })
 await page.goto('https://local.test/index.html?page=microapps&app='+id)
 await page.waitForSelector('.listing',{timeout:4000})
 for(const width of [320,360,390,540,600,640,768,900,941,1024,1280,1556]){
   await page.setViewportSize({width,height:850})
   const result=await page.evaluate(()=>{
     const rect=s=>document.querySelector(s).getBoundingClientRect()
     const head=rect('.apphead'),media=rect('.previews'),info=rect('.appinfo')
     return {ordered:head.bottom<=media.top&&media.bottom<=info.top,fit:document.documentElement.scrollWidth<=innerWidth&&document.querySelector('.previews').scrollWidth<=media.width+1,items:[...document.querySelectorAll('.demo')].map(el=>el.getBoundingClientRect()).filter(r=>r.left>=0&&r.right<=innerWidth&&r.width>90&&r.height>150).length,title:rect('.apphead h1').height,rows:document.querySelector('.listing').children.length}
   })
   console.log(width,result)
   assert.ok(result.ordered&&result.fit&&result.items===5&&result.rows===3&&result.title<80)
 }
 }finally{await browser.close()}
})()
