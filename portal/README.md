# Teseracto Engine · Portal comercial

Sitio en español independiente del ERP. Incluye inicio, catálogo, fichas con galería, contacto con mapa de Quito, cotización de sistemas, solicitud de asesoría y administración. Teseracto Inventario aparece inicialmente como «Próximamente» con una ilustración de ejemplo. Sustituye la ilustración subiendo las capturas de la aplicación real.

![Vista móvil](movil.webp)

## Iniciar con Docker Compose

Desde el directorio portal, en Bash, crea la contraseña sin incluirla en archivos de configuración ni en el historial.

```bash
docker compose build
read -rsp "Contraseña de administración (14 a 200 caracteres) " ADMIN_KEY
echo
printf '%s' "$ADMIN_KEY" | docker compose run --rm -T portal node server.mjs password
unset ADMIN_KEY
docker compose up -d
```

Accede a http://localhost:8091 y http://localhost:8091/admin. El acceso administrativo es individual y solo requiere contraseña. Repite el comando de contraseña y reinicia el servicio para rotarla e invalidar las sesiones. No hay contraseña predeterminada.

## Publicar en un servidor

Requiere Node.js 24 con SQLite y apksigner, incluidos en la imagen Docker. GitHub Pages solo sirve archivos estáticos y no ejecuta este servidor. Usa un subdominio propio con HTTPS y crea un archivo local .env en portal. Sustituye el ejemplo por el origen público exacto sin barra final.

```dotenv
ORIGIN=https://apps.ejemplo.com
TRUST_CADDY=1
```

Ejecuta docker compose up -d --build. Para Caddy instalado en el host, añade este sitio en la configuración existente.

```caddyfile
apps.ejemplo.com {
    reverse_proxy 127.0.0.1:8091
}
```

Si Caddy corre en otro contenedor, conecta ambos servicios a una red Docker compartida y usa portal:8080 como destino. Solo activa TRUST_CADDY cuando el proxy sea de confianza y controle X-Forwarded-For. Verifica HTTPS, formularios, mapa, acceso y descargas en el dominio real.

## Operación

- En /admin crea o edita microapps. Cada ficha admite ocho imágenes PNG, JPG o WebP de hasta 5 MB cada una. Elige borrador para ocultarla o próximamente para mostrar información sin descarga.
- Para publicar añade un enlace HTTPS, un APK firmado de hasta 150 MB o ambos. El servidor exige verificación con apksigner. Verifica también la identidad del firmante y prueba tu versión antes de subirla. La verificación de firma por sí sola no garantiza que el contenido sea seguro.
- Las descargas publicadas son públicas. Este portal no cobra suscripciones ni gestiona licencias. Retirar una ficha desactiva los archivos asociados en las rutas públicas del portal.
- Revisa la bandeja de solicitudes en /admin. Las citas son propuestas de horario en Ecuador continental. Confirma por WhatsApp antes de marcarlas atendidas. No se envían correos ni se reserva automáticamente un calendario.
- El número de WhatsApp y la ubicación general de Quito se configuran en public/app.js y public/index.html. Comprueba esos datos y adapta el aviso de privacidad antes del lanzamiento.
- Guarda copias protegidas del volumen portal_data con el servicio detenido y prueba su restauración. Contiene SQLite, archivos y el hash de la clave. No ejecutes docker compose down -v si necesitas conservar los datos. Los archivos retirados permanecen en el volumen para recuperación manual. Controla el espacio y elimina solicitudes que ya no necesites.

## Pruebas

Con Node 24, ejecuta node test.mjs desde portal. Usa un directorio temporal y el puerto local 4747. Comprueba el renderizado de las rutas con un DOM simulado y prueba la API por HTTP. La prueba de publicación usa una URL externa y una imagen, sin un APK real.
