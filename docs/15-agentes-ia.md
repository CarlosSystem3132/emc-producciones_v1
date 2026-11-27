# Agentes de IA — flujo, configuración e integraciones

Documento de referencia de los 4 agentes de IA coordinados por estrategia
(requerimiento del 2026-11-27). Todo se gestiona desde el panel del
administrador (`/panel` → **Agentes IA**), sin tocar código.

---

## 1. Flujo general

```
ADMIN define objetivo / meta / reglas (panel → Agentes IA)
        │
        ▼
┌─ AGENTE 1 · ESTRATEGIA ─────────────────────────────────────┐
│ Analiza, investiga y genera una PROPUESTA de estrategia     │
│ (botón «Generar propuesta»). Estado: propuesta.             │
└──────────────┬──────────────────────────────────────────────┘
               │  ✅ el ADMIN aprueba (o rechaza)
               ▼
      estrategia aprobada = vigente para todos los agentes
               │
   ┌───────────┼──────────────────────────────┐
   ▼           ▼                              ▼
AGENTE 2    AGENTE 3                       AGENTE 4
PROSPECCIÓN DIFUSIÓN                       REGISTRO WEB
Busca        Organiza envíos                Procesa registros
empresas     (invitación /                  y reservas del
(web, redes, propuesta / contrato)          formulario público
Google       con plantillas.                → asigna ejecutivo
Maps).       Automático o con               → notifica
   │         confirmación del               → envía bienvenida
   │         ejecutivo (cola                según configuración
   │         Aprobaciones).                     │
   ▼              ▼                              ▼
REGISTRO +  ENVÍO / COLA DE              NOTIFICACIÓN al ejecutivo
DISTRIBUCIÓN  APROBACIONES               panel + correo + WhatsApp*
EQUITATIVA entre ejecutivos             (* WhatsApp solo si tiene número)
```

## 2. Los 4 agentes (tabla `agentes_ia`)

Cada agente tiene, editable desde el panel:

| Campo | Uso |
|---|---|
| Objetivo | Qué busca lograr el agente |
| Meta | Criterio de éxito medible |
| Reglas | Límites de operación (no inventar datos, respetar frecuencia…) |
| Prompt del sistema | Instrucciones internas para la IA |
| Modo | `automatico` o `confirmacion` |
| Estado | Activo / inactivo |

Semilla con valores por defecto: `python scripts/seed_agentes.py`.

## 3. Configuración por acción (tabla `configuraciones`)

Panel → **Agentes IA → Configuración por acción**. Cada acción es
`automatico` o `confirmacion`:

| Clave | Acción |
|---|---|
| `distribucion_empresas` | Reparto equitativo de empresas a ejecutivos |
| `envio_invitacion` | Envío de invitaciones |
| `envio_propuesta` | Envío de propuestas |
| `envio_contrato` | Envío de contratos |
| `envio_registro_web` | Bienvenida al registrarse desde la web |
| `estrategia_activa` | Estrategia aprobada vigente (se fija sola al aprobar) |

- **automatico**: la acción se ejecuta sola.
- **confirmacion**: la acción queda en cola:
  - envíos → panel del ejecutivo (sección **Aprobaciones**).
  - distribución → notificación al admin con el reparto propuesto; el
    admin asigna desde el panel (Empresas → editar ejecutivo).

## 4. Distribución equitativa

Regla: 6 empresas y 3 ejecutivos → 2 a cada uno. Implementada en
`backend/app/services/asignacion_service.py` (menor carga + rotación en
empate). La usan el Agente 2 (prospección), el Agente 4 (registro web) y
las reservas.

## 5. Notificaciones al ejecutivo

`notificacion_service.notificar_multicanal()`:
- **Panel** siempre.
- **Correo** al `correo_contacto` (o `email`).
- **WhatsApp** solo si el ejecutivo tiene `whatsapp` registrado.
- El envío real lo despacha n8n (flujo 01); sin n8n queda solo el panel.

## 6. Estado de seguimiento por empresa

`GET /api/v1/empresas/{id}/seguimiento` devuelve la línea de tiempo
unificada (actividades + comunicaciones + envíos por confirmar). Se
muestra en el panel al expandir la empresa (Empresas → Ver).

## 7. Prospección — integración pendiente (instrucciones)

El Agente 2 funciona en dos modos (ver
`backend/app/services/prospeccion_service.py`):

1. **Automático** — requiere una API key en `.env` (cualquiera):
   - `SERPAPI_API_KEY` — https://serpapi.com (plan gratis 100 búsquedas/mes;
     incluye Google Maps con `engine=google_maps`).
   - `GOOGLE_PLACES_API_KEY` — Google Cloud Console → habilitar *Places API*.
   - `TAVILY_API_KEY` — https://tavily.com (plan gratis).
2. **Asistido** — sin key: el agente genera el plan de búsqueda y el
   equipo registra los hallazgos con `POST /api/v1/empresas/importar`.

Para integrar otro proveedor: crear `buscar_<proveedor>()` devolviendo
`list[EmpresaProspeccion]` y añadirla en `buscar_empresas()`.

## 8. Endpoints nuevos (resumen)

| Método | Ruta | Rol | Función |
|---|---|---|---|
| GET/PATCH | `/api/v1/agentes-ia/agentes[/{id}]` | admin (edit) | Gestionar agentes |
| POST | `/api/v1/agentes-ia/estrategia/generar` | admin | Agente 1: propuesta |
| GET | `/api/v1/agentes-ia/estrategias` | auth | Listar propuestas |
| POST | `/api/v1/agentes-ia/estrategias/{id}/aprobar\|rechazar` | admin | Decisión humana |
| POST | `/api/v1/agentes-ia/prospeccion/ejecutar` | admin | Agente 2 |
| POST | `/api/v1/agentes-ia/envios/organizar` | admin/ejecutivo | Agente 3 |
| GET | `/api/v1/agentes-ia/envios/aprobaciones` | ejecutivo | Cola de confirmación |
| POST | `/api/v1/agentes-ia/envios/aprobaciones/{id}/aprobar\|rechazar` | ejecutivo | Resolver envío |
| GET/PUT | `/api/v1/agentes-ia/configuraciones[/{clave}]` | admin | Modos por acción |
| POST | `/api/v1/publico/registro` | público | Agente 4: registro web |
| GET | `/api/v1/empresas/{id}/seguimiento` | auth | Línea de tiempo |
