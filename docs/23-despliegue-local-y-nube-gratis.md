# Despliegue en LOCAL y en la NUBE GRATUITA

Guía para levantar la plataforma completa y ejecutar las pruebas, primero
en tu máquina y luego en la nube sin costo, para validar el
funcionamiento real (correos, WhatsApp, agentes de IA).

---

## PARTE A — Validación del flujo registro/reserva (realizada)

Se verificó el recorrido completo «cuando una empresa se registra o
reserva desde la web»:

| Paso | Qué pasa | Estado |
|---|---|---|
| 1 | La empresa se registra (empresa + contacto + lead + reserva con bloqueo de 30 min) | ✅ |
| 2 | Se asigna un ejecutivo de forma equitativa | ✅ |
| 3 | **El ejecutivo es notificado**: panel + correo + WhatsApp (solo si tiene número registrado; si no → panel + correo) | ✅ |
| 4 | **La empresa recibe la invitación/bienvenida por correo** al contacto registrado | ✅ |
| 5 | El modo del envío depende de la configuración `envio_registro_web`: `automatico` → el correo sale al instante; `confirmacion` → queda en **Aprobaciones** del ejecutivo y sale al aprobar | ✅ |

**Corrección aplicada durante la validación:** en el flujo de *reserva* la
variable del contacto no se pasaba al Agente 4 (el envío a la empresa
quedaba silenciado por un `try/except`). Ya está corregido
(`reserva_service.crear_reserva_web` pasa el contacto y evita la
notificación duplicada al ejecutivo). Tras actualizar el código, ejecuta:

```bash
docker compose exec api alembic upgrade head   # sin migraciones nuevas, por seguridad
```

**Cómo comprobarlo tú con correos reales:**
1. Configura n8n (ver `docs/22-configuracion-n8n.md`) y en `.env`:
   `N8N_WEBHOOK_COMUNICACION=http://localhost:5678/webhook/emc-comunicacion`.
2. En el panel → **Agentes IA → Configuración por acción** → pon
   `envio_registro_web` en **automatico**.
3. Desde la web registra una empresa con **tu correo real**.
4. ✅ Debes recibir el correo de invitación y, en el panel del ejecutivo
   asignado, la notificación (y su correo personal también).

---

## PARTE B — Despliegue en LOCAL

### B.1 Opción recomendada: Docker (todo incluido)

```bash
git clone <tu-repo> emc-producciones   # o descomprime el ZIP
cd emc-producciones
cp .env.example .env
# Edita .env: POSTGRES_PASSWORD, JWT_SECRET y al menos GEMINI_API_KEY
docker compose up --build

# En otra terminal, primera carga:
docker compose exec api alembic upgrade head
docker compose exec api python scripts/seed_admin.py --email admin@emc.bo --password ***
docker compose exec api python scripts/seed_inventario.py
docker compose exec api python scripts/seed_agentes.py
docker compose exec api python scripts/seed_demo.py
```

| Servicio | URL local |
|---|---|
| Web pública | http://localhost:4321 |
| Panel | http://localhost:4321/panel |
| API (Swagger) | http://localhost:8000/docs |
| n8n | http://localhost:5678 |
| MinIO | http://localhost:9001 |

### B.2 Opción ligera (sin Docker, solo para desarrollo del frontend)

```bash
cd frontend
npm install
npm run dev          # http://localhost:4321 (apunta VITE_API_URL a la API)
```
El backend requiere PostgreSQL local + `pip install -r backend/requirements.txt`
+ `uvicorn app.main:app --reload` desde `backend/`.

---

## PARTE C — Despliegue en la NUBE GRATUITA

### Opción 1 (RECOMENDADA) — Servidor gratuito «todo en uno»

Un solo servidor con Docker Compose (web + API + BD + n8n + MinIO) y HTTPS
gratuito. Es la única opción realmente gratuita que incluye **n8n**.

| Qué | Servicio gratuito | Notas |
|---|---|---|
| Servidor (24/7) | **Oracle Cloud Free Tier** (VM Always Free: VM.Standard.E2.1.Micro o Ampere A1) | Siempre gratis; requiere tarjeta para verificar |
| HTTPS + dominio | **Cloudflare Tunnel** (`cloudflared`) | Gratis, sin abrir puertos, dominio `*.trycloudflare.com` o tu dominio |
| Alternativas de servidor | Google Cloud Run (free tier limitado), Render.com (duerme tras inactividad), Fly.io (créditos), Railway (trial) | Ver limitaciones abajo |

**Pasos (Oracle Cloud + Cloudflare Tunnel):**

1. Crea la cuenta en cloud.oracle.com → crea una **VM Ubuntu 22.04/24.04**
   (Always Free) y abre SSH.
2. Instala Docker en la VM:
   ```bash
   curl -fsSL https://get.docker.com | sh
   sudo usermod -aG docker $USER   # cierra y vuelve a entrar por SSH
   ```
3. Sube el proyecto (git clone de tu repo, o `scp` del ZIP) y configura:
   ```bash
   cp .env.example .env    # contraseñas FUERTES para producción (ver §D)
   docker compose up -d --build
   docker compose exec api alembic upgrade head
   docker compose exec api python scripts/seed_admin.py --email admin@tu-dominio.com
   ```
