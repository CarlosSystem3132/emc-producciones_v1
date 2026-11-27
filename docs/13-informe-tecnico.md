# Informe técnico — API, integraciones y flujos

Informe de integración de la plataforma comercial EMC Producciones
(EXPOINCO 2027). Documenta: endpoints de la API con sus estructuras JSON,
conexión frontend ↔ backend, flujo de los agentes de IA, flujo de los
workflows de n8n e inventario de archivos del proyecto.

> Convención usada en todos los ejemplos:
> `{{BASE}}` = `http://localhost:8000/api/v1` (variable `VITE_API_URL`)
> Los endpoints marcados con 🔒 requieren header
> `Authorization: Bearer <access_token>`.

---

## 1. Conexión frontend ↔ backend

### 1.1 Configuración

| Pieza | Archivo | Detalle |
|---|---|---|
| URL de la API | `.env` → `VITE_API_URL` | `http://localhost:8000/api/v1`. El frontend la lee en tiempo de build (Vite). |
| Cliente HTTP | `frontend/src/components/panel/panelApi.ts` | Función `api<T>(ruta, opciones)` que agrega `Content-Type: application/json` y el `Authorization: Bearer` automáticamente. |
| Persistencia de sesión | `panelApi.ts` | Token JWT guardado en `localStorage` con la clave `*** api devuelve 401, el cliente borra el token (sesión expirada). |
| CORS | `backend/app/core/config.py` | Variable `CORS_ORIGINS` (lista separada por comas). Por defecto `http://localhost:4321,http://localhost:8000`. |
| Descarga de PDF | `panelApi.ts` → `descargarDocumento()` | `fetch` con Bearer → `blob` → `<a download>` programático (el endpoint exige autenticación). |

### 1.2 Puntos de contacto del frontend con la API

| Componente | Archivo | Endpoint | Cuándo |
|---|---|---|---|
| Login del panel | `panel/PanelApp.tsx` | `POST /auth/login` (form-urlencoded `username`, `password`) y `GET /auth/me` | Al iniciar sesión y al recargar la página (restaura sesión con el token) |
| Todo el panel | `panel/vistas/*.tsx` vía `useDatos()` / `api()` | Múltiples (ver §2) | Al montar cada sección |
| Plano interactivo | `InteractivePlano.tsx` | `GET /publico/stands` | Al cargar la página (con fallback a datos estáticos si la API no responde) |
| Formulario de reserva | `InteractivePlano.tsx` | `POST /publico/reservas` | Al enviar el formulario "Registro rápido de reserva" |
| Chat flotante | `ChatFlotante.tsx` | `POST /ia/chat` | Por cada mensaje del visitante |
| Propuestas PDF | `panel/vistas/Comunicacion.tsx` | `POST /comunicaciones/propuestas` y `GET /comunicaciones/documentos/{id}/descargar` | Generar y descargar |

---

## 2. API — endpoints, JSON y archivos

Todos los endpoints viven bajo `{{BASE}}`. Por cada módulo se indica el
archivo de endpoint (`backend/app/api/v1/endpoints/…`), el servicio de
negocio (`backend/app/services/…`) y los esquemas Pydantic
(`backend/app/schemas/…`).

### 2.1 Salud — `health.py`

| Método | Ruta | Auth | Respuesta |
|---|---|---|---|
| GET | `/` | — | `{"servicio": "emc-producciones-api", "estado": "ok"}` |
| GET | `/salud/` | — | `{"estado": "ok"}` |
| GET | `/salud/db` | — | `{"base_de_datos": "ok"}` (verifica PostgreSQL) |

### 2.2 Autenticación — `auth.py` · `security.py` · esquema `usuario.py`

**POST `/auth/login`** — formulario OAuth2 (`application/x-www-form-urlencoded`):

```
username=admin@emc.bo
password=***
```

Respuesta `200`:

```json
{ "access_token": "eyJhbGciOi...", "token_type": "bearer" }
```

Errores: `401` credenciales incorrectas · `403` cuenta no activa.

**GET `/auth/me`** 🔒 → devuelve el usuario del token:

```json
{
  "id": "uuid", "nombre_completo": "Ana Pérez", "email": "ana@emc.bo",
  "telefono": null, "whatsapp": "5917xxxxxx", "correo_contacto": "ana@emc.bo",
  "cargo": "Ejecutiva de ventas", "experiencia": null, "especialidad": "Urbanizaciones",
  "foto_url": null, "rol": "ejecutivo", "estado": "activo",
  "creado_por": "uuid|null", "created_at": "2026-11-26T12:00:00Z", "updated_at": "..."
}
```

