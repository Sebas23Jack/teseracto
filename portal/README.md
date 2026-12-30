# Teseracto Engine

[Web pública](https://sebas23jack.github.io/teseracto/) · [Microapps](https://sebas23jack.github.io/teseracto/?page=microapps) · [Administrar desde Supabase](pages/README.md)

GitHub Pages sirve index.html desde la raíz de main. La información de la empresa y el contacto son estáticos. Las solicitudes se preparan en el navegador y se envían solo cuando el visitante confirma el mensaje en WhatsApp. No se reservan citas automáticamente.

![Inicio móvil](movil.webp)

## Desarrollo local opcional

Desde portal, ejecuta node server.mjs para abrir http://localhost:8080 o docker compose up --build para http://localhost:8091. No hacen falta para GitHub Pages. El sitio no utiliza la base SQLite anterior y no elimina sus archivos.

Ejecuta node test.mjs para comprobar las secciones y el catálogo con datos simulados.
