# Guía de usuario por roles — EXPOINCO 2027

Guía práctica de uso de la plataforma según el rol. Para instalación ver
`docs/14-guia-de-usuario.md`; para pruebas detalladas ver `docs/18`.

**Credenciales de ejemplo (tras ejecutar los seeds):**

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador | `admin@emc.bo` (o la que elegiste en `seed_admin.py`) | la que elegiste |
| Ejecutivo | `ana.perez@emc.bo`, `carlos.rojas@emc.bo`, `maria.condori@emc.bo`, `luis.fernandez@emc.bo` | `demo12345` |
| Presidencia | créalo desde el panel (Equipo → Crear usuario) | la que definas |

**Entrada única:** `http://localhost:4321/panel`

---

## 1. Rol ADMINISTRADOR

Responsable de la estrategia, el inventario, el equipo y los agentes de IA.

### 1.1 Dashboard (`📊 Dashboard`)
- Tarjetas: % de ocupación, stands disponibles, ventas confirmadas ($us),
  leads activos.
- Donut y barras de estado de stands; pipeline de leads; últimas reservas
  con su vencimiento.

### 1.2 Inventario (`▦ Stands`)
- Cambia entre **▦ Tabla** y **▨ Gráfico** (el gráfico replica el estilo
  del plano web).
- Filtros por código, zona y estado.
- **Nuevo stand** (al final): para crear stands interiores o espacios
  exteriores de maquinaria pesada (tipo `espacio_exterior`).
- Cambia el estado de un stand con el selector de la fila (p. ej. marcar
  un espacio como `no_disponible`). El cambio desde `vendido` queda auditado.

### 1.3 Reservas (`🗓 Reservas`)
- **Confirmar**: inicia negociación y detiene el conteo de 30 minutos.
- **+30 min / +60 min**: extensión única (pide motivo).
- **Registrar venta**: pide el monto → stand pasa a `vendido`.
- **Cancelar**: libera el stand.
- **Liberar expiradas ahora**: fuerza la liberación de bloqueos vencidos.

### 1.4 Empresas (`🏢 Empresas`)
- Búsqueda por razón social/rubro/ciudad; **Ver** despliega contactos y el
  **estado de seguimiento** (línea de tiempo de actividades, comunicaciones
  y envíos por confirmar).
- **Registrar empresa** con validación automática de duplicados.
- Importar base de clientes: usa Swagger `/docs` → `POST /empresas/importar`
  (Excel/CSV con títulos flexibles).

### 1.5 Equipo (`👥 Equipo`)
- Crea ejecutivos, presidencia o admins; activar/bloquear/desactivar.
- Un usuario con registros asociados se desactiva (no se borra).

### 1.6 Comunicación (`✉️ Comunicación`)
- **Plantillas**: editor visual — los botones `+ Nombre del contacto`,
  `+ Rubro`… insertan campos legibles; la vista previa muestra el mensaje
  con datos de ejemplo. Tuyas = globales (uso de todos).
- **Campañas**: crear → **✅ Aprobar** (obligatorio) → **Enviar ahora**.
- **Propuestas PDF**: elige empresa → Generar PDF → Descargar.

### 1.7 Aprobaciones (`✅ Aprobaciones`)
- Ves todas las solicitudes de envío pendientes del equipo (no solo las
  tuyas) y puedes aprobarlas o rechazarlas.

### 1.8 Agentes IA (`🤖 Agentes IA`)
- **Agentes**: edita objetivo, meta, reglas, prompt y modo
  (automático / con confirmación humana) de los 4 agentes.
- **Estrategia**: botón **Generar propuesta** → revisa → **✅ Aprobar**
  (queda vigente) o **✕ Rechazar**.
- **Prospección**: escribe qué empresas buscar → **Ejecutar prospección**
  (con API key de búsqueda registra y reparte; sin ella devuelve el plan
  de búsqueda).
- **Difusión**: **Organizar envíos ahora** procesa las empresas según su
  estado (automático o cola de aprobaciones).
- **Preguntas frecuentes**: crea/edita/activa las respuestas automáticas
  del chat (sin consumir IA).
- **Configuración por acción**: cada acción en `automatico` o
  `confirmacion`.

### 1.9 Reportes (`📈 Reportes`)
- Ocupación por zona con barras %, ingresos por ventas, reservas
  activas/expiradas, carga del equipo comercial.

---

## 2. Rol EJECUTIVO DE VENTAS

Responsable de su cartera: seguimiento, comunicación y cierre.

1. **Dashboard**: mismo panel con los datos de tu cartera.
2. **Stands**: consulta disponibilidad (tabla o gráfico) para ofertar.
3. **Reservas**: administra las tuyas (confirmar, extender, registrar
   venta, cancelar).
4. **Leads**: cambia el estado con el selector (queda en el historial);
   prioridad y próxima acción.
5. **Empresas**: tu cartera con contactos y **línea de tiempo de
   seguimiento** por empresa.
6. **Comunicación**: usa las plantillas del administrador o crea las tuyas
   (aparecen marcadas como «propia»); genera propuestas PDF.
7. **✅ Aprobaciones**: cuando el modo es «con confirmación», los mensajes
   que preparó el Agente 3 esperan aquí. Revisa el contenido →
   **✅ Aprobar y enviar** o **✕ Rechazar**.
8. **Notificaciones**: reservas nuevas, empresas registradas, envíos por
   confirmar. Recibes copia por correo (y WhatsApp si registraste tu
   número en tu perfil).
9. **Tu perfil**: actualiza tu WhatsApp y correo de contacto desde
   `/docs` → `PATCH /perfil` (la interfaz de perfil llega en la siguiente
   iteración) — recuerda: sin WhatsApp registrado solo recibes panel y
   correo.

---

## 3. Rol PRESIDENCIA

Visión global **solo lectura**: dashboard, reportes, empresas, leads y
reservas de todos. No registra ni envía nada.

---

## 4. Visitante (web pública)

1. **Plano interactivo** (`http://localhost:4321`): clic en un stand →
   ve medidas, tarifa y disponibilidad en tiempo real.
2. **Reservar este Stand**: formulario con datos de empresa y contacto →
   el stand queda bloqueado 30 minutos y un ejecutivo lo contacta.
3. **Chat 💬** (abajo a la izquierda): preguntas frecuentes respondidas al
   instante (fechas, precios, paquetes, disponibilidad real); lo demás lo
   responde la IA; si falla, ofrece WhatsApp.
4. **WhatsApp**: botón flotante para contacto directo.
