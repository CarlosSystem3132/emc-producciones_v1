# Configuración de n8n — guía paso a paso

Cómo importar los workflows, configurar credenciales y variables para que
los 3 flujos de `n8n/` funcionen de punta a punta.

---

## 1. Acceder a n8n

1. Levanta el proyecto: `docker compose up --build` (incluye el servicio
   `n8n`).
2. Abre `http://localhost:5678` y crea la cuenta de propietario la
   primera vez (usuario/contraseña que quieras).

## 2. Importar los workflows

Por cada archivo de la carpeta `n8n/`:

1. En n8n: menú **Workflows** → **Create Workflow** (o el botón **···**
   → **Import from File** según la versión).
2. Selecciona el archivo JSON:
   - `01-comunicaciones-envio.json`
   - `02-liberacion-reservas.json`
   - `03-reporte-ocupacion-diario.json`
3. Guárdalos (Ctrl+S). Verás los nodos con sus **notas adhesivas 📌**
   numeradas que explican cada etapa.
4. **Activa** cada workflow con el interruptor **Active** (el flujo 01
   solo responde al webhook si está activo).

## 3. Variables de entorno de n8n

Los nodos usan `$env.*`. Añádelas al servicio `n8n` en
`docker-compose.yml`:

```yaml
  n8n:
    image: n8nio/n8n:latest
    environment:
      # ...las que ya existen...
      N8N_BLOCK_ENV_ACCESS_IN_NODE: "false"   # permite $env en los nodos
      EMC_API_URL: http://api:8000
      EMC_ADMIN_EMAIL: admin@emc.bo
      EMC_ADMIN_PASSWORD: ***      # la real del admin
      WHATSAPP_PHONE_NUMBER_ID: "<tu phone_number_id>"
    ...
```

Recrea el servicio: `docker compose up -d n8n`.

| Variable | Uso | Flujo |
|---|---|---|
| `EMC_API_URL` | URL del backend dentro de la red Docker (`http://api:8000`) | 02, 03 |
| `EMC_ADMIN_EMAIL` / `EMC_ADMIN_PASSWORD` | login automático para llamar a la API | 02 |
| `WHATSAPP_PHONE_NUMBER_ID` | remitente de WhatsApp Cloud API | 01 |
| `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` | permite leer `$env` en las expresiones | todos |

## 4. Credenciales de n8n

### 4.1 Gmail (OAuth2) — nodos «Enviar por Gmail» y «Enviar reporte»
1. En Google Cloud Console crea un proyecto (o usa uno existente) y
   habilita **Gmail API**.
2. **APIs & Services → Credentials → Create credentials → OAuth client ID**
   → tipo **Web application**.
   - Authorized redirect URI: el que muestra n8n al crear la credencial
     (formato `https://<tu-n8n>/rest/oauth2-credential/callback`; en local
     `http://localhost:5678/rest/oauth2-credential/callback`).
3. Copia el **Client ID** y **Client Secret**.
4. En n8n: **Credentials → New → Gmail OAuth2 API** → pega ID y Secret →
   **Sign in with Google** (cuenta que enviará los correos).
5. Abre los nodos «Enviar por Gmail» (flujo 01) y «Enviar reporte por
   Gmail» (flujo 03) → en **Credential for Gmail** selecciona la creada.

### 4.2 WhatsApp Cloud API — nodo «Enviar por WhatsApp»
1. Necesitas un token de la **WhatsApp Cloud API** (Meta for Developers →
   tu app → WhatsApp → Configuration) y el **Phone Number ID**.
2. En n8n: **Credentials → New → HTTP Header Auth**:
   - Name: `Authorization`
   - Value: `Bearer *** n8n el valor con tu token real (nunca lo guardes
   en los JSON ni en el repo).
3. Abre el nodo «Enviar por WhatsApp» (flujo 01) → selecciona esta
   credencial en **Credential for Header Auth**.
4. `WHATSAPP_PHONE_NUMBER_ID` ya quedó en las variables de entorno (§3).

## 5. Configuración del backend (`.env`)

```bash
N8N_WEBHOOK_COMUNICACION=http://localhost:5678/webhook/emc-comunicacion
CALLBACK_TOKEN=*** ejecutivo se envía por correo/WhatsApp. Déjalo vacío durante las
pruebas: la comunicación queda registrada como `pendiente` hasta que n8n
esté listo.

## 6. Verificación final (smoke test)

1. **Flujo 01 activo** → prueba el webhook:
   ```bat
   curl -X POST http://localhost:5678/webhook/emc-comunicacion -H "Content-Type: application/json" -d "{\"comunicacion_id\":\"smoke\",\"canal\":\"email\",\"destino\":\"tucorreo@ejemplo.com\",\"contenido\":\"Smoke test EXPOINCO\",\"empresa\":\"Test\",\"contacto\":\"Test\",\"evento\":\"EXPOINCO 2027\"}"
   ```
   ✅ Llega el correo y la respuesta es `{"ok": true}`.
2. **Flujo 02**: abre el workflow → **Execute workflow** → ✅ sin errores
   en los dos nodos.
3. **Flujo 03**: **Execute workflow** → ✅ llega el reporte de ocupación.
4. Prueba completa desde el panel: crea una comunicación
   (Comunicación → enviar) y verifica que aparezca `enviada` y que llegue
   el mensaje.

## 7. Solución de problemas

| Síntoma | Causa | Solución |
|---|---|---|
| El webhook responde 404 | Workflow inactivo o mal importado | Actívalo; la ruta debe ser `emc-comunicacion` |
| `$env.EMC_API_URL` undefined | Falta `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` o la variable | Añádelas al servicio n8n y recrea |
| Gmail: «unauthorized» | Credencial OAuth no conectada o caducada | Re-selecciona la credencial y vuelve a firmar |
| WhatsApp: 401 desde Meta | Token vencido o Phone Number ID incorrecto | Genera token nuevo y revisa la variable |
| El backend marca `error` | El flujo falló (nodo rojo en n8n) | Revisa la ejecución en n8n → Executions |
| Correos al spam | Dominio nuevo | Agrega remitente verificado o usa Gmail con cuenta conocida |

## 8. Notas de organización de los flujos

- Nombres con prefijo `EMC · NN ·` para ordenarlos.
- Notas adhesivas 📌 numeradas explicando cada etapa dentro del flujo.
- Nodos con nombres descriptivos en español (nada de «HTTP Request1»).
- Las credenciales **nunca** van en los JSON: solo referencias por nombre.
- Antes de importar versiones modificadas, exporta (Workflow → Download)
  como respaldo.
