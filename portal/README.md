# Teseracto Engine · Catálogo informativo

Versión publicada en [GitHub Pages](https://sebas23jack.github.io/teseracto/). Sigue la [configuración de Supabase](pages/README.md) para administrar fichas en línea. Las instrucciones de Docker corresponden a la alternativa local.
La portada muestra las tres fichas más recientes. En /microapps se consultan todas las fichas visibles y sus imágenes. Las instalaciones nuevas empiezan sin ejemplos.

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

Requiere Node.js 24 con SQLite, incluido en la imagen Docker. GitHub Pages solo sirve archivos estáticos y no ejecuta este servidor. Usa un subdominio propio con HTTPS y crea un archivo local .env en portal. Sustituye el ejemplo por el origen público exacto sin barra final.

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

Si Caddy corre en otro contenedor, conecta ambos servicios a una red Docker compartida y usa portal:8080 como destino. Solo activa TRUST_CADDY cuando el proxy sea de confianza y controle X-Forwarded-For. Verifica HTTPS, el catálogo y el acceso administrativo en el dominio real.

## Administrar el catálogo

1. Abre /admin e ingresa tu contraseña.
2. Selecciona «Nueva microapp». Escribe el nombre, la descripción y una función por línea. El precio y la versión son opcionales.
3. Agrega hasta ocho imágenes JPG, PNG o WebP de hasta 5 MB cada una. La primera ilustra la ficha.
4. Elige «Borrador» para mantener la ficha privada, «Próximamente» para anunciarla o «Publicada» para mostrarla como disponible. Guarda los cambios.

Solo el administrador puede modificar el catálogo. El sitio no admite instaladores, enlaces de descarga, pagos ni solicitudes. Conserva WhatsApp como contacto externo. Al actualizar se conservan las fichas anteriores. Los archivos antiguos no se borran del volumen y los APK no se sirven.

Respalda el volumen portal_data con el servicio detenido. Contiene la base SQLite, imágenes y el hash de la contraseña. No ejecutes docker compose down -v si necesitas conservar los datos.

## Pruebas

Ejecuta node test.mjs con Node 24. Usa una base temporal y el puerto local 4747.