### 2.3 Usuarios (solo admin) — `usuarios.py` · `usuario_service.py`

| Método | Ruta | Enviá (JSON) | Recibe |
|---|---|---|---|
| GET | `/usuarios?rol=&estado=&busqueda=&skip=&limit=` 🔒 | — | `[UsuarioOut]` |
| POST | `/usuarios` 🔒 | ver abajo | `UsuarioOut` (201) |
| GET | `/usuarios/{id}` 🔒 | — | `UsuarioOut` |
| PATCH | `/usuarios/{id}` 🔒 | campos opcionales + `rol`, `estado` | `UsuarioOut` |
| POST | `/usuarios/{id}/restablecer-contrasena` 🔒 | `{"contrasena": "nueva123"}` | `UsuarioOut` |
| DELETE | `/usuarios/{id}` 🔒 | — | ver abajo |

**POST `/usuarios`** (crear ejecutivo/presidencia/admin):

```json
{
  "nombre_completo": "Ana Pérez",
  "email": "ana@emc.bo",
  "contrasena": "minimo8carac",
  "rol": "ejecutivo",
  "whatsapp": "5917xxxxxx",
  "correo_contacto": "ana@emc.bo",
  "cargo": "Ejecutiva de ventas",
  "especialidad": "Urbanizaciones"
}
```

**DELETE `/usuarios/{id}`** (soft-delete si tiene registros):

```json
{
  "eliminado_fisicamente": false,
  "mensaje": "El usuario tiene registros asociados: se desactivó en lugar de eliminarse para conservar la trazabilidad",
  "usuario_id": "uuid"
}
```

### 2.4 Perfil propio — `perfil.py`

| Método | Ruta | Enviá | Recibe |
|---|---|---|---|
| GET | `/perfil/` 🔒 | — | `UsuarioOut` |
| PATCH | `/perfil/` 🔒 | `{nombre_completo?, telefono?, whatsapp?, correo_contacto?, cargo?, experiencia?, especialidad?, foto_url?, contrasena?}` — **sin `rol` ni `estado`** | `UsuarioOut` |
| POST | `/perfil/cambiar-contrasena` 🔒 | `{"contrasena_actual": "...", "contrasena_nueva": "minimo8"}` | `204` |

### 2.5 Empresas y contactos — `empresas.py` · `empresa_service.py` · esquema `empresa.py`

**POST `/empresas/importar`** 🔒 — `multipart/form-data`:
- `archivo`: Excel `.xlsx` o `.csv` (títulos flexibles: "Razón social", "Empresa", "Correo", "Celular"…)
- `ejecutivo_id` (opcional, solo admin; un ejecutivo siempre importa a su cartera)

Respuesta `200` (`ImportacionResultado`):

```json
{
  "nombre_archivo": "base-clientes.xlsx",
  "total_filas": 50,
  "empresas_creadas": 47,
  "contactos_creados": 45,
  "leads_creados": 47,
  "filas": [
    { "fila": 2, "razon_social": "Cerabol S.A.", "resultado": "creada", "detalle": null },
    { "fila": 3, "razon_social": "Soboce", "resultado": "duplicada", "detalle": "Ya existe una empresa con razón social «Soboce»" },
    { "fila": 4, "razon_social": null, "resultado": "error", "detalle": "Falta la razón social" }
  ]
}
```

Duplicados validados por: razón social (normalizada), correo y WhatsApp
(solo dígitos). Por cada fila creada genera **empresa + contacto + lead
(estado `prospecto`)**.

**Resto de endpoints:**

| Método | Ruta | Enviá | Recibe |
|---|---|---|---|
| GET | `/empresas?q=&estado=&rubro=&ejecutivo_id=&incluir_inactivos=` 🔒 | — | `[EmpresaOut]` |
| POST | `/empresas` 🔒 | `{"razon_social": "Cerabol S.A.", "nombre_comercial": "Cerabol", "rubro": "ceramica", "ciudad": "Cochabamba", "origen": "manual", "ejecutivo_id": "uuid (solo admin)"}` | `EmpresaOut` (201); `409` si duplicado |
| GET | `/empresas/{id}` 🔒 | — | `EmpresaDetalleOut` = `EmpresaOut` + `"contactos": [ContactoOut]` |
| PATCH | `/empresas/{id}` 🔒 | campos opcionales (`ejecutivo_id` solo admin) | `EmpresaOut` |
| DELETE | `/empresas/{id}` 🔒 | — | `{"mensaje": "Empresa desactivada", "empresa_id": "uuid"}` (soft delete) |
| GET | `/empresas/{id}/contactos` 🔒 | — | `[ContactoOut]` |
| POST | `/empresas/{id}/contactos` 🔒 | `{"nombre": "Juan Ruiz", "cargo": "Gerente", "email": "juan@cerabol.bo", "whatsapp": "5917xxxxxx", "telefono": null}` | `ContactoOut` (201); `409` si duplicado |
| PATCH | `/empresas/{id}/contactos/{cid}` 🔒 | campos opcionales + `estado` | `ContactoOut` |
| DELETE | `/empresas/{id}/contactos/{cid}` 🔒 | — | `{"mensaje": "Contacto desactivado", "contacto_id": "uuid"}` |

