# DOCUMENTO MAESTRO PARA EL DESARROLLADOR — EXPOINCO 2027

> **Este documento es autocontenido.** Contiene toda la información
> necesaria para entender, desplegar y mantener la plataforma, sin necesidad
> de leer ningún otro archivo del proyecto. Los demás documentos de `docs/`
> son lectura complementaria opcional.
>
> Proyecto: plataforma comercial de **EMC Producciones** para la
> **Expo Inmobiliaria y Construcción Internacional EMC — EXPOINCO 2027**.

---

# 1. QUÉ ES ESTE PROYECTO

Plataforma web comercial para vender stands y paquetes de auspicio de la
feria **EXPOINCO 2027** (21, 22 y 23 de abril de 2027 · Polideportivo
Héroes de Octubre, El Alto, La Paz - Bolivia).

**Meta comercial:** 100% de ocupación antes de abril de 2027.

**Datos comerciales clave (se usan en todo el sistema):**
- 52 stands interiores modulares de **9 m² (3 × 3 m)** a **$us 98/m²**
  (stand completo = **$us 882**). Espacios exteriores para maquinaria
  pesada (se crean desde el panel).
- Paquetes de auspicio: **ORO $us 2.500** (stand 9 m² preferencial),
  **PLATINO $us 4.500** (stand 18 m², el más vendido),
  **DIAMANTE $us 7.500** (isla 36 m²).
- Reserva web: el stand se **bloquea 30 minutos**; el ejecutivo puede
  extenderlo **una sola vez** (30 o 60 min); si expira, el stand se libera
  solo. Flujo de estado del stand: `disponible → bloqueado_temporal →
  reservado → vendido` (o `expirado`/`cancelado`).

**Roles del sistema:** `admin` (todo), `ejecutivo` (su cartera),
`presidencia` (solo lectura), más el **visitante** de la web pública.

---

# 2. STACK TÉCNICO

| Capa | Tecnología |
|---|---|
| Frontend web pública + paneles | **Astro 5 + React 19 + TypeScript** (Tailwind/ CSS propio) |
| Backend (API REST) | **Python 3.12 + FastAPI** |
| Base de datos | **PostgreSQL 16** con **SQLAlchemy 2.0** y migraciones **Alembic** |
| Validaciones | **Pydantic v2** |
| Autenticación | **JWT** (HS256) con roles |
| Automatizaciones | **n8n** (correos Gmail, WhatsApp Cloud API, reportes) |
| Inteligencia artificial | **Router multi-proveedor**: Gemini, Groq, OpenRouter, Mistral, DeepSeek (fallback automático por cuota diaria) |
| Generación de PDF | **reportlab** (propuestas comerciales) |
| Almacenamiento | **MinIO** (S3-compatible) / disco local `STORAGE_DIR` |
| Contenedores | **Docker + Docker Compose** |

---

# 3. ESTRUCTURA DEL REPOSITORIO

```
emc-producciones/
├── docker-compose.yml        # Orquesta: db, api, frontend, n8n, minio
├── .env.example              # TODAS las variables de entorno documentadas
├── README.md
├── frontend/                 # Web pública + panel (Astro)
│   ├── src/pages/index.astro          # Web pública
│   ├── src/pages/panel.astro          # Panel admin/ejecutivo (/panel)
│   ├── src/components/InteractivePlano.tsx  # Plano interactivo + formulario de reserva
│   ├── src/components/ChatFlotante.tsx      # Chat público con IA/FAQ
│   ├── src/components/panel/               # Todo el panel (login, vistas)
│   └── src/styles/panel.css                 # Estilos del panel
├── backend/                  # API FastAPI
│   ├── app/main.py                      # Punto de entrada + tarea de liberación de reservas
│   ├── app/core/                        # config.py (env), database.py, security.py (JWT/bcrypt)
│   ├── app/models/                      # 17 modelos ORM (tablas)
│   ├── app/schemas/                     # Esquemas Pydantic (entradas/salidas JSON)
│   ├── app/api/v1/endpoints/            # 16 archivos de endpoints (una ruta por módulo)
│   ├── app/services/                    # Lógica de negocio (reservas, agentes IA, FAQ, etc.)
│   ├── alembic/versions/                # Migraciones 0001-0005
│   ├── scripts/                         # Seeds (datos iniciales)
│   └── requirements.txt                 # Dependencias Python
├── n8n/                      # 3 workflows exportables + README
│   ├── 01-comunicaciones-envio.json     # Envía correos/WhatsApp + notificaciones
│   ├── 02-liberacion-reservas.json      # Cada 5 min libera bloqueos vencidos
│   └── 03-reporte-ocupacion-diario.json # Reporte diario por correo
└── docs/                     # 24 documentos (este es el 24)
```

