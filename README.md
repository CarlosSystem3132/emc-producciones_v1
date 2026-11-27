# EMC Producciones — Plataforma Comercial Inteligente

Plataforma web para gestionar la comercialización de stands, paquetes,
reservas, empresas expositoras, oportunidades comerciales y reportes de la
**Expo Inmobiliaria y Construcción EMC El Alto 2027**.

## Objetivo

Centralizar y automatizar el proceso comercial de EMC Producciones para
alcanzar el 100% de ocupación de stands interiores y espacios exteriores
destinados a maquinaria pesada.

## Estado actual

El frontend público ya fue reconstruido en Astro y se encuentra operativo.

La Fase 0 (fundación) está completa: estructura monorepo, esqueleto del
backend FastAPI con Alembic, Docker Compose con PostgreSQL, n8n y MinIO,
y variables de entorno centralizadas.

La Fase 1 (núcleo de datos y acceso) está completa: 15 tablas según
`docs/04`, migración inicial de Alembic, autenticación JWT con roles
(admin / ejecutivo / presidencia), gestión de usuarios por el administrador
y edición del perfil propio del ejecutivo.

La Fase 2 (CRM comercial) está completa: empresas y contactos con
detección de duplicados (razón social, correo y WhatsApp), leads con
estados comerciales y trazabilidad de actividades, visibilidad por rol
(cada ejecutivo solo ve su cartera) e importación de base de clientes
en Excel/CSV con asignación automática al ejecutivo importador.

La Fase 3 (inventario y reservas) está completa: zonas, stands y
paquetes gestionados por el administrador; plano interactivo conectado
a la base de datos con disponibilidad en tiempo real; formulario de
registro y reserva público; motor de reservas con bloqueo temporal de
30 minutos, extensión única (30/60 min), venta, cancelación y liberación
automática de bloqueos vencidos; notificaciones al ejecutivo.

La Fase 4 (paneles) está completa: panel comercial responsivo en `/panel`
con login JWT, dashboard con métricas y gráficos (donut de ocupación,
barras por zona y pipeline de leads), inventario de stands con **vista de
tabla y vista gráfico**, gestión de equipo (admin), empresas, leads,
reservas (confirmar/extender/vender/cancelar) y notificaciones, más
reportes de avance por zona. Se adapta a móvil con menú deslizable.

La Fase 5 (comunicación comercial) está completa: plantillas con
variables `{{…}}` y vista previa, registro de comunicaciones con control
de frecuencia por destino, envíos vía n8n (Gmail / WhatsApp Cloud API)
con callback de estados, generación de propuestas PDF personalizadas y
campañas por segmento con aprobación humana obligatoria, límite diario
y trazabilidad.

La Fase 6 (inteligencia comercial) está completa: router de IA
multi-proveedor con fallback automático por cuota diaria (Gemini, Groq,
OpenRouter, Mistral y DeepSeek), chat flotante público 24/7 con base de
conocimiento oficial del evento, clasificación asistida de leads y
redacción asistida de comunicaciones — siempre con validación humana.
Incluye 3 flujos n8n exportables y organizados en `n8n/` (envío de
comunicaciones, liberación de reservas y reporte diario de ocupación).

La Fase 7 (agentes de IA gestionables) está completa: los 4 agentes
(estrategia, prospección, difusión y registro web) se configuran desde el
panel del admin (objetivo, meta, reglas, prompt, modo automático o con
confirmación humana). Flujo coordinado por estrategia aprobada, prospección
de empresas con reparto equitativo entre ejecutivos, envíos con cola de
aprobación del ejecutivo, plantillas con editor visual de campos (sin
sintaxis técnica) y plantillas personales para ejecutivos, notificaciones
multi-canal (panel + correo + WhatsApp según datos del ejecutivo) y línea
de tiempo de seguimiento por empresa. Ver `docs/15-agentes-ia.md`.

Ajustes finales: el chat público responde automáticamente con las
**preguntas frecuentes que registra el administrador** y con la
disponibilidad real de stands (solo consulta la IA si no hay coincidencia),
el formulario de reserva tiene la paleta de colores del sitio, el plano
gráfico de los paneles replica el estilo del plano web, y hay datos de
ejemplo (4 ejecutivos, 5 empresas, plantillas y FAQ). Registro completo
del avance y punto de continuación en `docs/16-avance-del-proyecto.md`.