Visibilidad: **ejecutivo** solo ve sus empresas (asignadas o creadas por
él); **admin/presidencia** ven todas; presidencia es solo lectura.

### 2.6 Leads — `leads.py` · `lead_service.py` · esquema `lead.py`

| Método | Ruta | Enviá | Recibe |
|---|---|---|---|
| GET | `/leads?estado=&prioridad=&empresa_id=&ejecutivo_id=&incluir_inactivos=` 🔒 | — | `[LeadOut]` |
| POST | `/leads` 🔒 | ver abajo | `LeadOut` (201) |
| GET | `/leads/{id}` 🔒 | — | `LeadOut` |
| PATCH | `/leads/{id}` 🔒 | `{contacto_id?, origen?, rubro?, interes?, prioridad?, paquete_interes_id?, stand_interes_id?, proxima_accion?, fecha_proxima_accion?, ejecutivo_id?}` — **sin `estado`** | `LeadOut` |
| POST | `/leads/{id}/estado` 🔒 | `{"estado": "en_negociacion", "motivo": "El cliente pidió propuesta"}` | `LeadOut` (registra actividad `cambio_estado`) |
| POST | `/leads/{id}/asignar` 🔒 (admin) | `{"ejecutivo_id": "uuid"}` | `LeadOut` |
| DELETE | `/leads/{id}` 🔒 | — | `{"mensaje": "Lead desactivado", "lead_id": "uuid"}` |

**POST `/leads`:**

```json
{
  "empresa_id": "uuid",
  "origen": "web",
  "rubro": "ceramica",
  "prioridad": "alta",
  "estado": "prospecto",
  "proxima_accion": "Llamar para coordinar visita",
  "fecha_proxima_accion": "2026-12-01T10:00:00Z",
  "ejecutivo_id": "uuid (solo admin)"
}
```

Estados válidos: `prospecto, contactado, interesado, propuesta_enviada,
en_negociacion, reserva_temporal, reservado, vendido, descartado`.

### 2.7 Actividades (historial) — `actividades.py`

| Método | Ruta | Enviá | Recibe |
|---|---|---|---|
| GET | `/actividades?empresa_id= \| lead_id=&skip=&limit=` 🔒 | — | `[ActividadOut]` |
| POST | `/actividades` 🔒 | `{"tipo": "llamada", "descripcion": "Llamada de seguimiento", "resultado": "Interesado en stand esquina", "empresa_id": "uuid", "lead_id": "uuid"}` | `ActividadOut` (201) |

Tipos: `llamada, nota, correo, whatsapp, reunion, cambio_estado`.

### 2.8 Inventario — `inventario.py` · `inventario_service.py` · esquema `inventario.py`

| Método | Ruta | Enviá | Recibe |
|---|---|---|---|
| GET | `/inventario/zonas` 🔒 | — | `[ZonaOut]` |
| POST | `/inventario/zonas` 🔒 (admin) | `{"nombre": "Lateral Este", "tipo": "interior", "descripcion": null, "capacidad": 16}` | `ZonaOut` (201) |
| PATCH/DELETE | `/inventario/zonas/{id}` 🔒 (admin) | — | `ZonaOut` / `{"mensaje": "Zona eliminada", ...}` |
| GET | `/inventario/stands?zona_id=&estado=&tipo=&busqueda=` 🔒 | — | `[StandOut]` |
| POST | `/inventario/stands` 🔒 (admin) | `{"codigo": "ST-53", "zona_id": "uuid", "tipo": "stand", "dimensiones": "3 × 3 m", "precio_base": 882.00, "descripcion": "Lateral Este", "estado": "disponible"}` | `StandOut` (201) |
| PATCH | `/inventario/stands/{id}` 🔒 (admin) | campos opcionales + `estado` | `StandOut` |
| DELETE | `/inventario/stands/{id}` 🔒 (admin) | — | `409` si tiene reservas |
| GET | `/inventario/paquetes?solo_activos=` 🔒 | — | `[PaqueteOut]` |
| POST | `/inventario/paquetes` 🔒 (admin) | `{"nombre": "Oro", "descripcion": "...", "precio": 2500.00, "beneficios": ["Stand 9 m² preferencial", "3 credenciales"], "condiciones": "...", "estado": "activo"}` | `PaqueteOut` (201) |
| PUT | `/inventario/paquetes/{id}/stands` 🔒 (admin) | `{"stand_ids": ["uuid1", "uuid2"]}` | `PaqueteOut` (reemplaza la asociación) |

