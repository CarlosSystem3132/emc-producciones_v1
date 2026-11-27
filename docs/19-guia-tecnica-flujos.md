# Guía técnica de funcionalidades (traza completa)

Para cada funcionalidad: desde qué parte del frontend se dispara, qué
datos se envían, qué endpoint la recibe, qué archivo la procesa, cómo se
valida y qué responde. Base de todo: `{{BASE}}` = `http://localhost:8000/api/v1`.

---

## 1. Login y sesión
- **Frontend:** `panel/PanelApp.tsx` → `LoginScreen` → `panelApi.login()`.
- **Envía:** `POST {{BASE}}/auth/login` (`application/x-www-form-urlencoded`)
  `username=<correo>&password=<contraseña>`.
- **Recibe:** `endpoints/auth.py::login()` → valida con
  `core/security.py::verify_password` (bcrypt) y `Usuario.estado == activo`.
- **Responde:** `{access_token, token_type}`. El token (JWT HS256, `sub`=id,
  `rol`) se guarda en `localStorage` y `panelApi.ts` lo adjunta como
  `Authorization: Bearer` en todas las llamadas.
- **Error:** 401 credenciales · 403 cuenta bloqueada/inactiva.

## 2. Dashboard
- **Frontend:** `vistas/Dashboard.tsx` (hook `useDatos`).
- **Envía (3 GET en paralelo):** `/inventario/stands`, `/leads?limit=500`,
  `/reservas?limit=500`.
- **Procesa:** los cálculos (conteos, % ocupación, montos) son **en el
  navegador** sobre las listas recibidas.
- **Responde:** JSON de listas (ver esquemas `StandOut`, `LeadOut`,
  `ReservaOut`); la UI renderiza donut/barras.

## 3. Stands — tabla y gráfico
- **Frontend:** `vistas/Stands.tsx`; datos de `/inventario/stands` y
  `/inventario/zonas` (GET 🔒).
- **Cambio de estado (admin):** `PATCH /inventario/stands/{id}`
  `{"estado":"no_disponible"}` → `endpoints/inventario.py::actualizar_stand`
  → `inventario_service.actualizar_stand()`: si el stand estaba `vendido`,
  registra una actividad de auditoría (`cambio_estado`).
- **Alta (admin):** `POST /inventario/stands` con `{codigo, zona_id, tipo,
  dimensiones, precio_base, descripcion}` — validado por
  `schemas/inventario.py::StandCreate` (patrones de tipo/estado).
- **Responde:** `StandOut` (id, codigo, zona_id, tipo, dimensiones,
  precio_base, estado, reserva_activa_id).

## 4. Gestión de usuarios (Equipo)
- **Frontend:** `vistas/CRM.tsx::EjecutivosVista`.
- **Crear:** `POST /usuarios` → `endpoints/usuarios.py` →
  `usuario_service.crear_usuario()` → hash bcrypt, `estado=activo`,
  `creado_por=admin`. **Valida:** EmailStr, contraseña ≥ 8, email único
  (IntegrityError → 409).
- **Bloquear/activar/desactivar:** `PATCH /usuarios/{id}`
  `{"estado":"bloqueado"}` → solo admin (`deps.require_roles`).
- **Eliminar:** `DELETE /usuarios/{id}` → `usuario_service.eliminar_usuario`
  → si tiene registros (empresas, leads, reservas, notificaciones…) lo
  **desactiva** en vez de borrar (soft delete) y lo informa en la respuesta.

## 5. Empresas y contactos
- **Alta:** `POST /empresas` `{razon_social, rubro, ciudad…}` →
  `empresa_service.crear_empresa()` → `buscar_duplicado()` compara razón
  social normalizada (minúsculas/espacios) en SQL; duplicado → 409.
  Un ejecutivo queda asignado automáticamente.
- **Detalle + seguimiento:** `GET /empresas/{id}` (con contactos) y
  `GET /empresas/{id}/seguimiento` → `endpoints/empresas.py::
  historial_seguimiento()` mezcla `actividades` + `comunicaciones` +
  `aprobaciones_envio` ordenadas por fecha.
- **Importar Excel/CSV:** `POST /empresas/importar` (multipart: `archivo`,
  `ejecutivo_id?`) → `services/importador.py::leer_archivo()` normaliza
  títulos (acepta «Empresa», «Correo», «Celular»…) →
  `empresa_service.importar_filas()`: por fila valida duplicados
  (razón social/correo/WhatsApp), crea empresa + contacto + lead
  (`prospecto`) y asigna al importador. **Responde** `ImportacionResultado`
  con el detalle fila por fila (`creada|duplicada|error`).