El proyecto debe incorporar progresivamente:

- Autenticación y roles.
- Base de datos central.
- Panel de administrador.
- Panel de ejecutivos de ventas.
- Gestión de ejecutivos.
- Perfil y datos de contacto del ejecutivo.
- Carga de base de clientes por ejecutivo.
- CRM comercial.
- Gestión de stands y paquetes.
- Plano interactivo conectado a base de datos.
- Formulario de registro y reserva.
- Bloqueo temporal de stands.
- Chat flotante.
- Notificaciones.
- Propuestas PDF.
- Campañas por Gmail y WhatsApp.
- Agentes de IA.
- Reportes comerciales.

## Stack técnico

- Frontend: Astro, TypeScript, Tailwind CSS o CSS modular
- Backend: Python, FastAPI
- Base de datos: PostgreSQL, SQLAlchemy 2.0, Alembic, Pydantic v2
- Autenticación: JWT + OAuth2
- Contenedores: Docker y Docker Compose
- Automatizaciones: n8n
- IA: DeepSeek API
- Correo: Gmail API
- WhatsApp: WhatsApp Cloud API
- Almacenamiento: MinIO (compatible S3)
- Control de versiones: Git

## Estructura del proyecto

```text
emc-producciones/
├── AGENTS.md
├── README.md
├── docs/                  # Documentación funcional y técnica
├── frontend/              # Web pública y paneles (Astro)
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── layouts/
│   │   ├── pages/
│   │   └── styles/
│   ├── astro.config.mjs
│   └── package.json
├── backend/               # API (FastAPI + SQLAlchemy + Alembic)
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── alembic/
│   ├── alembic.ini
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml     # PostgreSQL, API, frontend, n8n, MinIO
└── .env.example
```

## Instalación

Con Docker (recomendado):

```bash
cp .env.example .env   # completar valores

docker compose up --build
```

Servicios:

- Frontend: http://localhost:4321
- API (Swagger): http://localhost:8000/docs
- n8n: http://localhost:5678
- MinIO: http://localhost:9001

Tras el primer arranque, crear el esquema y el administrador inicial:

```bash
docker compose exec api alembic upgrade head
docker compose exec api python scripts/seed_admin.py --email admin@emc.bo
docker compose exec api python scripts/seed_inventario.py   # 52 stands del plano
docker compose exec api python scripts/seed_agentes.py      # agentes de IA base
docker compose exec api python scripts/seed_demo.py         # datos de ejemplo
```

Desarrollo local sin Docker (solo frontend):

```bash
cd frontend
npm install
npm run dev
```

## Variables de entorno

Copiar `.env.example` a `.env` y completar las variables requeridas.

Nunca subir el archivo `.env` al repositorio.

## Documentación

Toda la documentación funcional y técnica se encuentra en la carpeta `docs/`.
Guías de uso y pruebas:

- `docs/17-guia-de-usuario-por-roles.md` — uso por rol (admin, ejecutivo, presidencia, visitante).
- `docs/18-pruebas-visuales.md` — 15 pruebas visuales paso a paso desde el frontend.
- `docs/19-guia-tecnica-flujos.md` — traza técnica: frontend → endpoint → archivo → validación → respuesta.
- `docs/20-pruebas-cmd.md` — pruebas por línea de comandos (curl para cmd) de todas las funcionalidades.
- `docs/21-pruebas-n8n.md` — pruebas de los flujos n8n desde cmd.
- `docs/22-configuracion-n8n.md` — configuración de n8n: importación, credenciales, variables.
- `docs/23-despliegue-local-y-nube-gratis.md` — despliegue local y en la nube gratuita + validación del flujo registro/reserva.
- `docs/24-documento-para-desarrollador.md` — **documento maestro autocontenido** para el desarrollador: todo el proyecto + despliegue en un solo documento.

## Reglas de desarrollo

- No reconstruir la página web existente.
- Analizar primero el código fuente Astro existente.
- Reutilizar la estructura y diseño actual.
- Agregar únicamente los módulos faltantes.
- Mantener el código modular, tipado y documentado.
- Usar Git para controlar cada cambio.