### 2.9 Reservas — `reservas.py` · `reserva_service.py` · esquema `reserva.py`

| Método | Ruta | Enviá | Recibe |
|---|---|---|---|
| GET | `/reservas?estado=&stand_id=&empresa_id=&solo_mias=` 🔒 | — | `[ReservaOut]` |
| GET | `/reservas/{id}` 🔒 | — | `ReservaOut` |
| POST | `/reservas/{id}/confirmar` 🔒 | — | `ReservaOut` (detiene el conteo de 30 min) |
| POST | `/reservas/{id}/extender` 🔒 | `{"minutos": 30, "motivo": "Negociación activa con gerencia"}` | `ReservaOut`; `409` si ya fue extendida |
| POST | `/reservas/{id}/vender` 🔒 | `{"monto": 882.00, "comprobante_url": "https://...", "contrato_url": "https://..."}` | `ReservaOut` |
| POST | `/reservas/{id}/cancelar` 🔒 | `{"motivo": "El cliente se retiró"}` | `ReservaOut` (libera el stand) |
| POST | `/reservas/liberar-expiradas` 🔒 (admin) | — | `{"reservas_liberadas": 3}` |

`ReservaOut`:

```json
{
  "id": "uuid", "empresa_id": "uuid", "lead_id": "uuid", "stand_id": "uuid",
  "ejecutivo_id": "uuid", "estado": "bloqueado",
  "fecha_inicio": "2026-11-26T18:00:00Z", "fecha_expiracion": "2026-11-26T18:30:00Z",
  "fecha_extension": null, "motivo_extension": null,
  "monto": null, "comprobante_url": null, "contrato_url": null,
  "created_at": "2026-11-26T18:00:00Z"
}
```

### 2.10 Notificaciones — `notificaciones.py` · `notificacion_service.py`

| Método | Ruta | Enviá | Recibe |
|---|---|---|---|
| GET | `/notificaciones?solo_pendientes=&skip=&limit=` 🔒 | — | `[NotificacionOut]` |
| POST | `/notificaciones/{id}/leer` 🔒 | — | `NotificacionOut` |

### 2.11 Plantillas — `plantillas.py` · `plantilla_service.py` · esquema `comunicacion.py`

| Método | Ruta | Enviá | Recibe |
|---|---|---|---|
| GET | `/plantillas?tipo=&canal=&solo_activas=` 🔒 | — | `[PlantillaOut]` |
| POST | `/plantillas` 🔒 (admin) | `{"nombre": "Invitación general", "tipo": "invitacion", "canal": "email", "contenido": "Estimado/a {{nombre_contacto}} ...", "estado": "activa"}` | `PlantillaOut` (201) |
| PATCH/DELETE | `/plantillas/{id}` 🔒 (admin) | — | `PlantillaOut` / mensaje |
| POST | `/plantillas/preview` 🔒 | `{"plantilla_id": "uuid", "empresa_id": "uuid", "lead_id": "uuid"}` | `{"contenido": "Estimado/a Juan ...", "variables_detectadas": ["nombre_contacto", "razon_social"]}` |

Variables disponibles: `razon_social, nombre_comercial, rubro, ciudad,
pais, nombre_contacto, cargo_contacto, email_contacto, whatsapp_contacto,
estado_lead, ejecutivo_nombre, ejecutivo_whatsapp, ejecutivo_correo,
evento, enlace_reserva`.

### 2.12 Comunicaciones — `comunicaciones.py` · `comunicacion_service.py`

