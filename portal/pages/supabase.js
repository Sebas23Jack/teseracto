// El cliente solo usa la clave publicable. Los permisos se aplican en PostgreSQL.
window.catalogApi = (() => {
  const {url,key}=window.catalogConfig
  const ready=/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(url)&&key.startsWith('sb_publishable_')
  let access='',expires=0
  const endpoint='/rest/v1/teseracto_apps'
  const files='/storage/v1/object/teseracto-catalogo/'
  const unauthorized=()=>Object.assign(Error('Ingresa con tu correo de administrador.'),{status:401})
  async function request(route,method='GET',body,auth=false){
    if(auth&&(!access||Date.now()>=expires))throw unauthorized()
    const headers={apikey:key}
    if(auth)headers.Authorization='Bearer '+access
    if(body instanceof File)headers['Content-Type']=body.type
    else if(body){headers['Content-Type']='application/json';body=JSON.stringify(body)}
    if(route.startsWith(endpoint)&&method!=='GET')headers.Prefer='return=representation'
    const r=await fetch(url+route,{method,headers,body,cache:'no-store'})
    if(!r.ok){
      if(r.status===401)throw unauthorized()
      throw Error(route.startsWith('/auth/')?'Revisa tu correo y contraseña.':'No se pudo completar la operación. Comprueba la configuración y los permisos.')
    }
    if(method==='GET'&&route.startsWith(files))return URL.createObjectURL(await r.blob())
    const text=await r.text()
    return text?JSON.parse(text):null
  }
  async function list(auth){
    const rows=await request(endpoint+'?select=*&order=updated_at.desc'+(auth?'':'&status=neq.Borrador'),'GET',null,auth)
    return rows.map(row=>({...row,images:row.images.filter(x=>/^[a-f0-9-]{36}\.(jpg|png|webp)$/.test(x))}))
  }
  async function hydrate(){
    const auth=!!access
    for(const el of document.querySelectorAll('img[data-photo]')){
      if(el.dataset.started)continue
      el.dataset.started='1'
      request(files+el.dataset.photo,'GET',null,auth).then(src=>{
        el.src=src
        if(el.parentElement.tagName==='A'&&el.parentElement.classList.contains('capture'))el.parentElement.href=src
      }).catch(()=>{el.alt='Imagen no disponible'})
    }
  }
  async function call(action,b){
    if(action==='apps')return ready?list(false):[]
    if(action==='admin'){
      if(!access)throw unauthorized()
      return {apps:await list(true)}
    }
    if(!ready)throw Error('Falta conectar el catálogo a Supabase.')
    if(action==='login'){
      const token=await request('/auth/v1/token?grant_type=password','POST',b)
      access=token.access_token
      expires=Date.now()+token.expires_in*1000
      try{
        if(!await request('/rest/v1/rpc/teseracto_es_admin','POST',{},true))throw Error('Esta cuenta no tiene acceso al catálogo.')
      }catch(e){access='';throw e}
      return
    }
    if(action==='logout'){
      try{await request('/auth/v1/logout?scope=local','POST',undefined,true)}
      finally{access='';location.reload()}
      return
    }
    if(action.startsWith('upload/')){
      const name=crypto.randomUUID()+'.'+action.split('/')[1]
      await request(files+name,'POST',b,true)
      return {name}
    }
    const row=b.id?'?id=eq.'+encodeURIComponent(b.id):''
    if(action==='delete'&&row){
      const removed=await request(endpoint+row,'DELETE',undefined,true)
      if(!removed.length)throw Error('No se pudo eliminar la ficha.')
      return
    }
    if(action==='save'){
      const {name,description,features,status,price,version,images}=b
      const saved=await request(endpoint+row,row?'PATCH':'POST',{
        name:name.trim(),description:description.trim(),features:features.split('\n').map(x=>x.trim()).filter(Boolean),
        status,price,version,images,updated_at:new Date().toISOString()
      },true)
      if(!saved.length)throw Error('No se pudo guardar la ficha.')
      return
    }
    throw Error('Acción desconocida')
  }
  return {call,hydrate,ready}
})()