---

# 4. ARQUITECTURA

```
Navegador (web pública /panel)
   │  JSON sobre HTTP + Bearer token
   ▼
Frontend Astro (puerto 4321)
   │
   ▼
API FastAPI (puerto 8000)  ──────────────►  Router IA (Gemini→Groq→…)
   │            │                                ▲ fallback por cuota
   ▼            ▼                                │
PostgreSQL   n8n (puerto 5678) ──────► Gmail / WhatsApp Cloud API
(puerto5432)     │
   ▲             └──► reportes, liberación de reservas
   └── MinIO (almacenamiento de PDF)
```

- **FastAPI** contiene TODA la lógica de negocio; n8n solo ejecuta envíos
  y tareas programadas (nunca lógica crítica).
- **PostgreSQL** es la única fuente de verdad.
- La **IA nunca toma decisiones críticas sola**: campañas, ventas y
  estrategias requieren aprobación humana (configurable por acción).

---

# 5. REQUISITOS PREVIOS

- **Docker + Docker Compose** instalados (Windows: Docker Desktop;
  Linux: `curl -fsSL https://get.docker.com | sh`).
- Git (opcional, para clonar).
- Cuentas/API keys (opcionales, ver §8): al menos **una clave de IA**
  (Gemini es la más fácil de obtener gratis).
- Correo Gmail (para envíos vía n8n) y/o cuenta WhatsApp Cloud API (Meta).

---

# 6. DESPLIEGUE EN LOCAL (paso a paso)

```bash
# 1. Obtener el proyecto
git clone https://github.com/CarlosSystem3132/emc-producciones.git
cd emc-producciones            # (o descomprimir el ZIP)

# 2. Variables de entorno
cp .env.example .env
# Editar .env y completar MÍNIMO:
#   POSTGRES_PASSWORD=***
#   JWT_SECRET=***
#   GEMINI_API_KEY=*** gratuito)

# 3. Levantar todo (PostgreSQL, API, web, n8n, MinIO)
docker compose up -d --build

# 4. Crear esquema de BD e iniciales (en este orden)
docker compose exec api alembic upgrade head
docker compose exec api python scripts/seed_admin.py --email admin@emc.bo --password ***
docker compose exec api python scripts/seed_inventario.py   # 52 stands
docker compose exec api python scripts/seed_agentes.py      # 4 agentes IA
docker compose exec api python scripts/seed_demo.py         # 4 ejecutivos + 5 empresas + plantillas + FAQ
```

**Servicios:**

| Servicio | URL | Credenciales |
|---|---|---|
| Web pública | http://localhost:4321 | — |
| **Panel** | http://localhost:4321/panel | `admin@emc.bo` / `Admin12345` |
| API / Swagger | http://localhost:8000/docs | token del login |
| n8n | http://localhost:5678 | la que crees al entrar |
| MinIO | http://localhost:9001 | `MINIO_ROOT_USER/PASSWORD` del .env |

Ejecutivos demo: `ana.perez@emc.bo`, `carlos.rojas@emc.bo`,
`maria.condori@emc.bo`, `luis.fernandez@emc.bo` — contraseña `demo12345`.

**Comandos útiles:**
```bash
docker compose logs -f api          # ver logs del backend
docker compose restart api          # reiniciar tras cambios de código
docker compose exec api bash        # terminal dentro del backend
docker compose exec db pg_dump -U emc_user emc_producciones > respaldo.sql   # respaldo
```

---

# 7. MIGRACIONES Y DATOS INICIALES

| Comando | Qué hace |
|---|---|
| `docker compose exec api alembic upgrade head` | Aplica TODAS las migraciones pendientes (0001: 15 tablas · 0002: soft delete · 0003: campañas en comunicaciones · 0004: agentes/estrategias/configuraciones/aprobaciones · 0005: FAQ) |
| `python scripts/seed_admin.py --email X --password Y` | Crea el administrador (idempotente) |
| `python scripts/seed_inventario.py` | Crea las 6 zonas + 52 stands del plano oficial (códigos `ST-01`…`ST-52`) |
| `python scripts/seed_agentes.py` | Crea los 4 agentes de IA con objetivo/meta/reglas/prompt por defecto + configuraciones |
| `python scripts/seed_demo.py` | Datos de ejemplo: 4 ejecutivos, 5 empresas con contactos/leads, 5 plantillas, 8 preguntas frecuentes |

