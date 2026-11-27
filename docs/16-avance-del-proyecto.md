# Avance del proyecto — registro de continuidad

> **Propósito de este documento:** registrar TODO lo desarrollado hasta la
> fecha para que cualquier sesión futura (u otro desarrollador) sepa
> exactamente desde dónde continuar. Actualizar al cerrar cada jornada.
>
> Última actualización: **2026-11-27** · Estado: **Fases 0–7 completadas**

---

## 1. Qué es este proyecto

Plataforma comercial de **EMC Producciones** para la **Expo Inmobiliaria y
Construcción Internacional EMC — EXPOINCO 2027** (21-23 de abril de 2027,
Polideportivo Héroes de Octubre, El Alto, Bolivia).

**Meta comercial:** 100% de ocupación de los 52 stands interiores (9 m²,
$us 98/m² = $us 882) y de los espacios exteriores de maquinaria pesada,
antes de abril de 2027. Paquetes de auspicio: Oro $us 2.500, Platino
$us 4.500, Diamante $us 7.500.

**Stack:** Astro + TypeScript (frontend) · FastAPI + SQLAlchemy 2 +
Alembic + PostgreSQL (backend) · Docker Compose · n8n (automatizaciones) ·
IA multi-proveedor (Gemini, Groq, OpenRouter, Mistral, DeepSeek) ·
MinIO (almacenamiento).

**Reglas del cliente (OBLIGATORIAS):**
- No instalar nada en el entorno del asistente sin aprobación.
- Entregar el proyecto como **ZIP** al final de cada fase; **NO hacer
  commits** ni push (el cliente gestiona Git desde su máquina).
- No reconstruir la web pública existente: integrar módulos sobre ella.

---

## 2. Estado por fases (todas completadas)

| Fase | Contenido | Estado |
|---|---|---|
| 0 · Fundación | Monorepo `frontend/`+`backend/`, Docker Compose (db, api, frontend, n8n, minio), stack consolidado a FastAPI/PostgreSQL (se eliminó Supabase) | ✅ |
| 1 · Núcleo de datos y acceso | 15 tablas (migración 0001), auth JWT + roles (admin/ejecutivo/presidencia), CRUD usuarios (solo admin), perfil propio, `seed_admin.py` | ✅ |
| 2 · CRM comercial | Empresas/contactos/leads/actividades, duplicados (razón social, correo, WhatsApp), importación Excel/CSV, visibilidad por rol, soft delete (migración 0002) | ✅ |
| 3 · Inventario y reservas | Zonas/stands/paquetes, semilla 52 stands, plano interactivo conectado a la API, formulario de reserva, motor de reservas (bloqueo 30 min, extensión única 30/60, venta, cancelación, liberación automática cada 60 s), notificaciones | ✅ |
| 4 · Paneles | Panel responsivo en `/panel` (login JWT, sidebar móvil), dashboard con donut/barras, stands con **vista tabla + vista gráfico**, gestión de equipo/empresas/leads/reservas/notificaciones, reportes por zona | ✅ |
| 5 · Comunicación | Plantillas con variables, control de frecuencia (24 h/destino), envíos vía n8n + callback, propuestas PDF (reportlab), campañas con aprobación humana + límite diario (migración 0003) | ✅ |
| 6 · Inteligencia IA | Router multi-proveedor con fallback por cuota diaria (`storage/uso_ia.json`), chat flotante 24/7, clasificación de leads, redacción asistida, 3 flujos n8n exportables | ✅ |
| 7 · Agentes gestionables | 4 agentes configurables desde el panel (objetivo/meta/reglas/prompt/modo), estrategia con aprobación humana, prospección con reparto equitativo, envíos con cola de aprobación, plantillas visuales + personales, notificaciones multi-canal, línea de tiempo de seguimiento (migración 0004) | ✅ |
| 7b · Ajustes finales | FAQ con respuestas automáticas sin IA (migración 0005), datos de ejemplo (4 ejecutivos, 5 empresas, plantillas, FAQ), formulario web con color, plano gráfico de paneles con estilo web, este documento | ✅ |

---

## 3. Cómo levantar el sistema

```bash
cp .env.example .env        # completar contraseñas y al menos una GEMINI_API_KEY
docker compose up --build
docker compose exec api alembic upgrade head            # migraciones 0001-0005
docker compose exec api python scripts/seed_admin.py --email admin@emc.bo
docker compose exec api python scripts/seed_inventario.py   # 52 stands
docker compose exec api python scripts/seed_agentes.py      # 4 agentes IA + config
docker compose exec api python scripts/seed_demo.py         # datos de ejemplo
```

Servicios: web `:4321` · panel `:4321/panel` · API/Swagger `:8000/docs` ·
n8n `:5678` · MinIO `:9001`.

---

## 4. Arquitectura y flujos clave

### 4.1 Flujo comercial principal

```
Web pública (plano + formulario / chat)
   │  POST /publico/reservas | /publico/registro
   ▼
Agente 4 (registro web): registra empresa → reparto equitativo del
ejecutivo → notificación panel + correo + WhatsApp (si tiene) →
bienvenida automática o por confirmación (config envio_registro_web)
   ▼
Panel ejecutivo: lead con estado → Agente 3 organiza envíos
(invitación → propuesta → contrato según estado; auto o cola
Aprobaciones) → venta → POST /reservas/{id}/vender
   ▼
Liberación automática de bloqueos vencidos (60 s + flujo n8n 02)
```

