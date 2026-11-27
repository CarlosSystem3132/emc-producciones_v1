# Guía de usuario — Plataforma comercial EXPOINCO 2027

Guía práctica para el equipo de EMC Producciones: instalación, uso del
panel comercial por rol, gestión de reservas, campañas, propuestas y
herramientas de IA.

---

## 1. Instalación y primer arranque

### Requisitos

- Docker + Docker Compose instalados.
- Copia del proyecto descomprimida.

### Pasos

```bash
# 1. Variables de entorno
cp .env.example .env
# Editar .env y completar al menos:
#   POSTGRES_PASSWORD, JWT_SECRET, ADMIN_PASSWORD (referencia)
#   Una clave de IA gratis: GEMINI_API_KEY (recomendada) o GROQ_API_KEY
#   N8N_WEBHOOK_COMUNICACION (si se usará n8n para envíos)

# 2. Levantar el sistema (PostgreSQL, API, web, n8n, MinIO)
docker compose up --build

# 3. Crear la base de datos y los datos iniciales
docker compose exec api alembic upgrade head
docker compose exec api python scripts/seed_admin.py --email admin@emc.bo
docker compose exec api python scripts/seed_inventario.py
```

### Direcciones

| Servicio | URL |
|---|---|
| Web pública | http://localhost:4321 |
| Panel comercial | http://localhost:4321/panel |
| API (documentación Swagger) | http://localhost:8000/docs |
| n8n | http://localhost:5678 |
| MinIO (almacenamiento) | http://localhost:9001 |

> **Tip:** toda la API está documentada e interactiva en `/docs`: puedes
> probar cada endpoint desde ahí (el candado 🔒 usa el token del login).

---

## 2. Roles y quién puede qué

| Función | Admin | Ejecutivo | Presidencia |
|---|---|---|---|
| Ver dashboard y reportes | ✅ | ✅ (sus datos) | ✅ (todo, lectura) |
| Gestión de stands, zonas, paquetes | ✅ | — | — |
| Gestionar usuarios/ejecutivos | ✅ | — | — |
| Registrar empresas, leads, contactos | ✅ | ✅ (su cartera) | — |
| Importar base de clientes (Excel) | ✅ (a cualquier ejecutivo) | ✅ (a su cartera) | — |
| Reservas: confirmar/extender/vender/cancelar | ✅ | ✅ (las suyas) | — |
| Plantillas y campañas | ✅ | ve plantillas | — |
| Enviar comunicaciones y generar PDFs | ✅ | ✅ | — |
| Herramientas de IA (clasificar, redactar) | ✅ | ✅ | — |
| Estado del router de IA | ✅ | — | — |
| Chat público de la web | abierto a todos los visitantes | | |

---

## 3. El panel comercial (`/panel`)

### 3.1 Ingresar

1. Abre `http://localhost:4321/panel`.
2. Inicia sesión con el correo y contraseña del administrador creado con
   `seed_admin.py` (o el de tu cuenta de ejecutivo).
3. En **menú lateral** (☰ en móvil) están las secciones. Tu rol define
   cuáles ves.

### 3.2 Dashboard

- **Tarjetas:** % de ocupación, stands disponibles, ventas confirmadas
  ($us), leads activos.
- **Gráfico donut + barras:** estado real de los stands (se actualiza con
  cada reserva/venta).
- **Pipeline de leads** por estado y **últimas reservas** con su
  vencimiento.

### 3.3 Stands — vista Tabla y vista Gráfico

- Usa el interruptor **▦ Tabla / ▨ Gráfico** (arriba a la derecha).
- **Tabla:** filas con código, zona, tipo, dimensiones, precio y estado;
  filtros por código/zona/estado. Como admin, cambia el estado con el
  selector de la fila (p. ej. marcar un espacio exterior como
  `no_disponible`).
- **Gráfico:** mapa de cuadros coloreados por estado + leyenda + barras de
  ocupación por zona.