**Regla de migraciones:** tras cambiar modelos, generar migración con
`docker compose exec api alembic revision --autogenerate -m "texto"` y
revisarla antes de aplicar.

---

# 8. VARIABLES DE ENTORNO (todas)

Copia `.env.example` → `.env`. Nunca subir `.env` al repositorio.

## Base de datos
| Variable | Descripción | Ejemplo |
|---|---|---|
| `POSTGRES_USER` | Usuario de PostgreSQL | `emc_user` |
| `POSTGRES_PASSWORD` | Contraseña de PostgreSQL (**cambiar**) | `unacontraseñalarga` |
| `POSTGRES_DB` | Base de datos | `emc_producciones` |
| `DATABASE_URL` | URL de conexión (Compose la sobreescribe hacia `db`) | `postgresql://emc_user:***@localhost:5432/emc_producciones` |

## Seguridad / API
| Variable | Descripción |
|---|---|
| `ENVIRONMENT` | `desarrollo` / `produccion` |
| `JWT_SECRET` | Secreto de firmado JWT (**cambiar, valor aleatorio largo**) |
| `JWT_ALGORITHM` | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Vigencia del token (60) |
| `CORS_ORIGINS` | Orígenes permitidos separados por coma |

## IA (router multi-proveedor — el orden define prioridad)
| Variable | Descripción |
|---|---|
| `IA_ORDEN` | `gemini,groq,openrouter,mistral,deepseek` |
| `IA_LIMITE_DIARIO` | Límite interno por proveedor (0 = sin límite) |
| `GEMINI_API_KEY` / `GROQ_API_KEY` / `OPENROUTER_API_KEY` / `MISTRAL_API_KEY` / `DEEPSEEK_API_KEY` | Claves (se activa solo el proveedor con clave) |
| `IA_MODELO_GEMINI` etc. | Modelo por proveedor |
| `SERPAPI_API_KEY` / `GOOGLE_PLACES_API_KEY` / `TAVILY_API_KEY` | **Prospección** (Agente 2): cualquiera activa la búsqueda automática de empresas; sin ellas funciona en modo asistido |

## Comunicaciones
| Variable | Descripción |
|---|---|
| `N8N_WEBHOOK_COMUNICACION` | URL del webhook de n8n para enviar correos/WhatsApp (`http://localhost:5678/webhook/emc-comunicacion`); vacío = los envíos quedan `pendiente` |
| `CALLBACK_TOKEN` | Token del header `X-Emc-Token` para el callback de n8n |
| `MIN_HORAS_ENTRE_ENVIOS` | Control de frecuencia (24) |
| `STORAGE_DIR` | Carpeta de PDFs generados (`./storage`) |

## Integraciones (para cuando se activen)
| Variable | Descripción |
|---|---|
| `GMAIL_CLIENT_ID/SECRET/REFRESH_TOKEN` | Gmail API directa (opcional; n8n usa OAuth2 propio) |
| `WHATSAPP_TOKEN` / `WHATSAPP_PHONE_NUMBER_ID` / `WHATSAPP_VERIFY_TOKEN` | WhatsApp Cloud API |
| `N8N_WEBHOOK_URL` | URL base de n8n |
| `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` | Almacenamiento |
| `VITE_API_URL` | URL de la API que usa el frontend (`http://localhost:8000/api/v1`) |

## Variables del contenedor n8n (en docker-compose.yml, servicio n8n)
`EMC_API_URL=http://api:8000`, `EMC_ADMIN_EMAIL`, `EMC_ADMIN_PASSWORD`
(admin para los flujos programados), `WHATSAPP_PHONE_NUMBER_ID`,
`N8N_BLOCK_ENV_ACCESS_IN_NODE="false"`.

---

# 9. DESPLIEGUE EN LA NUBE (gratuito)

## Opción A (recomendada) — VM gratuita con todo (incluye n8n 24/7)

1. **Oracle Cloud Free Tier** → crear VM Ubuntu (Always Free).
2. Instalar Docker: `curl -fsSL https://get.docker.com | sh`.
3. Subir el proyecto (git/scp) → `cp .env.example .env` con secretos
   fuertes → `docker compose up -d --build` → seeds (§6 paso 4).
