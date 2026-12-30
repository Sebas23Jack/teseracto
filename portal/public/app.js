const $=s=>document.querySelector(s)
const main=$('main'), path=location.pathname
const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')
const menu=$('.menu')
menu.onclick=()=>menu.setAttribute('aria-expanded',String($('#nav').classList.toggle('open')))
for(const a of document.querySelectorAll('nav a'))if(a.pathname===path||path.startsWith(a.pathname+'/'))a.setAttribute('aria-current','page')
async function api(url,data){
  const raw=data instanceof File
  const r=await fetch('/api/'+url,data?{method:'POST',headers:raw?{}:{'Content-Type':'application/json'},body:raw?data:JSON.stringify(data)}:{})
  const result=await r.json()
  if(!r.ok)throw Object.assign(Error(result.error),{status:r.status})
  return result
}
const icon=d=>`<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`
const grid=icon('M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z')
const code=icon('M7 6l-6 6 6 6M17 6l6 6-6 6M14 3l-4 18')
const chat=icon('M20 14a4 4 0 0 1-4 4H9l-6 4V7a4 4 0 0 1 4-4h9a4 4 0 0 1 4 4z M8 9h7M8 13h4')
const arrow='<span aria-hidden="true">→</span>'
const button=(url,title,outline=false)=>`<a class="btn ${outline?'alt':''}" href="${esc(url)}">${title} ${arrow}</a>`
const intro=(tag,title,txt)=>`<div class="kicker">${tag}</div><h1>${title}</h1><p>${txt}</p>`
function home(){
  const services=[
    [grid,'Microapps','Controla ventas, inventario y gastos desde tu celular.','/microapps','Ver catálogo'],
    [code,'Sistemas a medida','Conecta las tareas de tu equipo en una sola plataforma.','/cotizar','Cotizar sistema'],
    [chat,'Asesoría gratuita','Explícanos qué te quita tiempo y revisemos juntos cómo resolverlo.','/asesoria','Solicitar asesoría']
  ]
  main.innerHTML=`<section class="hero"><div>
  ${intro('Desarrollo de software','Software que<br>impulsa <em>tu negocio.</em>','Creamos microapps y sistemas a medida para que puedas vender, organizar tu negocio y ahorrar tiempo.')}
  <div class="actions">${button('/microapps','Explorar microapps')}<a class="btn alt" href="/cotizar">Cotizar un sistema</a></div></div>
  <img class="art" src="/cube.webp" alt="Cubo de vidrio azul de Teseracto rodeado de iconos de aplicaciones"></section>
  <section class="services"><div class="kicker">Nuestros servicios</div><h2>¿Qué necesitas hoy?</h2><div class="cards">
  ${services.map(([i,n,d,url,t])=>`<a class="card" href="${url}"><div class="tile">${i}</div><h3>${n}</h3><p>${d}</p><strong>${t} ${arrow}</strong></a>`).join('')}</div></section>
  <section class="band"><div><h2>Hablemos de tu proyecto</h2><p>Trabajamos desde Quito, Ecuador. Atendemos también en línea.</p></div>${button('/contacto','Contáctanos',true)}</section>`
}
const previews=`<div class="mock"><div class="phone"><small>RESUMEN DEL DÍA</small><h3>$128,50</h3><div class="chart"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div><b>Inventario</b><p>Café molido <b>12 uds.</b></p><p>Chocolate <b>8 uds.</b></p><p>Té verde <b>5 uds.</b></p></div><small>Vista ilustrativa</small></div>`
function gallery(app){
  if(!app.images.length)return app.id==='inventario'?previews:'<div class="mock"><img class="placeholder" src="/logo.webp" alt="Teseracto Engine"></div>'
  return `<div class="gallery">${app.images.map((img,i)=>`<a href="/files/${img}" target="_blank" rel="noopener"><img src="/files/${img}" alt="${esc(app.name)}, imagen ${i+1}"></a>`).join('')}</div>`
}
async function catalog(){
  const all=await api('apps'),slug=path.split('/')[2]
  const list=slug?all.filter(a=>a.id===slug):all
  main.innerHTML=`<section class="page">${slug?'<a href="/microapps">← Todas las microapps</a>':intro('Catálogo','Microapps','Herramientas para las tareas diarias de tu emprendimiento.')}
  ${list.map(a=>`<article class="product">${gallery(a)}<div><strong class="badge">${a.status}</strong>
  <h2><a href="/microapps/${a.id}">${esc(a.name)}</a></h2><b>${esc(a.price)} ${a.version?' · v'+esc(a.version):''}</b>
  <p>${esc(a.description)}</p><h3>Funciones</h3><ul>${a.features.map(f=>`<li>${esc(f)}</li>`).join('')}</ul>
  <div class="actions">${a.status==='Publicada'?(a.apk?button('/files/'+a.apk,'Descargar APK'):'')+(a.link?button(a.link,'Ir a la descarga',!!a.apk):''):button('/contacto?app='+a.id,'Me interesa')}</div>
  ${a.digest?`<details><summary>Verificar archivo · SHA-256</summary>${a.digest}</details>`:''}</div></article>`).join('')||'<p>No hay aplicaciones disponibles aquí.</p>'}</section>`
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
async function requestPage(kind){
  const consult=kind==='Asesoría', quote=kind==='Cotización'
  let text=''
  const selected=new URLSearchParams(location.search).get('app')
  if(selected){
    const a=(await api('apps')).find(a=>a.id===selected)
    if(a)text='Quiero recibir información sobre '+a.name+'.'
  }
  main.innerHTML=`<section class="page split"><div>
  ${intro('Teseracto Engine',consult?'Asesoría gratuita':quote?'Sistemas a medida':'Hablemos',consult?'Propón un día y una hora para tu reunión. Te contactaremos por WhatsApp para confirmar la disponibilidad.':quote?'Cuéntanos qué necesitas automatizar. Revisaremos el alcance contigo para preparar una cotización.':'Escríbenos por WhatsApp o déjanos un mensaje sobre tu negocio.')}
  <h3>Quito, Ecuador</h3><a class="textlink" href="https://wa.me/593958806224">WhatsApp · 095 880 6224 ↗</a>
  ${kind==='Contacto'?'<iframe loading="lazy" title="Zona de atención en Quito" src="https://www.google.com/maps?q=Quito%2C%20Ecuador&amp;z=11&amp;output=embed"></iframe>':''}</div>
  <form><h2>${consult?'Solicitar una cita':quote?'Solicitar cotización':'Enviar un mensaje'}</h2>
  <label>Nombre y apellido<input name="name" required minlength="2" maxlength="90" autocomplete="name"></label>
  <label>WhatsApp<input name="phone" type="tel" minlength="7" maxlength="24" autocomplete="tel" required></label>
  <label>Correo electrónico (opcional)<input name="email" type="email" maxlength="160" autocomplete="email"></label>
  ${consult?'<label>Fecha y hora preferidas · Quito<input type="datetime-local" required name="date"></label>':''}
  ${quote?'<label>Tipo de proyecto<select name="project"><option>Sistema completo de gestión</option><option>Aplicación móvil</option><option>Plataforma web</option><option>Otro desarrollo a medida</option></select></label><label>Presupuesto estimado en USD (opcional)<input name="budget" maxlength="120"></label>':''}
  <label>${quote?'¿Qué procesos debe cubrir el sistema?':consult?'¿Sobre qué necesitas asesoría?':'Mensaje'}<textarea required name="message" minlength="5" maxlength="2200">${esc(text)}</textarea></label>
  <small>Usaremos tus datos para responder a esta solicitud.</small>${submit(consult?'Solicitar asesoría':quote?'Pedir cotización':'Enviar mensaje')}</form></section>`
  const form=$('form')
  handle(form,async b=>{
    await api('leads',{kind,...b})
    form.innerHTML='<h2>Solicitud recibida</h2><p>'+(consult?'La cita está pendiente de confirmación por WhatsApp.':'Nos pondremos en contacto contigo por WhatsApp.')+'</p><a href="/">Volver al inicio</a>'
  })
}
function login(){
  main.innerHTML=`<form class="login"><h2>Administración</h2><label>Contraseña<input type="password" name="password" required autocomplete="current-password"></label>${submit('Ingresar')}</form>`
  handle($('form'),async b=>{await api('login',b);await admin()})
}
function edit(a={images:[],features:[]}){
  main.innerHTML=`<form class="editor"><a href="/admin">← Volver al panel</a><h2>${a.id?'Editar ficha':'Nueva microapp'}</h2>
  <label>Nombre<input name="name" required minlength="2" maxlength="80" value="${esc(a.name)}"></label>
  <label>Descripción<textarea name="description" required minlength="5" maxlength="1800">${esc(a.description)}</textarea></label>
  <label>Funciones (una por línea)<textarea required name="features" maxlength="2400">${esc(a.features.join('\n'))}</textarea></label>
  <label>Precio y período<input name="price" maxlength="40" value="${esc(a.price)}"></label>
  <label>Versión<input name="version" maxlength="32" value="${esc(a.version)}"></label>
  <label>Estado<select name="status">${['Borrador','Próximamente','Publicada'].map(t=>`<option ${a.status===t?'selected':''}>${t}</option>`).join('')}</select></label>
  <label>Enlace de descarga o Google Play<input type="url" name="link" value="${esc(a.link)}" placeholder="https://"></label>
  <label>Agregar imágenes (hasta 8 de 5 MB cada una)<input type="file" id="photos" accept="image/jpeg,image/png,image/webp" multiple></label>
  <div class="actions">${a.images.map(f=>`<label><img width="90" src="/files/${f}" alt="Miniatura"><span><input type="checkbox" checked value="${f}"> Conservar</span></label>`).join('')}</div>
  <label>APK firmado (máximo 150 MB)<input id="apk" type="file" accept=".apk"></label>
  ${a.apk?'<span><input id="remove" type="checkbox"> Retirar el APK actual</span>':''}
  <small>Los archivos de las fichas publicadas se pueden descargar sin registro. Solo sube versiones de producción propias.</small>
  ${submit('Guardar ficha')}</form>`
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
    const file=$('#apk').files[0]
    if(file?.size>150*1024*1024)throw Error('APK demasiado grande.')
    const apk=file?(await api('upload/apk',file)).name:($('#remove')?.checked?'':a.apk)
    await api('save',{...b,id:a.id,images,apk})
    location.assign('/admin')
  })
}
async function admin(){
  let data
  try{data=await api('admin')}catch(e){if(e.status===401)return login();throw e}
  main.innerHTML=`<section class="page"><div class="bar"><h2>Administración</h2><button data-act="logout">Cerrar sesión</button></div>
  <div class="bar"><h3>Microapps</h3><button class="btn" data-act="new">+ Nueva microapp</button></div>
  ${data.apps.map(a=>`<div class="row"><b>${esc(a.name)} · ${a.status}</b><div><button data-act="edit" data-id="${a.id}">Editar</button> <button data-act="delete" data-id="${a.id}">Eliminar</button></div></div>`).join('')}
  <h2>Solicitudes (${data.leads.filter(l=>!l.done).length} pendientes)</h2>
  ${data.leads.map(l=>`<article class="row"><div><strong>${l.kind} · ${l.done?'Atendida':'Pendiente'}</strong>
  <p>${new Date(l.created).toLocaleString('es-EC',{timeZone:'America/Guayaquil'})}</p>
  <b>${esc(l.name)} · ${esc(l.phone)} ${esc(l.email)}</b>
  <p>${esc(l.date.replace('T',' '))} ${esc(l.project)} ${esc(l.budget)}</p><p>${esc(l.message)}</p></div>
  <div><button data-act="done" data-id="${l.id}">${l.done?'Reabrir':'Marcar atendida'}</button> <button data-act="erase" data-id="${l.id}">Eliminar</button></div></article>`).join('')||'<p>Aún no hay solicitudes.</p>'}</section>`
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
  return requestPage({'/contacto':'Contacto','/asesoria':'Asesoría','/cotizar':'Cotización'}[path])
}
start().catch(()=>main.innerHTML='<p>No se pudo cargar la página. <a href="">Reintentar</a></p>')
