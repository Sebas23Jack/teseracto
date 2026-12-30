# Catálogo de Teseracto

El sitio usa la función catalogo de Teseracto Microapps. El servidor selecciona fichas visibles y genera enlaces de 300 segundos. Cualquier visitante puede volver a solicitarlos. No publiques datos privados en una ficha.

## Publicar desde el panel de Supabase

1. Abre Table Editor y crea una fila en teseracto_apps con estado Borrador. Completa name, description, category y features (lista de textos).
2. Guarda las fuentes en el contenedor privado originales. Prepara aparte copias promocionales reducidas con marca de agua integrada. El servidor no procesa archivos nuevos automáticamente.
3. Sube solo esas copias a la raíz de promos. Usa nombres únicos con letras sin tildes, números, guiones o guiones bajos y extensión .webp o .mp4. El máximo por promoción es 5 MB.
4. En icon_url escribe el nombre del icono, en video_url el nombre del video y en images una lista de hasta ocho nombres de imágenes. Ejemplo de lista en JSON `["mbv-inicio.webp","mbv-gastos.webp"]`. No pegues direcciones ni claves.
5. Guarda el estado Próximamente o Publicada y revisa el catálogo. Para retirar la ficha usa Borrador. Los enlaces ya emitidos pueden seguir vigentes hasta que expiren. download_url nunca se entrega al visitante.

## Mantenimiento

La función catalogo se administra en Supabase Edge Functions. Permite GET público para el catálogo y GET con id para una ficha. Los secretos se mantienen en el servidor. Nunca publiques credenciales de servidor en GitHub Pages. El archivo catalogo.sql documenta el esquema, no incluye la función desplegada. No ejecutes el esquema en un proyecto con otras aplicaciones sin revisar los permisos.
