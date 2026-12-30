# GitHub Pages y Supabase

La raíz de main contiene index.html. El sitio usa las rutas relativas de GitHub Pages, sin Docker. El servidor Node anterior sigue disponible por separado. Sus registros de SQLite no se transfieren automáticamente.

1. En Supabase crea o selecciona el proyecto del catálogo. En Authentication → Users crea y confirma tu cuenta. No hace falta habilitar registro público.
2. Ejecuta [catalogo.sql](catalogo.sql) en SQL Editor. Ejecuta aparte la última instrucción comentada, quitando los dos guiones y reemplazando UUID_DEL_ADMIN por el ID de tu cuenta en Authentication. Si utilizas un proyecto compartido, revisa que ninguna otra política de Storage conceda acceso general.
3. En [config.js](config.js) coloca Project URL y la clave publicable sb_publishable_... entre comillas. No publiques contraseñas, JWT de sesión, claves secretas o service_role.
4. Tras publicarse la actualización, visita [Administración](https://sebas23jack.github.io/teseracto/?page=admin). Ingresa con tu correo y contraseña. La sesión se guarda en memoria durante la pestaña y termina al recargar o expirar.
5. Crea una ficha de prueba con imagen en Borrador. Comprueba en una ventana privada que no se ve. Cambia a Publicada y comprueba la ficha y su imagen. Los archivos retirados permanecen en el bucket privado para limpieza manual.

Cada cambio de contenido se guarda directamente en Supabase. El catálogo consulta los datos al abrirse. Sin configuración se muestra la portada con catálogo vacío.