## 6. Leads
- **Alta:** `POST /leads` `{empresa_id, rubro, prioridad…}` →
  `lead_service.crear_lead()`; el ejecutivo se autoasigna; solo el admin
  puede asignar a otro (`PermisoError` → 403).
- **Cambio de estado:** `POST /leads/{id}/estado` `{estado, motivo}` →
  `lead_service.cambiar_estado()` además registra una **actividad**
  `cambio_estado` con resultado `anterior -> nuevo` (trazabilidad).
- **Validación:** `EstadoLead` (9 estados) y `PrioridadLead` en Pydantic;
  en BD CHECK constraints equivalentes.

## 7. Reserva web (el flujo más importante)
1. **Frontend:** `InteractivePlano.tsx` → formulario «Registro rápido de
   reserva» → `POST {{BASE}}/publico/reservas` con
   `{stand_codigo, empresa{...}, contacto{...}}`.
2. **Endpoint:** `endpoints/publico.py::solicitar_reserva()`.
3. **Procesa:** `reserva_service.crear_reserva_web()`:
   - `SELECT … FOR UPDATE` del stand → debe estar `disponible` (si no, 409).
   - Empresa: reutiliza si existe (duplicados), si no la crea
     (`origen=web`, `estado=reserva_temporal`).
   - Contacto: se agrega si correo/WhatsApp no están registrados.
   - Ejecutivo: asignación equitativa (`asignacion_service`).
   - Lead `reserva_temporal` + Reserva `bloqueado`
     (`fecha_expiracion = +30 min`), stand → `bloqueado_temporal`.
   - Notifica al ejecutivo (`notificacion_service.notificar_multicanal`:
     panel + correo + WhatsApp solo si tiene).
   - `agente_service.acciones_post_registro()`: bienvenida a la empresa
     (automática o a cola de aprobación según `envio_registro_web`).
4. **Responde:** `201 ReservaWebOut` `{reserva_id, stand_codigo, estado,
   fecha_expiracion, mensaje}`.
5. **Liberación automática:** tarea de fondo cada 60 s (`main.py::
   _liberador_de_reservas`) → `reserva_service.liberar_expiradas()` pasa
   `bloqueado→expirado`, libera el stand y notifica.

## 8. Gestión de reservas (panel)
| Acción | Endpoint | Procesa | Regla |
|---|---|---|---|
| Confirmar | `POST /reservas/{id}/confirmar` | `confirmar_reserva()` | solo desde `bloqueado`; detiene el conteo; stand → `reservado` |
| Extender | `POST /reservas/{id}/extender` `{minutos:30\|60, motivo}` | `extender_reserva()` | una sola vez; valida motivo y minutos |
| Vender | `POST /reservas/{id}/vender` `{monto, comprobante_url?, contrato_url?}` | `vender_reserva()` | solo desde `reservado`; stand → `vendido` |
| Cancelar | `POST /reservas/{id}/cancelar` `{motivo?}` | `cancelar_reserva()` | libera el stand si es la reserva activa |
| Liberar | `POST /reservas/liberar-expiradas` | `liberar_expiradas()` | solo admin (o tarea de fondo/n8n) |

Cada acción registra **actividad** + **notificación** al ejecutivo.

## 9. Plantillas (editor visual)
- **Frontend:** `vistas/Comunicacion.tsx` — el admin/escriba ve
  `[Nombre del contacto]`; al guardar, `aVariables()` convierte a
  `{{nombre_contacto}}` (y `aLegible()` hace el inverso al cargar).
  La vista previa sustituye por datos de ejemplo.
- **Endpoint:** `POST /plantillas` → `plantilla_service.crear_plantilla()`
  con `ambito=global` (admin) o `personal` (ejecutivo, `creado_por`).
- **Renderizado:** `plantilla_service.renderizar(contenido, contexto)` con
  15 variables (empresa, contacto, lead, ejecutivo, evento, enlace).

## 10. Envío de comunicaciones
- **Endpoint:** `POST /comunicaciones` `{plantilla_id, empresa_id,
  contacto_id?, canal, contenido_override?}` →
  `comunicacion_service.enviar_comunicacion()`:
  1. Plantilla activa y empresa existente.
  2. **Control de frecuencia:** `verificar_frecuencia()` — máximo 1
     comunicación por empresa+canal en `MIN_HORAS_ENTRE_ENVIOS` (24 h) →
     si no, **429**.
  3. Destino: correo o WhatsApp del contacto (sin destino → **422**).
  4. Renderiza (o usa `contenido_override` del revisor humano).
  5. Registra `comunicaciones` (`pendiente`) y hace `POST` al webhook de
     n8n (`N8N_WEBHOOK_COMUNICACION`) con `{canal, destino, contenido}`.
  6. Éxito → `enviado`; fallo → `error`; sin webhook → queda `pendiente`.
