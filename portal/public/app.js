const $=s=>document.querySelector(s)
const cloud=globalThis.catalogApi
const params=new URLSearchParams(location.search)
const page=params.get('page')
const path=cloud?(page==='admin'?'/admin':page==='microapps'?'/microapps/'+(params.get('id')||''):'/'):location.pathname
const main=$('main')
const logo=cloud?'./portal/public/logo.webp':'/logo.webp'
function route(target){
  if(!cloud)return target
  const [,name,id]=target.split('/')
  return name?'?page='+name+(id?'&amp;id='+encodeURIComponent(id):''):'./'
}
function photo(name){
  return cloud?'src="'+logo+'" data-photo="'+esc(name)+'"':'src="/files/'+esc(name)+'"'
}
const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')
const menu=$('.menu')
menu.onclick=()=>menu.setAttribute('aria-expanded',String($('#nav').classList.toggle('open')))
for(const a of document.querySelectorAll('nav a'))if(!a.hash && (cloud?(a.search?path.startsWith('/microapps'):path==='/'):(a.pathname===path||path.startsWith(a.pathname+'/'))))a.setAttribute('aria-current','page')
async function api(url,data){
  if(cloud)return cloud.call(url,data)
  const raw=data instanceof File
  const r=await fetch('/api/'+url,data?{method:'POST',headers:raw?{}:{'Content-Type':'application/json'},body:raw?data:JSON.stringify(data)}:{})
  const result=await r.json()
  if(!r.ok)throw Object.assign(Error(result.error),{status:r.status})
  return result
}
const arrow='<span aria-hidden="true">→</span>'
const button=(url,title,outline=false)=>`<a class="btn ${outline?'alt':''}" href="${esc(url)}">${title} ${arrow}</a>`
const intro=(tag,title,txt)=>`<div class="kicker">${tag}</div><h1>${title}</h1><p>${txt}</p>`
function cards(apps){
  if(!apps.length)return '<p>Pronto publicaremos aquí las primeras fichas de nuestras microapps.</p>'
  return '<div class="cards">'+apps.map(a=>`
    <a class="card" href="${route('/microapps/'+a.id)}">
      <div class="cover"><img loading="lazy" ${a.images.length?photo(a.images[0]):'src="'+logo+'"'} alt=""></div>
      <strong class="badge">${a.status}</strong>
      <h3>${esc(a.name)}</h3>
      <p>${esc(a.description)}</p>
      <strong>Ver ficha ${arrow}</strong>
    </a>`).join('')+'</div>'
}
async function home(){
  main.innerHTML=`<section class="hero"><div>
    ${intro('Teseracto Engine','Microapps para<br><em>tu negocio.</em>','Desarrollamos aplicaciones para emprendedores. Explora qué hace cada una, cómo se usa y cuáles están disponibles.')}
    <div class="actions">${button(route('/microapps'),'Explorar microapps')}</div>
    </div><div class="symbol"><img src="${logo}" alt="Teseracto Engine"></div>
    </section><section class="services"><div class="kicker">Catálogo</div>
    <h2>Nuestras aplicaciones</h2><div id="latest"></div></section>`
  const list=await api('apps')
  $('#latest').innerHTML=cards(list.slice(0,3))
}
async function catalog(){
  const list=await api('apps'), slug=path.split('/')[2]
  if(!slug){
    main.innerHTML=`<section class="page">${intro('Catálogo','Microapps','Abre una ficha para consultar sus funciones y capturas.')} ${cards(list)}</section>`
    return
  }
  const a=list.find(app=>app.id===slug)
  const back=`<a href="${route('/microapps')}">← Todas las microapps</a>`
  if(!a){main.innerHTML=`<section class="page">${back}<h1>Ficha no disponible</h1></section>`;return}
  document.title=a.name+' · Teseracto Engine'
  const gallery=a.images.length?`<div class="gallery">${a.images.map((img,i)=>`<a class="capture" href="${cloud?logo:'/files/'+img}" target="_blank" rel="noopener"><img ${photo(img)} alt="${esc(a.name)}, captura ${i+1}"></a>`).join('')}</div>`:`<div class="cover"><img src="${logo}" alt="Teseracto Engine"></div>`
  main.innerHTML=`<section class="page">${back}<article class="product">${gallery}<div>
    <strong class="badge">${a.status}</strong><h1>${esc(a.name)}</h1>
    <b>${[esc(a.price),a.version?'Versión '+esc(a.version):''].filter(Boolean).join(' · ')}</b>
    <p>${esc(a.description)}</p><h3>Funciones</h3>
    <ul>${a.features.map(f=>`<li>${esc(f)}</li>`).join('')}</ul></div></article></section>`
}
function handle(form,fn){
  form.onsubmit=async ev=>{
    ev.preventDefault()
    const submit=form.querySelector('[type=submit]'),msg=form.querySelector('output')
    submit.disabled=true
    msg.textContent='Procesando…'
    try{await fn(Object.fromEntries(new FormData(form)))}
    catch(e){msg.textContent=e.message}
    finally{submit.disabled=false}
  }
}
const submit=t=>`<button class="btn" type="submit">${t} ${arrow}</button><output role="status"></output>`
function login(){
  if(cloud&&!cloud.ready){
    main.innerHTML='<section class="page"><h1>Administración</h1><p>El panel todavía no está habilitado.</p><a href="./">Volver al inicio</a></section>'
    return
  }
  main.innerHTML=`<form class="login"><h2>Administración</h2>${cloud?'<label>Correo<input type="email" name="email" required autocomplete="username"></label>':''}<label>Contraseña<input type="password" name="password" required autocomplete="current-password"></label>${submit('Ingresar')}</form>`
  handle($('form'),async b=>{await api('login',b);await admin()})
}
function edit(a={images:[],features:[]}){
  main.innerHTML=`<form class="editor"><a href="${route('/admin')}">← Volver al panel</a><h2>${a.id?'Editar ficha':'Nueva microapp'}</h2>
  <label>Nombre<input name="name" required minlength="2" maxlength="80" value="${esc(a.name)}"></label>
  <label>Descripción<textarea name="description" required minlength="5" maxlength="1800">${esc(a.description)}</textarea></label>
  <label>Funciones (una por línea)<textarea required name="features" maxlength="2400">${esc(a.features.join('\n'))}</textarea></label>
  <label>Precio y período<input name="price" maxlength="40" value="${esc(a.price)}"></label>
  <label>Versión<input name="version" maxlength="32" value="${esc(a.version)}"></label>
  <label>Estado<select name="status">${['Borrador','Próximamente','Publicada'].map(t=>`<option ${a.status===t?'selected':''}>${t}</option>`).join('')}</select></label>
  <label>Agregar imágenes (hasta 8 de 5 MB cada una)<input type="file" id="photos" accept="image/jpeg,image/png,image/webp" multiple></label>
  <div class="actions">${a.images.map(f=>`<label><img width="90" ${photo(f)} alt="Miniatura"><span><input type="checkbox" checked value="${f}"> Conservar</span></label>`).join('')}</div>
  ${submit('Guardar ficha')}</form>`
  cloud?.hydrate()
  if(cloud)$('.editor a').onclick=e=>{e.preventDefault();admin().catch(()=>login())}
  scrollTo(0,0)
  handle($('form'),async b=>{
    const images=Array.from(document.querySelectorAll('.actions input:checked'),x=>x.value)
    const files=Array.from($('#photos').files)
    if(files.length+images.length>8)throw Error('Máximo 8 imágenes.')
    for(const f of files){
      const ext={'image/jpeg':'jpg','image/png':'png','image/webp':'webp'}[f.type]
      if(!ext||f.size>5*1024*1024)throw Error('Usa JPG, PNG o WebP de hasta 5 MB.')
      images.push((await api('upload/'+ext,f)).name)
    }
    await api('save',{...b,id:a.id,images})
    if(cloud)await admin()
    else location.assign('/admin')
  })
}
async function admin(){
  let data
  try{data=await api('admin')}catch(e){if(e.status===401)return login();throw e}
  main.innerHTML=`<section class="page"><div class="bar"><h2>Administración</h2><button data-act="logout">Cerrar sesión</button></div>
  <div class="bar"><h3>Microapps</h3><button class="btn" data-act="new">+ Nueva microapp</button></div>
  ${data.apps.map(a=>`<div class="row"><b>${esc(a.name)} · ${a.status}</b><div><button data-act="edit" data-id="${a.id}">Editar</button> <button data-act="delete" data-id="${a.id}">Eliminar</button></div></div>`).join('')||'<p>Crea tu primera ficha para comenzar.</p>'}</section>`
  main.onclick=async e=>{
    const {act,id}=e.target.dataset
    if(!act)return
    if(act==='edit'||act==='new')return edit(data.apps.find(a=>a.id===id))
    if(['delete','erase'].includes(act)&&!confirm('¿Eliminar definitivamente este registro?'))return
    try{await api(act,{id});await admin()}catch(err){alert(err.message)}
  }
}
async function start(){
  if(path==='/')return home()
  if(path.startsWith('/microapps'))return catalog()
  if(path==='/admin')return admin()
}
start().then(()=>cloud?.hydrate()).catch(()=>main.innerHTML='<p>No se pudo cargar la página. <a href="">Reintentar</a></p>')
