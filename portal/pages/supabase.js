// Solo lectura. En instalaciones sin proyecto se muestra el lanzamiento anunciado.
const upcoming={
  name:'Finanzas personales', status:'Próximamente',
  description:'Organiza tus cuentas y registra tus ingresos y gastos para saber cuánto tienes disponible.',
  features:['Consulta el saldo de cada cuenta','Registra gastos e ingresos con sus comprobantes','Revisa deudas, préstamos y metas de ahorro'],
  images:[]
}
async function getApps(){
  const {url,key}=window.catalogConfig||{}
  if(!url&&!key)return [upcoming]
  if(!/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(url)||!key.startsWith('sb_publishable_'))throw Error('Configuración incompleta')
  const res=await fetch(url+'/rest/v1/teseracto_apps?select=name,description,features,images,status,price,version,category,icon_url,video_url,download_url&status=neq.Borrador&order=updated_at.desc',{
    headers:{apikey:key}, cache:'no-store',signal:AbortSignal.timeout(10000)
  })
  if(!res.ok)throw Error('Catálogo no disponible')
  return (await res.json()).filter(a=>['Publicada','Próximamente'].includes(a.status))
}