- **Callback:** n8n llama `POST /comunicaciones/callback` con
  `X-Emc-Token` para actualizar a `entregado/leido/respondido`.

## 11. Propuestas PDF
- **Frontend:** `vistas/Comunicacion.tsx::PropuestasSeccion` →
  `POST /comunicaciones/propuestas` `{empresa_id, condiciones?, vigencia_dias}`.
- **Procesa:** `comunicacion_service.generar_propuesta_pdf()` (reportlab):
  construye el PDF con empresa, contacto, stand, paquete, precio y datos
  del ejecutivo; lo guarda en `STORAGE_DIR` y registra `documentos`.
- **Descarga:** `GET /comunicaciones/documentos/{id}/descargar` (Bearer);
  el frontend la hace vía `panelApi.descargarDocumento()` (blob).

## 12. Campañas (aprobación humana)
- Flujo: `POST /campanas` (borrador) → `POST /campanas/{id}/aprobar`
  (solo admin, **Decisión 4**) → `POST /campanas/{id}/enviar` →
  `campana_service.enviar_campana()`: resuelve el segmento
  (`todos`, `leads:<estado>`, `empresas:<rubro>`), respeta `limite_diario`
  y la frecuencia por destino, y registra cada comunicación con
  `campana_id`. **Responde** `CampanaEnvioResultado` con conteos.

## 13. Chat público
- **Frontend:** `ChatFlotante.tsx` → `POST /ia/chat`
  `{mensajes:[{rol, contenido}]}`.
- **Procesa** `endpoints/ia.py::chat_publico()`:
  1. `faq_service.buscar_respuesta()`: intención de disponibilidad →
     respuesta con conteos reales de `stands`; si no, emparejamiento de
     palabras clave contra la tabla `faq` (umbral 2 coincidencias).
  2. Sin coincidencia → `ia_router.consultar()` con
     `base_conocimiento.SISTEMA_CHAT` (información oficial) → proveedor
     según `IA_ORDEN` con fallback por cuota.
- **Responde:** `{respuesta, proveedor, modelo}` (`proveedor =
  "respuesta_automatica"` cuando no usó IA). 503 si todo falla.

## 14. Agentes de IA
| Acción | Endpoint | Archivo que procesa | Detalle |
|---|---|---|---|
| Editar agente | `PATCH /agentes-ia/agentes/{id}` | `endpoints/agentes.py` | objetivo/meta/reglas/prompt/modo → tabla `agentes_ia` |
| Generar estrategia | `POST /agentes-ia/estrategia/generar` | `agente_service.generar_propuesta_estrategia()` | IA redacta la propuesta → estado `propuesta` + notifica admins |
| Aprobar estrategia | `POST /agentes-ia/estrategias/{id}/aprobar` | `agente_service.aprobar_estrategia()` | fija `estrategia_activa` (configuración) |
| Prospección | `POST /agentes-ia/prospeccion/ejecutar` | `agente_service.ejecutar_prospeccion()` + `prospeccion_service` | con API key busca/registra/reparte; sin key devuelve plan |
| Organizar envíos | `POST /agentes-ia/envios/organizar` | `agente_service.organizar_envios()` | según estado de la empresa elige invitación/propuesta/contrato; modo de `configuraciones` decide envío directo o cola |
| Aprobar envío | `POST /agentes-ia/envios/aprobaciones/{id}/aprobar` | `agente_service.resolver_aprobacion()` | llama a `enviar_comunicacion()` |
| Configuraciones | `PUT /agentes-ia/configuraciones/{clave}` | `config_service` | solo `automatico`/`confirmacion` |

## 15. Preguntas frecuentes (FAQ)
- `POST/PATCH/DELETE /faq` (admin) → `faq_service` → tabla `faq`.
- El chat las usa automáticamente (ver §13). Validación: pregunta ≥ 3,
  respuesta ≥ 3 caracteres.

## 16. Notificaciones multi-canal
- `notificacion_service.notificar_multicanal()`: siempre inserta en
  `notificaciones` (panel); si hay `N8N_WEBHOOK_COMUNICACION` despacha
  correo (`correo_contacto` o `email`) y WhatsApp **solo si el usuario
  tiene `whatsapp`**. El envío real lo hace n8n (flujo 01).
- Panel: `GET /notificaciones`, `POST /notificaciones/{id}/leer`.