| Método | Ruta | Enviá | Recibe |
|---|---|---|---|
| GET | `/comunicaciones?empresa_id=&lead_id=&canal=&estado=` 🔒 | — | `[ComunicacionOut]` |
| POST | `/comunicaciones` 🔒 | ver abajo | `ComunicacionOut` (201); `429` si respeta control de frecuencia; `422` si el contacto no tiene destino para el canal |
| POST | `/comunicaciones/callback` | `{"comunicacion_id": "uuid", "estado": "entregado", "detalle": null}` + header `X-Emc-Token` | `ComunicacionOut` |
| POST | `/comunicaciones/propuestas` 🔒 | `{"empresa_id": "uuid", "lead_id": "uuid", "stand_id": "uuid", "paquete_id": null, "precio_ofrecido": 882.00, "condiciones": "Pago 50% anticipo", "vigencia_dias": 15}` | `DocumentoOut` (201) |
| GET | `/comunicaciones/documentos?empresa_id=&lead_id=` 🔒 | — | `[DocumentoOut]` |
| GET | `/comunicaciones/documentos/{id}/descargar` 🔒 | — | PDF (`application/pdf`) |

**POST `/comunicaciones`:**

```json
{
  "plantilla_id": "uuid",
  "empresa_id": "uuid",
  "contacto_id": "uuid (opcional; si falta usa el primer contacto)",
  "lead_id": "uuid (opcional)",
  "canal": "email",
  "contenido_override": "Texto ajustado por el ejecutivo (opcional)"
}
```

`ComunicacionOut`: `{id, empresa_id, lead_id, contacto_id, canal,
plantilla_id, campana_id, contenido, estado, agente, created_at}`.
Estados: `pendiente → enviado → entregado | leido | respondido | error`.

**Control de frecuencia:** máximo 1 comunicación al mismo destino+canal
cada `MIN_HORAS_ENTRE_ENVIOS` (24 h por defecto).

### 2.13 Campañas (admin) — `campanas.py` · `campana_service.py`

| Método | Ruta | Enviá | Recibe |
|---|---|---|---|
| GET | `/campanas?estado=` 🔒 | — | `[CampanaOut]` |
| POST | `/campanas` 🔒 | `{"nombre": "Invitación rubro cerámica", "segmento": "empresas:ceramica", "plantilla_id": "uuid", "canal": "email", "limite_diario": 50}` | `CampanaOut` (201, estado `borrador`) |
| PATCH/DELETE | `/campanas/{id}` 🔒 | — | `CampanaOut` (solo borradores) |
| POST | `/campanas/{id}/aprobar` 🔒 | — | `CampanaOut` (borrador → aprobada) |
| POST | `/campanas/{id}/enviar` 🔒 | — | ver abajo |

**POST `/campanas/{id}/enviar`** (solo campañas aprobadas — revisión humana):

```json
{
  "campana_id": "uuid",
  "destinatarios": 43,
  "enviados": 38,
  "omitidos_frecuencia": 4,
  "errores": 1,
  "detalle": "Procesados 43 destinatarios: 38 enviados, 4 omitidos, 1 con error."
}
```

Segmentos: `todos` · `leads:<estado>` · `empresas:<rubro>`.

### 2.14 Inteligencia artificial — `ia.py` · `ia_router.py` · `base_conocimiento.py`

| Método | Ruta | Auth | Enviá | Recibe |
|---|---|---|---|---|
| POST | `/ia/chat` | público | ver abajo | `{"respuesta": "...", "proveedor": "gemini", "modelo": "gemini-2.0-flash"}` |
| POST | `/ia/clasificar-lead` 🔒 | admin/ejecutivo | `{"lead_id": "uuid", "notas": "El cliente pidió cotización...", "aplicar": false}` | `{"estado_sugerido": "interesado", "prioridad_sugerida": "alta", "proxima_accion": "Enviar propuesta", "justificacion": "...", "aplicado": false, "proveedor": "groq"}` |
| POST | `/ia/redactar` 🔒 | admin/ejecutivo | `{"empresa_id": "uuid", "tipo": "invitacion", "canal": "whatsapp", "contexto_extra": "Le interesa stand de esquina"}` | `{"contenido": "Estimado ...", "proveedor": "gemini", "modelo": "..."}` |
| GET | `/ia/proveedores` 🔒 | admin | — | `[{"nombre": "gemini", "modelo": "gemini-2.0-flash", "consultas_hoy": 42, "limite_diario": 0, "agotado_hoy": false, "disponible": true}]` |

**POST `/ia/chat`** (chat flotante):