- **Nuevo stand** (admin): formulario al final de la página. Para espacios
  exteriores de maquinaria pesada: tipo `espacio_exterior`.

### 3.4 Reservas

Cada fila muestra estado, vencimiento del bloqueo y monto. Acciones según
el estado:

| Estado | Acciones disponibles |
|---|---|
| Bloqueado (30 min) | **Confirmar** (inicia negociación), **+30 min**, **+60 min** (una sola vez, pide motivo), **Cancelar** |
| Reservado | **Registrar venta** (pide monto), extensión si no se usó, **Cancelar** |
| Vendido / Expirado / Cancelado | Solo consulta |

- **Confirmar** detiene el conteo de 30 minutos.
- **Liberar expiradas ahora** (admin): fuerza la liberación de bloqueos
  vencidos (también corre automáticamente cada minuto y por n8n).

### 3.5 Empresas

- Busca por razón social, rubro o ciudad.
- **Ver** despliega los contactos de la empresa.
- **Registrar empresa** valida duplicados automáticamente.

### 3.6 Importar tu base de clientes (Excel)

1. Sección **Empresas** no sirve para importar: usa la API o el endpoint
   dedicado `POST /api/v1/empresas/importar` (visible en `/docs`), o el
   botón futuro del panel.
2. Prepara tu Excel (.xlsx) o CSV con columnas tipo: Razón social, Nombre
   comercial, Rubro, Ciudad, País, Contacto, Cargo, Email, WhatsApp.
   **Los títulos pueden variar**: el sistema reconoce variantes
   ("Empresa", "Correo", "Celular", etc.).
3. Sube el archivo. El reporte fila por fila indica qué se creó, qué era
   duplicado y qué tuvo error.
4. Cada fila válida crea **empresa + contacto + lead** y queda asignada al
   ejecutivo que importó (o al que el admin indique).

### 3.7 Leads

- Cambia el estado con el selector de la fila: cada cambio **queda en el
  historial** como actividad (`cambio_estado`).
- **Crear lead** requiere elegir la empresa.
- Prioridad: alta / media / baja.

### 3.8 Equipo (solo admin)

- Crea ejecutivos, presidencia o admins (correo + contraseña de mínimo 8
  caracteres).
- **Bloquear / Desactivar / Activar**: un usuario con registros asociados
  se desactiva en lugar de borrarse (conserva la trazabilidad).

### 3.9 Comunicación

**Plantillas**
- Crea plantillas con variables: `{{razon_social}}`, `{{nombre_contacto}}`,
  `{{ejecutivo_nombre}}`, `{{whatsapp_contacto}}`, etc.
- Tipos: invitación, propuesta, contrato, nutrición. Canales: email,
  WhatsApp, PDF.

**Campañas** (flujo con revisión humana obligatoria):
1. **Crear campaña** (queda en `borrador`). Segmentos: `todos`,
   `leads:interesado`, `empresas:ceramica`, etc.
2. **Aprobar** — paso humano obligatorio. Sin aprobación no hay envío.
3. **Enviar ahora** — respeta el límite diario y el control de frecuencia
   (máx. 1 mensaje al mismo contacto cada 24 h).

**Propuestas PDF**
1. Elige la empresa (+ condiciones comerciales opcionales).
2. **Generar PDF** — crea el documento personalizado con datos del stand,
   precio y tu contacto como ejecutivo.
3. **Descargar PDF** desde la lista.

### 3.10 Notificaciones

Bandeja del ejecutivo: reservas nuevas, reservas por expirar, ventas, etc.
Marca como leída las que proceses.

---

## 4. El flujo de reserva completo (de la web al cierre)

1. El visitante elige su stand en el **plano interactivo** y envía el
   formulario ("Reservar este Stand").
2. El stand queda **bloqueado 30 minutos**; el sistema crea la empresa, el
   contacto y el lead, y asigna un ejecutivo.
