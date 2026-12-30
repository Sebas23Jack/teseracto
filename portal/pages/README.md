# Publicar fichas solo desde Supabase

Esta web es pública y de solo lectura. No hay registro, panel web ni contraseña del sitio.

## Conexión inicial

1. Selecciona el proyecto del catálogo en Supabase. Ejecuta [catalogo.sql](catalogo.sql) en SQL Editor. Crea teseracto_apps con RLS, una ficha de Finanzas personales y un bucket público de imágenes. Si ya hay políticas personalizadas, revisa sus permisos.
2. En [config.js](config.js) completa url con la URL https://TU_PROYECTO.supabase.co y key con la clave **publicable** sb_publishable_... de ese proyecto. Nunca uses service_role, sb_secret ni contraseñas. Guarda el cambio en main.
3. Tras la publicación, comprueba en la pestaña Microapps que aparecen las fichas visibles. Sin configuración se muestra únicamente la ficha local de Finanzas personales. Una vez conectado, el catálogo refleja solo el resultado de Supabase, incluso si queda vacío.

## Cambios posteriores sin editar GitHub

En Table Editor abre teseracto_apps. Para agregar una app pulsa Insert row. Para cambiarla edita la fila y guarda.

| Campo | Ejemplo |
| --- | --- |
| name | Finanzas personales |
| description | Controla tus gastos desde el celular. |
| features | ["Registro de ingresos", "Metas de ahorro"] |
| images | ["https://ejemplo.com/captura.webp"] |
| status | Borrador, Próximamente o Publicada |
| price y version | Opcionales |

Deja id y updated_at con sus valores automáticos al crear la ficha. Para obtener las imágenes, sube las capturas a Storage → teseracto-publico, copia cada URL pública y agrégala a images. Usa hasta ocho archivos PNG, JPG o WebP de hasta 5 MB por imagen. Los archivos públicos siguen accesibles por URL aunque la ficha sea un borrador.

Borrador oculta la ficha. Los otros dos estados se muestran al volver a cargar el catálogo. Limita los permisos de edición del proyecto a las personas de confianza que deban gestionarlo.