4. HTTPS público con Cloudflare Tunnel:
   ```bash
   docker run -d --name tunnel cloudflare/cloudflared:latest tunnel --no-autoupdate --url http://frontend:4321
   docker logs tunnel 2>&1 | grep trycloudflare
   ```
   Esa URL pública (`https://xxx.trycloudflare.com`) es tu web + panel.
   Para la API/webhooks (n8n y WhatsApp), crea un segundo túnel hacia
   `http://api:8000` (o usa `--url http://localhost:8000` en otra
   instancia) y apunta `N8N_WEBHOOK_COMUNICACION` a esa URL pública.
5. Verifica: abre la URL pública → `/panel`, inicia sesión y ejecuta las
   pruebas de `docs/18-pruebas-visuales.md`.

> **Docker Compose en la VM:** copia también el `docker-compose.yml`; los
> servicios se comunican por sus nombres (`api`, `db`, `n8n`).

### Opción 2 (híbrida) — Piezas sueltas en servicios gratuitos

| Pieza | Servicio | Plan gratis |
|---|---|---|
| Frontend Astro | **Vercel** o **Netlify** | ilimitado (banda razonable) |
| API FastAPI | **Render.com** (Web Service) | gratis (duerme ~15 min sin tráfico; primer request lento) |
| PostgreSQL | **Neon.tech** o **Render Postgres** | 0.5 GB (Neon) |
| n8n | **no hay nube gratis** → déjalo en tu PC local o súbela a la VM | n8n Cloud es de pago |
| Almacenamiento PDF | disco local de Render (efímero) o MinIO en la VM | — |

**Pasos resumidos (Render + Neon + Vercel):**
1. **Neon**: crea la base → copia la URL `postgres://...` → ejecuta las
   migraciones desde tu PC: `DATABASE_URL=<url> alembic upgrade head`
   (con el `backend/` como directorio de trabajo).
2. **Render**: New → Web Service → conecta tu repo → Build
   `pip install -r backend/requirements.txt` → Start
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT` → variables de
   entorno (§D) + `DATABASE_URL` de Neon.
3. **Vercel**: importa el repo → Root Directory `frontend` → Framework
   Astro → variable `VITE_API_URL=https://tu-api.onrender.com/api/v1`.
4. n8n en tu PC local apuntando a la API desplegada
   (`N8N_WEBHOOK_COMUNICACION=https://tu-webhook-local...`) o bien usa la
   Opción 1 si necesitas n8n 24/7.

**Limitaciones de la Opción 2:** la API gratis duerme (latencia inicial),
los PDF se pierden si el contenedor se reinicia, y los envíos de correo/
WhatsApp dependen de que tu PC con n8n esté encendido.

---

## PARTE D — Configuración obligatoria para producción

En `.env` (nunca lo subas al repo):

```bash
# 1. Secretos FUERTES y únicos
POSTGRES_PASSWORD=<genera uno largo>
JWT_SECRET=<genera uno largo y aleatorio>
CALLBACK_TOKEN=*** claves IA reales
GEMINI_API_KEY=...        # o GROQ_API_KEY / OPENROUTER_API_KEY
# 5. Envíos reales
N8N_WEBHOOK_COMUNICACION=https://<tu-n8n-publico>/webhook/emc-comunicacion
# 6. CORS con tu dominio público
CORS_ORIGINS=https://<tu-dominio>
```

Checklist de seguridad:
- [ ] Cambiar todas las contraseñas por defecto (BD, admin, n8n).
- [ ] `docker compose exec db pg_dump -U emc_user emc_producciones > respaldo.sql` programado (o cron en la VM).
- [ ] No exponer MinIO ni la BD a internet (solo los puertos web 443/80).
- [ ] WhatsApp Cloud API: el webhook de Meta debe apuntar a tu URL pública
      (ver `docs/22-configuracion-n8n.md`).

---

## PARTE E — Plan de pruebas tras desplegar en la nube

1. **Web pública**: abre la URL → plano carga con disponibilidad real.
2. **Registro/reserva con correo real** (§A): verifica correo a la empresa
   + notificación al ejecutivo (panel y correo).
3. **Chat**: preguntas frecuentes responden al instante; la IA responde
   con las claves configuradas.
4. **Panel**: dashboard, stands tabla/gráfico, reservas, aprobaciones.
5. **n8n**: prueba el webhook 01 con `curl` (ver `docs/21-pruebas-n8n.md`)
   usando la URL pública.
6. **Agentes**: genera y aprueba una estrategia; ejecuta prospección
   (con o sin API key de búsqueda).
7. Ejecuta la batería completa de `docs/20-pruebas-cmd.md` cambiando
   `set BASE=https://<tu-api-publica>/api/v1`.

---

## Preguntas frecuentes de despliegue

| Pregunta | Respuesta |
|---|---|
| ¿Puedo usar un dominio propio? | Sí: apunta el dominio al Cloudflare Tunnel o a la IP de la VM. |
| ¿La nube gratis aguanta la feria? | Para pruebas y validación sí; para producción real concurrida contrata VPS de pago (~5-10 USD/mes). |
| ¿Dónde quedan los PDF? | En `STORAGE_DIR` del servidor (respáldalos o conéctalo a MinIO/S3). |
| ¿Pierdo los datos si uso Render gratis? | La BD de Neon no; los archivos locales sí al reiniciar el contenedor. |
| ¿Y si no quiero n8n? | Todo funciona: los envíos quedan como `pendiente` hasta configurarlo; las notificaciones al menos quedan en el panel. |
