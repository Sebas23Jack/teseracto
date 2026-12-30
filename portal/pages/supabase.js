// Solo lectura. En instalaciones sin proyecto se muestra el lanzamiento anunciado.
const upcoming={
  id:'91beb300-3dd3-43eb-a8ea-68e020e040ae', name:'Mi Billetera Virtual', category:'Finanzas personales', status:'Próximamente',
  description:'Organiza tus cuentas y registra tus ingresos y gastos para saber cuánto tienes disponible.',
  features:['Consulta el saldo de cada cuenta','Registra gastos e ingresos con sus comprobantes','Revisa deudas, préstamos y metas de ahorro'],
  images:[]
}
async function getApps(id){
  const {url,key}=window.catalogConfig||{}
  if(!url&&!key)return [upcoming]
  if(!/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(url)||!key.startsWith('sb_publishable_'))throw Error('Configuración incompleta')
  if(id&&!/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(id))return []
  const fields='id,name,status,category,icon_url'
  const query=id?fields+',description,features,images,price,version,video_url,download_url&id=eq.'+id:fields+'&order=updated_at.desc'
  const res=await fetch(url+'/rest/v1/teseracto_apps?select='+query+'&status=neq.Borrador',{
    headers:{apikey:key}, cache:'no-store',signal:AbortSignal.timeout(10000)
  })
  if(!res.ok)throw Error('Catálogo no disponible')
  return (await res.json()).filter(a=>['Publicada','Próximamente'].includes(a.status))
}