3. El ejecutivo recibe la **notificación** y ve la reserva en su panel.
4. **Confirma** la reserva (negociación activa) o la **extiende** una vez
   si necesita más tiempo.
5. Al cerrar la venta: **Registrar venta** con el monto → el stand pasa a
   `vendido` y la reserva queda registrada con comprobante/contrato.
6. Si nadie actúa, el bloqueo **expira solo** y el stand vuelve a estar
   disponible; el lead queda en `contactado` para seguimiento posterior.

---

## 5. Herramientas de IA

- **Chat flotante** (web pública): botón 💬 abajo a la izquierda. Responde
  consultas del evento 24/7 con la información oficial. Si la IA no está
  disponible, ofrece WhatsApp.
- **Clasificar lead** (`/docs` → POST `/ia/clasificar-lead`): pega las
  notas de seguimiento y obtén estado/prioridad/próxima acción sugeridos.
  Con `aplicar: true` se registra el cambio.
- **Redactar** (`POST /ia/redactar`): borrador de invitación/seguimiento
  para revisar y luego enviar por `/comunicaciones`.
- **Router de IA**: los proveedores gratuitos se usan en orden
  (`IA_ORDEN`); cuando uno se agota por el día, pasa al siguiente solo.
  El admin consulta el consumo en `GET /api/v1/ia/proveedores`. Cuando
  contrates un plan de pago, pon ese proveedor primero en `IA_ORDEN`.

---

## 6. n8n — configuración de los flujos

1. Importa cada JSON de `n8n/` (n8n → Workflows → Import from File).
2. Define las variables de entorno de n8n: `EMC_API_URL`,
   `EMC_ADMIN_EMAIL`, `EMC_ADMIN_PASSWORD`, `WHATSAPP_PHONE_NUMBER_ID`.
3. Asigna credenciales: **Gmail OAuth2** a los nodos de correo y
   **HTTP Header Auth** (Bearer del WhatsApp Token) al nodo de WhatsApp.
4. En el `.env` del backend apunta
   `N8N_WEBHOOK_COMUNICACION=http://localhost:5678/webhook/emc-comunicacion`.
5. Activa los flujos (toggle Active). El detalle completo está en
   `n8n/README.md`.

---

## 7. Preguntas frecuentes / solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| El plano no muestra la disponibilidad real | La API no está levantada o `VITE_API_URL` apunta mal | Revisa que `docker compose up` esté corriendo y la URL en `.env` |
| "Todos los proveedores de IA están agotados" | Sin API keys o cuotas del día consumidas | Define al menos una `GEMINI_API_KEY`/`GROQ_API_KEY` o espera al día siguiente (el conteo se reinicia solo) |
| `429` al enviar comunicación | Control de frecuencia (24 h por destino) | Es esperado: evita spam. Envía pasado el plazo |
| Los envíos quedan `pendiente` | `N8N_WEBHOOK_COMUNICACION` vacío o n8n apagado | Configura la URL y levanta n8n |
| La campaña no envía | Está en `borrador` | Apruébala primero (revisión humana) |
| Error al subir el Excel | Formato `.xls` antiguo | Guárdalo como `.xlsx` o `.csv` |
| "El usuario tiene registros asociados" al eliminar | Soft-delete activo | Es correcto: se desactiva para no perder historia |
| El PDF no se descarga | Sesión expirada | Vuelve a iniciar sesión en `/panel` |

---

## 8. Buenas prácticas

- **Nunca subas `.env`** al repositorio ni lo compartas por chat.
- Cambia las contraseñas por defecto (`POSTGRES_PASSWORD`, `JWT_SECRET`)
  antes de exponer el sistema a internet.
- Revisa siempre la vista previa de las plantillas antes de una campaña.
- El Excel deja de ser la fuente de verdad: todo se gestiona desde el
  panel; usa el Excel solo para importar/exportar.
- Haz respaldos periódicos de PostgreSQL (`docker compose exec db pg_dump
  -U emc_user emc_producciones > respaldo.sql`).