```json
{
  "mensajes": [
    { "rol": "usuario", "contenido": "¿Cuánto cuesta un stand?" },
    { "rol": "asistente", "contenido": "La tarifa oficial es $us 98/m²..." },
    { "rol": "usuario", "contenido": "¿Tienen paquetes?" }
  ]
}
```

Errores: `503` si todos los proveedores de IA están agotados.

### 2.15 Endpoints públicos — `publico.py`

| Método | Ruta | Enviá | Recibe |
|---|---|---|---|
| GET | `/publico/stands` | — | ver abajo |
| GET | `/publico/paquetes` | — | `[PaqueteOut]` (solo activos) |
| POST | `/publico/reservas` | ver abajo | ver abajo |

**GET `/publico/stands`** (alimenta el plano interactivo):

```json
[
  {
    "codigo": "ST-01",
    "zona": "Lateral Este",
    "tipo": "stand",
    "dimensiones": "3 × 3 m",
    "precio_base": "882.00",
    "descripcion": "Lateral Este · Sector Norte (Fila 1)",
    "estado": "disponible"
  }
]
```

Estados: `disponible, bloqueado_temporal, reservado, vendido,
no_disponible` (el plano muestra todo lo no-disponible como "Reservado").

**POST `/publico/reservas`** (formulario web):

```json
{
  "stand_codigo": "ST-07",
  "empresa": {
    "razon_social": "Cerabol S.A.",
    "nombre_comercial": "Cerabol",
    "rubro": "ceramica",
    "ciudad": "Cochabamba",
    "pais": "Bolivia"
  },
  "contacto": {
    "nombre": "Juan Ruiz",
    "cargo": "Gerente",
    "email": "juan@cerabol.bo",
    "whatsapp": "5917xxxxxx"
  }
}
```

Respuesta `201`:

```json
{
  "reserva_id": "uuid",
  "stand_codigo": "ST-07",
  "estado": "bloqueado",
  "fecha_expiracion": "2026-11-26T18:30:00Z",
  "mensaje": "Reserva temporal registrada para Cerabol S.A. El stand quedará bloqueado 30 minutos mientras un ejecutivo se pone en contacto contigo."
}
```

Error `409` si el stand no está disponible. **Efectos internos:** crea o
reutiliza empresa + contacto, crea lead (`reserva_temporal`), asigna
ejecutivo (menor carga), crea la reserva con bloqueo de 30 minutos, marca
el stand `bloqueado_temporal` y notifica al ejecutivo.

---

## 3. Flujo de los agentes de IA

### 3.1 Arquitectura del router multi-proveedor

```
Solicitante (chat web / panel / agente)
        │
        ▼
┌─────────────────────────────┐
│ ia_router.consultar()       │  backend/app/services/ia_router.py
│ orden: IA_ORDEN             │
└──────────────┬──────────────┘
               │  por cada proveedor (si tiene API key):
               │  ¿agotado hoy? ¿límite diario? → se salta
               ▼
   ┌───────────────────────┐   200 → registrar_consulta() y responder
   │ Gemini  (gratuito)    │──►
   └───────────┬───────────┘
        429 / cuota agotada → marcar_agotado(hoy)
               ▼
   ┌───────────────────────┐   200 → responder
   │ Groq    (gratuito)    │──►
   └───────────┬───────────┘
        429 / cuota → marcar_agotado
               ▼
   ┌───────────────────────┐
   │ OpenRouter (gratuito) │──► … sucesivamente
   └───────────┬───────────┘
               ▼
   ┌───────────────────────┐
   │ Mistral / DeepSeek    │──► último recurso
   └───────────────────────┘
               │ todos fallan
               ▼
        503 SinProveedoresIAError
```

- **Estado diario persistente:** `STORAGE_DIR/uso_ia.json`
  (`{"gemini": {"fecha": "2026-11-26", "consultas": 42, "agotado": false}}`).
  Se reinicia solo al cambiar de día (UTC).
- **Cuando se contrate un plan de pago:** poner ese proveedor primero en
  `IA_ORDEN` (ej. `IA_ORDEN=deepseek,gemini,...`). El resto no cambia.
- **Interfaz única:** todos los proveedores usan
  `POST {base_url}/chat/completions` compatible con OpenAI (Gemini incluido).

### 3.2 Agente de atención y reservas (chat flotante)

```
Visitante (ChatFlotante.tsx)
   │  POST /ia/chat  {mensajes:[{rol, contenido}]}
   ▼
endpoints/ia.py :: chat_publico()
   │  sistema = base_conocimiento.SISTEMA_CHAT
   │           (evento, fechas, sede, tarifas, paquetes, reglas de
   │            reserva de 30 min, contactos — información oficial)
   │  historial: últimos 12 mensajes
   ▼
ia_router.consultar()  →  respuesta + proveedor usado
   ▼
{respuesta, proveedor, modelo} → burbuja del chat
```

