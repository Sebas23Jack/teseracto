// Solo lectura. En instalaciones sin proyecto se muestra el lanzamiento anunciado.
const upcoming={
  id:'91beb300-3dd3-43eb-a8ea-68e020e040ae', name:'Mi Billetera Virtual', category:'Finanzas personales', status:'Próximamente',
  description:'Organiza tus cuentas y registra tus ingresos y gastos para saber cuánto tienes disponible.',
  features:['Consulta el saldo de cada cuenta','Registra gastos e ingresos con sus comprobantes','Revisa deudas, préstamos y metas de ahorro'],
  images:[]
}
async function getApps(id){
  const {url}=window.catalogConfig||{}
  if(!url)return [upcoming]
  if(!/^https:\/\/[a-z0-9-]+\.supabase\.co$/.test(url))throw Error('Configuración incompleta')
  if(id&&!/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(id))return []
  const res=await fetch(url+'/functions/v1/catalogo'+(id?'?id='+id:''),{
    credentials:'omit', cache:'no-store',signal:AbortSignal.timeout(15000)
  })
  if(!res.ok)throw Error('Catálogo no disponible')
  return (await res.json()).filter(a=>['Publicada','Próximamente'].includes(a.status))
}
