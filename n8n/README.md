# Flujos n8n — EMC Producciones

Flujos de automatización de la Expo Inmobiliaria y Construcción EMC
(EXPOINCO 2027). Cada archivo es un **workflow exportable** de n8n
(Importar desde n8n → Workflow → Import from File).

## Flujos

| Archivo | Nombre | Disparador | Función |
|---|---|---|---|
| `01-comunicaciones-envio.json` | EMC · 01 · Envío de comunicaciones | Webhook (`POST /webhook/emc-comunicacion`) | Envía por Gmail o WhatsApp Cloud API las comunicaciones aprobadas y confirma al backend |
| `02-liberacion-reservas.json` | EMC · 02 · Liberación de reservas expiradas | Schedule (cada 5 min) | Autentica en la API y libera los bloqueos de stand vencidos (respaldo de la tarea interna del backend) |
| `03-reporte-ocupacion-diario.json` | EMC · 03 · Reporte diario de ocupación | Schedule (08:00 América/La_Paz) | Consulta la disponibilidad real y envía el resumen por correo al administrador |

## Organización de cada flujo

- **Nombre** con prefijo `EMC · NN ·` para ordenarlos en el panel de n8n.
- **Notas adhesivas** numeradas (📌) que explican cada etapa del flujo.
- **Nodos con nombres descriptivos** en español (nunca "HTTP Request1").
- **Conexiones simples y lineales**: cada nodo tiene un único propósito y
  las ramas (IF) reingresan a un nodo de salida común.
- **Tags** `EMC Producciones` + módulo (`comunicaciones`, `reservas`, `reportes`).

## Configuración necesaria

### Variables de entorno de n8n

```bash
EMC_API_URL=http://api:8000          # URL del backend dentro de docker-compose
EMC_ADMIN_EMAIL=admin@emc.bo         # usuario admin para flujos 02 y 03
EMC_ADMIN_PASSWORD=...               # contraseña del admin
WHATSAPP_PHONE_NUMBER_ID=...         # para el flujo 01 (WhatsApp Cloud API)
```

### Credenciales de n8n

1. **Gmail OAuth2** (`gmailApi`) → asignar a los nodos
   `Enviar por Gmail` y `Enviar reporte por Gmail`.
2. **HTTP Header Auth** (`httpHeaderAuth`) con
   `Authorization: Bearer <WHATSAPP_TOKEN>` → asignar al nodo
   `Enviar por WhatsApp`.

### Backend (`/.env`)

```bash
N8N_WEBHOOK_COMUNICACION=http://localhost:5678/webhook/emc-comunicacion
CALLBACK_TOKEN=...   # opcional, para /api/v1/comunicaciones/callback
```

## Flujo de comunicaciones (detalle)

1. El backend renderiza la plantilla, aplica el control de frecuencia y
   registra la comunicación (estado `pendiente`).
2. Hace `POST` al webhook del flujo 01 con `canal`, `destino` y `contenido`.
3. El nodo **IF** enruta por canal → Gmail o WhatsApp Cloud API.
4. `Respuesta OK` confirma al backend, que marca la comunicación `enviada`
   (si el flujo falla, la marca `error`).
5. Cualquier cambio de estado posterior (entregado/leído/respondido) se
   reporta a `POST /api/v1/comunicaciones/callback` con el header
   `X-Emc-Token: <CALLBACK_TOKEN>`.

## Notas

- El backend **también usa el flujo 01** para notificar a los ejecutivos
  por correo y WhatsApp (`notificar_multicanal`): la regla es panel +
  correo siempre, y WhatsApp solo si el ejecutivo tiene número registrado.
- El backend **ya libera** los bloqueos vencidos cada 60 segundos por su
  cuenta; el flujo 02 es un respaldo auditable, no una dependencia.
- Los flujos no contienen credenciales: solo referencias a credenciales
  de n8n y variables de entorno.
- Tras importar, revisa en n8n que cada nodo con credencial la tenga
  asignada (n8n la pide en rojo si falta).
