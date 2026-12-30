const $=s=>document.querySelector(s)
const main=$('main')
const params=new URLSearchParams(location.search)
const page=params.get('page')||''
const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')
$('.menu').onclick=()=>$('.menu').setAttribute('aria-expanded',String($('#nav').classList.toggle('open')))
for(const a of document.querySelectorAll('#nav a:not(.btn)')){
  if((new URL(a.href).searchParams.get('page')||'')===page)a.setAttribute('aria-current','page')
}
const action=(url,label,alt=false)=>`<a class="btn ${alt?'alt':''}" href="${esc(url)}">${label} <span>→</span></a>`
const free=action('?page=contacto&tipo=reunion','Agendar asesoría gratuita')
const quote=action('?page=contacto&tipo=sistema','Cotizar un sistema',true)
const intro=(tag,title,text)=>`<div class="kicker">${tag}</div><h1>${title}</h1><p>${text}</p>`
const items=[
 ['Sistemas a medida','Conectamos pedidos, inventario y ventas en un sistema adaptado a tu forma de trabajar.','?page=contacto&tipo=sistema','Solicitar cotización'],
 ['Microapps','Aplicaciones para resolver tareas concretas, como llevar el control de tus gastos desde el celular.','?page=microapps','Explorar microapps'],
 ['Asesoría tecnológica','Revisamos los equipos y programas que utilizas y te ayudamos a decidir qué conservar, mejorar o incorporar.','?page=contacto&tipo=reunion','Solicitar reunión']
]
const serviceIcons=[
  '<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M12 17v4m-4 0h8M9 8l-2 2.5L9 13m6-5 2 2.5-2 2.5"/>',
  '<rect x="5.5" y="2" width="13" height="20" rx="3"/><path d="M10 5h4m-3 14h2"/>',
  '<path d="M20 13a3 3 0 0 1-3 3h-6l-6 5v-5a3 3 0 0 1-2-3V6a3 3 0 0 1 3-3h11a3 3 0 0 1 3 3Z"/><path d="M7 8h9m-9 4h5"/>'
]
const services=`<section class="services"><div class="kicker">Servicios</div><h2>¿Qué necesita tu negocio?</h2><div class="cards">
${items.map(([n,d,url,label],i)=>`<a class="card" href="${esc(url)}"><div class="tile"><svg viewBox="0 0 24 24" width="29" height="29" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${serviceIcons[i]}</svg></div><h3>${n}</h3><p>${d}</p><strong>${label} →</strong></a>`).join('')}</div></section>`
function home(){
  main.innerHTML=`<section class="hero"><div>${intro('Teseracto Engine · Quito, Ecuador','Tecnología para<br><em>tu negocio.</em>','Desarrollamos sistemas a medida y microapps. En una reunión gratuita te ayudamos a elegir el software y los equipos que necesitas.')}
  <div class="actions">${free}${action('?page=microapps','Ver microapps',true)}</div></div>
  <div class="symbol"><img src="${$('.brand img').src}" alt="Teseracto Engine"></div></section>${services}`
}
function company(){
  main.innerHTML=`<section class="page">${intro('Nuestra empresa','Teseracto <em>Engine</em>','Somos una empresa de desarrollo de software y asesoría tecnológica en Quito, Ecuador. Trabajamos con emprendedores y empresas que quieren organizar sus procesos.')}
  <div class="company-grid"><div><div class="process"><h2>Cómo trabajamos contigo</h2><p>En la primera reunión nos cuentas qué vendes, cómo atiendes a tus clientes y qué tareas te quitan más tiempo.</p><p>Revisamos alternativas de hardware y software. Si una herramienta existente resuelve el problema, te explicamos cómo aprovecharla. Si necesitas un sistema propio, definimos sus funciones y preparamos una cotización.</p></div>
  <div class="actions">${free}${quote}</div></div>
  <section class="references" aria-labelledby="ref-title">
    <h2 id="ref-title">Empresas con las que trabajamos</h2>
    <div class="ref-logos">
    <figure><img src="${($('.brand img').src||'').replace('logo.webp','imperio.webp')}" alt="" width="180" height="180"><figcaption>Imperio Import R y C</figcaption></figure>
    <figure><img src="${($('.brand img').src||'').replace('logo.webp','encarguito.webp')}" alt="" width="180" height="180"><figcaption>Su Encarguito</figcaption></figure>
    </div>
  </section></div></section>${services}`
}
function https(value){
  try{
    const u=new URL(value)
    if(u.protocol==='https:'&&!u.username&&!u.password)return esc(u.href)
  }catch{}
  return ''
}
function product(a){
  const images=(a.images||[]).map(https).filter(Boolean).slice(0,8)
  const name=esc(a.name), video=https(a.video_url), icon=https(a.icon_url)
  const metadata=['Teseracto Engine',a.category,a.price,a.version?'Versión '+a.version:''].filter(Boolean).map(esc).join(' · ')
  const preview=video?`<div class="demo film"><video controls controlslist="nodownload noremoteplayback nofullscreen" disablepictureinpicture playsinline muted loop preload="metadata" src="${video}" aria-label="Video de ${name}"></video></div>`:''
  const shots=images.map((src,i)=>`<div class="demo"><img draggable="false" loading="lazy" src="${src}" alt="${name}, vista ${i+1}"></div>`).join('')
  return `<article class="listing">
    <div class="apphead"><img draggable="false" class="appicon" src="${icon||$('.brand img').src}" alt="">
    <div><span class="badge">${esc(a.status)}</span><h1>${name}</h1><small>${metadata}</small></div></div>
    ${preview||shots?`<div class="previews" role="region" aria-label="Vistas de ${name}">${preview}${shots}</div>`:''}
    <div class="appinfo"><div><h3>Acerca de esta app</h3><p>${esc(a.description)}</p></div>
    <div><h3>Funciones</h3><ul>${a.features.map(f=>`<li>${esc(f)}</li>`).join('')}</ul></div></div></article>`
}
function appCard(a){
  const icon=https(a.icon_url)||$('.brand img').src
  return `<article class="appcard">
    <img draggable="false" class="appicon" src="${icon}" alt="">
    <div><span class="badge">${esc(a.status)}</span><h2>${esc(a.name)}</h2><small>${esc(a.category)}</small></div>
    <a class="btn" href="?page=microapps&amp;app=${encodeURIComponent(a.id)}" aria-label="Ver app ${esc(a.name)}">Ver app</a>
  </article>`
}
async function catalog(){
  const id=params.get('app')
  // Solo disuasión visual. No interceptar teclas ni bloquear enlaces o texto.
  main.oncontextmenu=main.ondragstart=event=>{
    if(event.target.closest('.demo,.appicon'))event.preventDefault()
  }
  const heading=id?'<a class="textlink" href="?page=microapps">← Volver al catálogo</a>':intro('Catálogo','Microapps','Explora las aplicaciones de Teseracto Engine.')
  document.title='Microapps · Teseracto Engine'
  main.innerHTML=`<section class="page">${heading}<div id="list" aria-live="polite">Cargando…</div></section>`
  const list=$('#list')
  try{
    const apps=await getApps(id)
    if(id){
      const app=apps.find(a=>a.id===id)
      if(app)document.title=app.name+' · Teseracto Engine'
      list.innerHTML=app?product(app):'<p>Esta aplicación no está disponible.</p>'
    }else{
      list.innerHTML=apps.length?`<div class="appgrid">${apps.map(appCard).join('')}</div>`:'<p>Pronto compartiremos novedades.</p>'
    }
  }catch{ list.innerHTML='<p>No se pudo consultar el catálogo. <a href="?page=microapps">Volver a intentar</a></p>' }
}
function contact(){
  const system=params.get('tipo')==='sistema'
  main.innerHTML=`<section class="page contact"><div>${intro('Contacto','Hablemos de <em>tu proyecto.</em>','Cuéntanos cómo funciona tu emprendimiento. En la primera reunión gratuita revisamos qué sistema, programa o equipo podría ayudarte y por dónde empezar.')}
    <h3>Matriz Quito</h3><a class="textlink" href="https://wa.me/593958806224">WhatsApp · 095 880 6224</a>
    <p><a href="#matriz">Ver ubicación de la matriz ↓</a></p></div>
    <form><h2>Solicita una reunión o cotización</h2>
    <label>Me interesa<select name="tipo"><option>Asesoría gratuita</option><option ${system?'selected':''}>Cotización de un sistema a medida</option></select></label>
    <label>Tu nombre<input name="nombre" autocomplete="name" required maxlength="80" pattern=".*\\S.*"></label>
    <label>¿A qué se dedica tu negocio?<input name="negocio" required maxlength="130" pattern=".*\\S.*"></label>
    <label>¿Qué te gustaría resolver?<textarea name="reto" required maxlength="700"></textarea></label>
    <label>Horario preferido en Ecuador (opcional)<input name="horario" maxlength="90" placeholder="Por ejemplo, viernes a las 15:00"></label>
    <small>Se abrirá WhatsApp con tu mensaje. Envíalo para que podamos confirmar la fecha y la hora. Este formulario no guarda tus datos.</small>
    <button class="btn" type="submit">Continuar a WhatsApp →</button><output role="alert"></output></form></section>`
  $('form').onsubmit=e=>{
    e.preventDefault()
    const f=Object.fromEntries(new FormData(e.target))
    if(!f.reto.trim()){ $('output').textContent='Describe brevemente lo que necesitas.';return }
    const msg=['Hola, Teseracto Engine. Soy '+f.nombre.trim()+'.','Solicitud: '+f.tipo,'Mi negocio: '+f.negocio.trim(),'Necesito: '+f.reto.trim(),f.horario.trim()?'Horario preferido: '+f.horario.trim():''].filter(Boolean).join('\n')
    location.assign('https://wa.me/593958806224?text='+encodeURIComponent(msg))
  }
}
if(page==='microapps')catalog()
else if(page==='empresa')company()
else if(page==='contacto')contact()
else home()