### 4.2 Flujo de agentes de IA (coordinado por estrategia)

1. **Agente 1 (estrategia)** — admin define objetivo/meta/reglas → botón
   "Generar propuesta" → admin aprueba → estrategia vigente.
2. **Agente 2 (prospección)** — busca empresas (SerpAPI/Google Places/
   Tavily — integración pendiente de API key; modo asistido sin key) →
   registra (nombre+correo+teléfono obligatorios) → reparte equitativo.
3. **Agente 3 (difusión)** — envíos por estado de empresa con plantillas
   (globales del admin o personales del ejecutivo) → auto o cola de
   aprobación del ejecutivo.
4. **Agente 4 (registro web)** — ver 4.1.

Router IA: `IA_ORDEN=gemini,groq,openrouter,mistral,deepseek` con
fallback automático por cuota diaria (429 → se marca agotado el día).

### 4.3 Chat público (sin gastar IA de más)

1. Intención "disponibilidad" → respuesta con datos REALES de la BD.
2. **FAQ del admin** (panel → Agentes IA → Preguntas frecuentes) →
   respuesta automática por emparejamiento de palabras clave.
3. Solo si no hay coincidencia → IA multi-proveedor.

### 4.4 Flujos n8n (carpeta `n8n/`, ver `n8n/README.md`)

- `01-comunicaciones-envio.json` — webhook → IF canal → Gmail/WhatsApp →
  respuesta al backend. **También despacha notificaciones a ejecutivos.**
- `02-liberacion-reservas.json` — cada 5 min libera bloqueos vencidos.
- `03-reporte-ocupacion-diario.json` — 08:00 resumen de ocupación por correo.

---

## 5. Inventario técnico rápido

- **Migraciones:** 0001 esquema (15 tablas) · 0002 soft delete ·
  0003 comunicaciones.campana_id · 0004 agentes/estrategias/configuraciones/
  aprobaciones/plantillas.ambito · 0005 faq.
- **Endpoints principales:** `/auth`, `/usuarios`, `/perfil`, `/empresas`
  (importar, seguimiento), `/leads`, `/actividades`, `/inventario`,
  `/reservas`, `/notificaciones`, `/plantillas`, `/comunicaciones`
  (propuestas PDF), `/campanas`, `/ia` (chat, clasificar, redactar),
  `/agentes-ia` (agentes, estrategia, prospección, envíos, configuraciones),
  `/faq`, `/publico` (stands, paquetes, reservas, registro).
- **Scripts:** `seed_admin.py`, `seed_inventario.py`, `seed_agentes.py`,
  `seed_demo.py`.
- **Documentación:** `docs/01`–`12` (requerimientos originales),
  `docs/13-informe-tecnico.md` (API/JSON/flujos), `docs/14-guia-de-usuario.md`,
  `docs/15-agentes-ia.md`, este documento `docs/16`.
- **Frontend:** web pública (`InteractivePlano.tsx` conectado a la API +
  formulario con color + `ChatFlotante.tsx`), panel (`PanelApp.tsx` +
  vistas: Dashboard, Stands tabla/gráfico estilo web, CRM con timeline,
  Operación, Comunicación con editor visual de plantillas, Agentes IA con
  FAQ, Aprobaciones).

---

## 6. Pendientes conocidos (continuar desde aquí)

1. **Integración de búsqueda web para el Agente 2:** falta la API key del
   cliente (SerpAPI / Google Places / Tavily). El código está listo y
   documentado en `backend/app/services/prospeccion_service.py`. Con solo
   agregar la key en `.env` queda activo; mientras tanto funciona en modo
   asistido (genera el plan de búsqueda).
2. **Pruebas en entorno real:** el cliente levanta el proyecto en su
   máquina (Docker). Cualquier error de `npm run build` o de la API debe
   reportarse para corregirlo (el asistente no puede instalar dependencias).
3. **Configurar n8n:** importar los 3 flujos, asignar credenciales Gmail y
   WhatsApp, definir `EMC_API_URL`, `EMC_ADMIN_EMAIL`, `EMC_ADMIN_PASSWORD`,
   `WHATSAPP_PHONE_NUMBER_ID`, y en el backend `N8N_WEBHOOK_COMUNICACION`.
4. **Fase de optimización (opcional, no iniciada):** reportes avanzados,
   pronóstico de ocupación, integración de pagos, firma digital,
   facturación (están en "alcance excluido" del documento 01).
5. **Ajustes menores sugeridos:** página de importación de Excel desde el
   panel (hoy se usa Swagger `/docs`), edición de plantillas existentes
   desde el panel (hoy crear/eliminar), selector de plantilla al enviar
   manualmente.

---

## 7. Decisiones relevantes (para no repetir discusiones)

- Stack consolidado a **FastAPI + PostgreSQL** (Supabase fue descartado,
  `docs/11` Decisión 3 marcada como superada).
- El plano web conserva datos estáticos como **fallback** si la API no
  responde (la web nunca se rompe).
- `stands.reserva_activa_id` es puntero sin FK (evita dependencia circular);
  la integridad la garantiza `reserva_service`.
- Notificaciones: panel siempre; correo y WhatsApp según datos del
  ejecutivo; sin WhatsApp → solo panel y correo.
- Modo por defecto de configuraciones: distribución `automatico`,
  envíos `confirmacion` (el admin los cambia desde el panel).
- Contraseñas demo de ejecutivos: `demo12345` (solo para pruebas).