4. HTTPS público con **Cloudflare Tunnel**:
   ```bash
   docker run -d --name tunnel cloudflare/cloudflared:latest tunnel --no-autoupdate --url http://frontend:4321
   docker logs tunnel 2>&1 | grep trycloudflare   # URL pública https://...
   ```
   Para los webhooks (WhatsApp/n8n): segundo túnel hacia `http://api:8000`
   y apuntar `N8N_WEBHOOK_COMUNICACION` a esa URL pública.

## Opción B (híbrida, piezas sueltas)

Frontend en **Vercel/Netlify** (gratis) + API en **Render** (gratis,
duerme sin tráfico) + PostgreSQL en **Neon** (gratis) + n8n en tu PC
(no hay n8n cloud gratis). En Render: Build `pip install -r
backend/requirements.txt`, Start `uvicorn app.main:app --host 0.0.0.0
--port $PORT`, y `DATABASE_URL` de Neon (ejecutar migraciones desde tu PC
apuntando a esa URL antes).

**Producción — checklist:** cambiar `POSTGRES_PASSWORD`, `JWT_SECRET`,
contraseñas de admin/n8n; `CORS_ORIGINS` con el dominio público; respaldos
de PostgreSQL programados; no exponer los puertos de BD/MinIO a internet.

---

# 10. FLUJOS DE NEGOCIO PRINCIPALES

## 10.1 Reserva desde la web (flujo más importante)
1. Visitante elige stand en el **plano** (`/` → sección «Elige tu
   ubicación») y envía el formulario → `POST /api/v1/publico/reservas`.
2. Backend (`reserva_service.crear_reserva_web`): valida stand disponible
   (con bloqueo de fila), crea/reutiliza empresa + contacto + lead
   (`reserva_temporal`), asigna ejecutivo equitativo, crea la reserva
   `bloqueado` con **expiración +30 min**, marca el stand
   `bloqueado_temporal`.
3. **Notifica al ejecutivo**: panel + correo + WhatsApp (solo si el
   ejecutivo tiene `whatsapp` registrado).
4. **Agente 4** envía la invitación/bienvenida a la **empresa** por correo
   (modo `automatico`) o la deja en la cola **Aprobaciones** del ejecutivo
   (modo `confirmacion`) — configurable en el panel.
5. El ejecutivo **confirma** (→ `reservado`, se detiene el conteo), puede
   **extender** una vez, **vende** (→ `vendido`) o **cancela**. Si expira,
   una tarea de fondo libera el stand cada 60 s.

## 10.2 Agentes de IA (configurables en el panel → «Agentes IA»)
1. **Agente 1 · Estrategia**: admin define objetivo/meta/reglas → botón
   «Generar propuesta» → admin **aprueba** → estrategia vigente.
2. **Agente 2 · Prospección**: busca empresas (web/Google Maps con API
   key de búsqueda; sin key genera el plan), registra nombre+correo+
   teléfono y **reparte equitativamente** entre ejecutivos.
3. **Agente 3 · Difusión**: organiza invitación/propuesta/contrato según
   el estado de cada empresa; automático o con confirmación del ejecutivo.
4. **Agente 4 · Registro web**: ver §10.1.
Cada acción tiene modo `automatico`/`confirmacion` en «Configuración por
acción».

## 10.3 Chat público (botón 💬)
1. Preguntas frecuentes del admin (tabla `faq`) → respuesta **automática**
   sin IA; preguntas de disponibilidad → datos **reales** de la BD.
2. Si no hay coincidencia → IA (router multi-proveedor con fallback).

---

# 11. API — MAPA RÁPIDO

Todo bajo `http://localhost:8000/api/v1`. **Documentación interactiva:
`/docs`** (el candado usa el token del `POST /auth/login`).