Reglas del agente (en `base_conocimiento.py`): solo responde con la base
de conocimiento, no inventa precios, invita a reservar / dejar contacto,
nunca pide datos sensibles y ofrece WhatsApp como alternativa. Si la IA
falla, el widget muestra el fallback a WhatsApp.

### 3.3 Agente de clasificación de leads

```
Ejecutivo (panel) → POST /ia/clasificar-lead {lead_id, notas, aplicar}
   ▼
prompt_clasificacion(notas)  →  el modelo responde SOLO JSON:
{estado_sugerido, prioridad_sugerida, proxima_accion, justificacion}
   ▼
validación: los valores se contrastan con los enums reales
(EstadoLead / PrioridadLead); valores inválidos se descartan
   ▼
¿aplicar=true? → lead_service.actualizar_lead() + cambiar_estado()
   (registra actividad tipo cambio_estado con la justificación)
   ▼
{...sugerencia, aplicado: true|false, proveedor}
```

La decisión final siempre es humana: `aplicar` lo confirma el usuario.

### 3.4 Agente de redacción asistida

```
Ejecutivo (panel) → POST /ia/redactar {empresa_id, tipo, canal, contexto_extra}
   ▼
prompt_redaccion(...) → borrador del mensaje (invitación/seguimiento/nutrición)
   ▼
{contenido, proveedor, modelo}
   ▼
El ejecutivo revisa → envía por POST /comunicaciones con contenido_override
```

---

## 4. Flujo de los workflows de n8n

Los tres flujos están en `n8n/` (importables: n8n → Workflow → Import
from File). Diseño común: nombre `EMC · NN · …`, notas adhesivas 📌
numeradas por etapa, nodos con nombres descriptivos y conexiones
verificadas automáticamente (toda conexión apunta a un nodo existente,
todo nodo es alcanzable desde el disparador).

### 4.1 Flujo 01 — Envío de comunicaciones (`01-comunicaciones-envio.json`)

```
FastAPI (comunicacion_service.enviar_comunicacion)
   │  POST http://localhost:5678/webhook/emc-comunicacion
   │  body: {comunicacion_id, canal, destino, contenido, empresa, contacto, evento}
   ▼
[Webhook "Solicitud de envío"]
   ▼
[IF "¿Canal email?"] ── sí ──► [Gmail "Enviar por Gmail"] ──┐
   │                                                        │
   └── no ──► [HTTP "Enviar por WhatsApp"                   │
              POST graph.facebook.com/.../messages] ────────┤
                                                            ▼
                                              [Respond "Respuesta OK"]
                                                            │
FastAPI recibe 200 → marca la comunicación "enviada" ◄──────┘
(si el flujo falla, FastAPI la marca "error")
```

Credenciales: Gmail OAuth2 en el nodo de Gmail; `httpHeaderAuth`
(`Authorization: Bearer <WHATSAPP_TOKEN>`) en el nodo de WhatsApp, con
`WHATSAPP_PHONE_NUMBER_ID` como variable de entorno.

### 4.2 Flujo 02 — Liberación de reservas expiradas (`02-liberacion-reservas.json`)

```
[Schedule "Cada 5 minutos"]
   ▼
[HTTP "Autenticar en la API"]  POST /api/v1/auth/login (form: admin)
   ▼                            → {access_token}
[HTTP "Liberar reservas expiradas"]
   POST /api/v1/reservas/liberar-expiradas (Bearer)
   ▼
{"reservas_liberadas": n}
```

El backend ya libera los bloqueos cada 60 s con su tarea interna; este
flujo es un respaldo auditable (n8n conserva el historial de ejecuciones).

### 4.3 Flujo 03 — Reporte diario de ocupación (`03-reporte-ocupacion-diario.json`)

```
[Schedule "Todos los días 08:00" (America/La_Paz)]
   ▼
[HTTP "Obtener disponibilidad"]  GET /api/v1/publico/stands
   ▼
[Code "Resumir ocupación"]  agrupa por estado, calcula % ocupado
   ▼
[Gmail "Enviar reporte por Gmail"]  a $EMC_ADMIN_EMAIL
```

Variables de entorno de n8n: `EMC_API_URL`, `EMC_ADMIN_EMAIL`,
`EMC_ADMIN_PASSWORD`, `WHATSAPP_PHONE_NUMBER_ID` (ver `n8n/README.md`).