| Módulo | Rutas principales | Auth |
|---|---|---|
| Auth | `POST /auth/login` (form), `GET /auth/me` | pública / token |
| Usuarios | `GET/POST/PATCH/DELETE /usuarios`, `POST /usuarios/{id}/restablecer-contrasena` | admin |
| Perfil | `GET/PATCH /perfil`, `POST /perfil/cambiar-contrasena` | token |
| Empresas | `GET/POST /empresas`, `POST /empresas/importar` (Excel/CSV), `GET /empresas/{id}`, `GET /empresas/{id}/seguimiento`, contactos CRUD | token (visibilidad por rol) |
| Leads | `GET/POST /leads`, `POST /leads/{id}/estado`, `POST /leads/{id}/asignar` | token |
| Actividades | `GET/POST /actividades` | token |
| Inventario | `/inventario/zonas`, `/inventario/stands`, `/inventario/paquetes` | token (escritura admin) |
| Reservas | `GET /reservas`, `POST /reservas/{id}/confirmar\|extender\|vender\|cancelar`, `POST /reservas/liberar-expiradas` | token |
| Notificaciones | `GET /notificaciones`, `POST /notificaciones/{id}/leer` | token |
| Plantillas | `GET/POST/PATCH/DELETE /plantillas`, `POST /plantillas/preview` | token (admin global, ejecutivo personales) |
| Comunicaciones | `POST /comunicaciones` (envía), `POST /comunicaciones/callback`, `POST /comunicaciones/propuestas` (PDF), `GET /comunicaciones/documentos/{id}/descargar` | token / callback con `X-Emc-Token` |
| Campañas | `POST /campanas`, `POST /campanas/{id}/aprobar\|enviar` | admin |
| IA | `POST /ia/chat` (público), `POST /ia/clasificar-lead`, `POST /ia/redactar`, `GET /ia/proveedores` | público / token |
| Agentes IA | `/agentes-ia/agentes`, `/agentes-ia/estrategia/generar`, `/agentes-ia/estrategias/{id}/aprobar\|rechazar`, `/agentes-ia/prospeccion/ejecutar`, `/agentes-ia/envios/organizar`, `/agentes-ia/envios/aprobaciones/...`, `/agentes-ia/configuraciones` | admin (algunas ejecutivo) |
| FAQ | `GET/POST/PATCH/DELETE /faq` | admin (escritura) |
| Público | `GET /publico/stands`, `GET /publico/paquetes`, `POST /publico/reservas`, `POST /publico/registro` | pública |

Ejemplo de login para obtener token:
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -d "username=admin@emc.bo&password=***"
# → {"access_token":"***","token_type":"bearer"}
```

---

# 12. n8N — INSTALACIÓN Y CONFIGURACIÓN (resumen)

1. n8n ya corre con Docker Compose (`http://localhost:5678`).
2. **Importar** los 3 JSON de `n8n/` (Workflows → Import from File).
3. **Variables** en el servicio n8n de `docker-compose.yml` (§8).
4. **Credenciales**:
   - **Gmail OAuth2**: Google Cloud Console → habilitar Gmail API →
     OAuth Client ID (Web) con redirect URI que muestra n8n → crear
     credencial «Gmail OAuth2 API» en n8n → asignarla a los nodos de Gmail.
   - **WhatsApp**: credencial «HTTP Header Auth» con
     `Authorization: Bearer <WHATSAPP_TOKEN>` → asignarla al nodo de
     WhatsApp; `WHATSAPP_PHONE_NUMBER_ID` en variables.
5. **Activar** los workflows (interruptor Active).
6. Prueba rápida:
   ```bash
   curl -X POST http://localhost:5678/webhook/emc-comunicacion \
     -H "Content-Type: application/json" \
     -d "{\"comunicacion_id\":\"test\",\"canal\":\"email\",\"destino\":\"tucorreo@ejemplo.com\",\"contenido\":\"Prueba EXPOINCO\",\"empresa\":\"Test\",\"contacto\":\"Test\",\"evento\":\"EXPOINCO 2027\"}"
   ```
   ✅ Debe llegar el correo y responder `{"ok": true}`.

**Flujos:** 01 envía comunicaciones/notificaciones (webhook), 02 libera
reservas cada 5 min, 03 envía el reporte de ocupación diario 08:00.

---

# 13. PRUEBAS RÁPIDAS DE ACEPTACIÓN

1. **Web**: abre `/`, mueve el plano, clic en un stand → formulario con
   colores → envía una reserva con TU correo → ✅ correo de invitación +
   notificación al ejecutivo (panel).
2. **Panel**: entra como admin → Dashboard con métricas → Stands (tabla y
   gráfico estilo web) → Reservas (confirmar/extender/vender) →
   Agentes IA (generar y aprobar estrategia) → Preguntas frecuentes.
3. **Chat**: `¿Cuándo es el evento?` (respuesta instantánea), `¿Cuántos
   stands hay disponibles?` (datos reales), otra cosa (responde la IA).