---

## 5. Migraciones de base de datos

| Migración | Archivo | Contenido |
|---|---|---|
| `0001_esquema_inicial` | `backend/alembic/versions/0001_esquema_inicial.py` | 15 tablas: usuarios, empresas, contactos, leads, zonas, stands, paquetes, paquete_stand, reservas, plantillas, campanas, comunicaciones, actividades, documentos, notificaciones (UUID, FKs con ondelete, CHECK de estados, índices) |
| `0002_soft_delete` | `…/0002_soft_delete.py` | Columna `activo` en empresas y leads |
| `0003_comunicaciones_campana` | `…/0003_comunicaciones_campana.py` | Columna `campana_id` en comunicaciones (trazabilidad de campañas) |

---

## 6. Inventario de archivos del proyecto

### 6.1 Movidos (reestructura monorepo, Fase 0)

- `src/`, `public/`, `astro.config.mjs`, `package.json`,
  `package-lock.json`, `tsconfig.json` → `frontend/` (212 archivos,
  historial preservado con `git mv`).

### 6.2 Archivos editados

| Archivo | Cambio |
|---|---|
| `README.md` | Stack consolidado (FastAPI/PostgreSQL/n8n), estructura monorepo, instalación, estado por fases |
| `AGENTS.md` | Compatibilidad Astro/FastAPI/PostgreSQL (se eliminó Supabase) |
| `.env.example` | Variables de BD, JWT, IA multi-proveedor, n8n, almacenamiento, frecuencia |
| `.gitignore` | Python, `backend/storage/` |
| `docs/11-decisiones-tecnicas.md` | Decisión 3 (Supabase) marcada como superada |
| `docs/12-seguridad-y-privacidad.md` | Variables de entorno alineadas al stack real |
| `frontend/src/components/InteractivePlano.tsx` | Disponibilidad en tiempo real (`GET /publico/stands`) + formulario de reserva (`POST /publico/reservas`) |
| `frontend/src/pages/index.astro` | Incorpora el chat flotante |

### 6.3 Archivos creados — backend (37 + 3 migraciones + 2 scripts)

```
backend/Dockerfile · requirements.txt · alembic.ini · .dockerignore
backend/alembic/env.py · script.py.mako · versions/0001…0003_*.py
backend/app/main.py
backend/app/core/config.py · database.py · security.py
backend/app/api/deps.py · v1/router.py
backend/app/api/v1/endpoints/: health, auth, usuarios, perfil, empresas,
  leads, actividades, inventario, reservas, notificaciones, plantillas,
  comunicaciones, campanas, ia, publico
backend/app/models/: base, enums, usuario, empresa, lead, stand, paquete,
  reserva, comunicacion, actividad, documento, notificacion
backend/app/schemas/: usuario, empresa, lead, inventario, reserva,
  comunicacion, ia
backend/app/services/: usuario_service, empresa_service, lead_service,
  inventario_service, reserva_service, notificacion_service,
  plantilla_service, comunicacion_service, campana_service, importador,
  ia_router, base_conocimiento
backend/scripts/seed_admin.py · seed_inventario.py
```

### 6.4 Archivos creados — frontend

```
frontend/src/pages/panel.astro
frontend/src/styles/panel.css
frontend/src/components/ChatFlotante.tsx
frontend/src/components/panel/PanelApp.tsx · panelApi.ts
frontend/src/components/panel/vistas/comun.tsx · Dashboard.tsx · Stands.tsx
  · CRM.tsx · Operacion.tsx · Comunicacion.tsx
frontend/Dockerfile · .dockerignore
```

### 6.5 Otros

```
docker-compose.yml            (db, api, frontend, n8n, minio)
n8n/01-comunicaciones-envio.json · 02-liberacion-reservas.json
    · 03-reporte-ocupacion-diario.json · README.md
docs/13-informe-tecnico.md    (este documento)
docs/14-guia-de-usuario.md
```

---

## 7. Verificación aplicada

- Sintaxis Python (`py_compile`) de los 52 archivos del backend.
- Resolución de imports internos del backend y relativos del frontend.
- Balance sintáctico de los componentes TSX.
- Validador propio de n8n: conexiones válidas, nodos alcanzables desde el
  disparador, nodos intermedios con salida, nombres únicos.
- Pendiente de verificación en entorno real (requiere Docker/dependencias):
  `npm run build`, `alembic upgrade head`, pruebas de extremo a extremo.