4. **Cmd/API**: `curl http://localhost:8000/api/v1/salud/db` →
   `{"base_de_datos":"ok"}`.
Batería completa de pruebas: `docs/18` (visuales), `docs/20` (cmd),
`docs/21` (n8n).

---

# 14. MAPA DE CÓDIGO (dónde está cada cosa)

| Funcionalidad | Archivo principal |
|---|---|
| Modelos/tablas | `backend/app/models/` |
| Reglas de reserva (30 min, extensión, venta) | `backend/app/services/reserva_service.py` |
| Asignación equitativa de ejecutivos | `backend/app/services/asignacion_service.py` |
| Agentes IA 1-4 | `backend/app/services/agente_service.py` |
| Router IA multi-proveedor | `backend/app/services/ia_router.py` |
| Chat automático FAQ | `backend/app/services/faq_service.py` + `base_conocimiento.py` |
| Envíos de correo/WhatsApp + frecuencia | `backend/app/services/comunicacion_service.py` |
| Notificaciones multi-canal | `backend/app/services/notificacion_service.py` |
| Plantillas con variables | `backend/app/services/plantilla_service.py` |
| Importación de Excel/CSV | `backend/app/services/importador.py` |
| PDF de propuestas | `backend/app/services/comunicacion_service.py::generar_propuesta_pdf` |
| Endpoints (rutas) | `backend/app/api/v1/endpoints/` |
| Configuración (env) | `backend/app/core/config.py` |
| Plano interactivo + formulario | `frontend/src/components/InteractivePlano.tsx` |
| Chat flotante | `frontend/src/components/ChatFlotante.tsx` |
| Panel completo | `frontend/src/components/panel/` |
| Flujos n8n | `n8n/*.json` |
| Seeds de datos | `backend/scripts/seed_*.py` |

---

# 15. SOLUCIÓN DE PROBLEMAS

| Síntoma | Causa / solución |
|---|---|
| `docker compose up` falla por puertos | Otro servicio usa 4321/8000/5432/5678; cambia el mapeo en `docker-compose.yml` |
| Error de migración al iniciar | Ejecuta `alembic upgrade head`; revisa `docker compose logs api` |
| El chat no responde con IA | Falta una `*_API_KEY` en `.env` o cuotas agotadas (se reinician cada día); `GET /api/v1/ia/proveedores` muestra el estado |
| No llegan correos | n8n no configurado/activo o `N8N_WEBHOOK_COMUNICACION` vacío; las comunicaciones quedan `pendiente` |
| «429» al enviar comunicación | Control de frecuencia (24 h por destino) — es correcto |
| La campaña no envía | No está aprobada (aprobación humana obligatoria) |
| El panel no muestra datos | Token expirado (vuelve a entrar) o la API no está arriba (`/salud/db`) |
| El formulario del plano no envía | `VITE_API_URL` apunta mal o CORS no incluye el origen |

---

# 16. SEGURIDAD

- `.env` **nunca** se sube al repo ni se comparte.
- Cambiar por defecto: `POSTGRES_PASSWORD`, `JWT_SECRET`, contraseñas de
  admin/ejecutivos/n8n.
- Las API keys solo viven en `.env`; el frontend nunca las ve.
- Las decisiones críticas (ventas, campañas, estrategias) requieren
  aprobación humana.
- Respaldos: `docker compose exec db pg_dump -U emc_user emc_producciones > respaldo.sql`.

---

# 17. ESTADO ACTUAL Y PENDIENTES

**Completado (Fases 0-7):** web pública + plano en vivo, panel completo
(admin/ejecutivo/presidencia), CRM, inventario, reservas con bloqueo
automático, comunicación con plantillas visuales y PDF, campañas con
aprobación, agentes IA configurables, chat con FAQ, notificaciones
multi-canal, 3 flujos n8n, seeds y 24 documentos.

**Pendientes conocidos:**
1. API key de búsqueda web (SerpAPI/Google Places/Tavily) para la
   prospección automática del Agente 2 — el código está listo, solo falta
   la clave en `.env`.
2. Pruebas en vivo con correos reales (necesita n8n configurado).
3. Posibles mejoras: importar Excel desde el panel (hoy vía Swagger),
   edición de plantillas existentes, perfil de ejecutivo en el panel.

**Contacto de referencia del proyecto:** repositorio
`https://github.com/CarlosSystem3132/emc-producciones`.
