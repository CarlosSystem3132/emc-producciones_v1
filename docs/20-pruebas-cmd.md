# Pruebas desde CMD (línea de comandos)

Todas las funcionalidades probables con `curl` desde el **cmd de Windows**
(también funciona en Linux/Mac adaptando comillas). La API está en
`http://localhost:8000/api/v1` y la documentación interactiva en
`http://localhost:8000/docs`.

**Preparación en cmd:**
```bat
set BASE=http://localhost:8000/api/v1
```
> Nota: en cmd las comillas dobles de JSON se escapan con `\"`.
> Cada prueba indica el resultado esperado (✅).

---

## PRUEBA 0 — Salud del sistema
```bat
curl %BASE%/salud/
curl %BASE%/salud/db
curl %BASE%/publico/stands
```
✅ `{"estado":"ok"}` · `{"base_de_datos":"ok"}` · lista JSON de 52 stands.

---

## PRUEBA 1 — Login (obtener token)
```bat
curl -X POST %BASE%/auth/login -H "Content-Type: application/x-www-form-urlencoded" -d "username=admin@emc.bo&password=Admin12345"
```
✅ Respuesta: `{"access_token":"eyJ...","token_type":"bearer"}`.
Copia el token y fíjalo (repite `set TOKEN=eyJ...` en cada sesión de cmd):
```bat
set TOKEN=*** comando (pon tu token real).
```bat
curl %BASE%/auth/me -H "Authorization: Bearer %TOKEN%
```
✅ Tu perfil (id, nombre, rol `admin`, estado `activo`).

---

## PRUEBA 2 — Usuarios (admin)
```bat
curl -X POST %BASE%/usuarios -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"nombre_completo\":\"Prueba CMD\",\"email\":\"pruebacmd@emc.bo\",\"contrasena\":\"prueba1234\",\"rol\":\"ejecutivo\",\"whatsapp\":\"59170099999\"}"
```
✅ 201 con `UsuarioOut`. Copia el `id` de la respuesta:
```bat
set UID=*** usuarios?rol=ejecutivo
curl -X PATCH %BASE%/usuarios/%UID% -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"estado\":\"bloqueado\"}"
curl -X POST %BASE%/usuarios/%UID%/restablecer-contrasena -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"contrasena\":\"nueva12345\"}"
curl -X DELETE %BASE%/usuarios/%UID% -H "Authorization: Bearer %TOKEN%"
```
✅ Lista de usuarios · estado `bloqueado` · contraseña restablecida ·
respuesta de eliminación (si tenía registros: `eliminado_fisicamente:false`).

---

## PRUEBA 3 — Perfil propio
```bat
curl -X PATCH %BASE%/perfil/ -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"whatsapp\":\"59178888888\",\"cargo\":\"Admin de pruebas\"}"
curl -X POST %BASE%/perfil/cambiar-contrasena -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"contrasena_actual\":\"Admin12345\",\"contrasena_nueva\":\"Admin12345\"}"
```
✅ Perfil actualizado · 204 sin contenido.

---

## PRUEBA 4 — Empresas
```bat
curl -X POST %BASE%/empresas -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"razon_social\":\"Empresa CMD S.A.\",\"rubro\":\"pruebas\",\"ciudad\":\"El Alto\",\"origen\":\"manual\"}"
curl -X POST %BASE%/empresas -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"razon_social\":\"Empresa CMD S.A.\",\"rubro\":\"pruebas\"}"
curl "%BASE%/empresas?q=CMD" -H "Authorization: Bearer %TOKEN%"
```
✅ 201 creada · **409 duplicado** («Ya existe una empresa…») · la lista la
incluye. Copia su `id`:
```bat
set EMP=*** empresas/%EMP% -H "Authorization: Bearer %TOKEN%"
curl -X POST %BASE%/empresas/%EMP%/contactos -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"nombre\":\"Contacto CMD\",\"email\":\"contacto@empresacmd.bo\",\"whatsapp\":\"59171234567\"}"
curl %BASE%/empresas/%EMP%/seguimiento -H "Authorization: Bearer %TOKEN%"
```
✅ Empresa con `contactos` · contacto creado (409 si el correo/WhatsApp ya
existe) · línea de tiempo (lista `eventos`, vacía al inicio).

---

## PRUEBA 5 — Importación de base de clientes (Excel/CSV)
1. Crea `C:\datos\clientes-prueba.csv` con:
```csv
Razón social,Correo,WhatsApp,Ciudad
Importada Uno SRL,uno@importada.bo,59172000001,La Paz
Importada Dos SRL,dos@importada.bo,59172000002,Cochabamba
Cerabol S.A.,duplicada@yaexiste.bo,59172000003,Cochabamba
```
2. Ejecuta:
```bat
curl -X POST %BASE%/empresas/importar -H "Authorization: Bearer %TOKEN%" -F "archivo=@C:\datos\clientes-prueba.csv"
```
✅ `ImportacionResultado`: 2 `creada` (con empresa+contacto+lead) y 1
`duplicada` (Cerabol ya existe).

---

## PRUEBA 6 — Leads y actividades
```bat
curl -X POST %BASE%/leads -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"empresa_id\":\"%EMP%\",\"rubro\":\"pruebas\",\"prioridad\":\"alta\",\"estado\":\"prospecto\"}"
curl %BASE%/leads?estado=prospecto -H "Authorization: Bearer %TOKEN%"
```
✅ Lead creado (copia su `id` a `set LEAD=...`):
```bat
curl -X POST %BASE%/leads/%LEAD%/estado -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"estado\":\"en_negociacion\",\"motivo\":\"Prueba desde cmd\"}"
curl -X POST %BASE%/leads/%LEAD%/asignar -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"ejecutivo_id\":\"%UID%\"}"
curl "%BASE%/actividades?lead_id=%LEAD%" -H "Authorization: Bearer %TOKEN%"
```
✅ Estado actualizado · lead reasignado · historial con la actividad
`cambio_estado` (`prospecto -> en_negociacion`).

---

## PRUEBA 7 — Inventario
```bat
curl %BASE%/inventario/zonas -H "Authorization: Bearer %TOKEN%"
curl "%BASE%/inventario/stands?estado=disponible" -H "Authorization: Bearer %TOKEN%"
curl -X PATCH %BASE%/inventario/stands/STAND_ID -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"estado\":\"no_disponible\"}"
curl -X POST %BASE%/inventario/paquetes -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"nombre\":\"Paquete CMD\",\"precio\":999.00,\"beneficios\":[\"Beneficio 1\",\"Beneficio 2\"],\"estado\":\"activo\"}"
```
✅ 6+ zonas (incluida «Exterior · Maquinaria Pesada») · stands filtrados ·
estado cambiado · paquete con `beneficios` como arreglo JSON.

---

## PRUEBA 8 — Reserva pública (flujo web simulado)
```bat
curl -X POST %BASE%/publico/reservas -H "Content-Type: application/json" -d "{\"stand_codigo\":\"ST-20\",\"empresa\":{\"razon_social\":\"Reserva CMD SRL\",\"rubro\":\"ferreteria\",\"ciudad\":\"Oruro\"},\"contacto\":{\"nombre\":\"Pedro Prueba\",\"whatsapp\":\"59173333333\",\"email\":\"pedro@reservacmd.bo\"}}"
```
✅ 201: `estado:"bloqueado"`, `fecha_expiracion` (+30 min) y mensaje de
confirmación. Copia `reserva_id`:
```bat
set RES=*** reservas?estado=bloqueado -H "Authorization: Bearer %TOKEN%"
curl -X POST %BASE%/reservas/%RES%/extender -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"minutos\":30,\"motivo\":\"Negociacion por cmd\"}"
curl -X POST %BASE%/reservas/%RES%/confirmar -H "Authorization: Bearer %TOKEN%"
curl -X POST %BASE%/reservas/%RES%/vender -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"monto\":882.00}"
curl -X POST %BASE%/reservas/liberar-expiradas -H "Authorization: Bearer %TOKEN%"
```
✅ Extensión registrada (segunda vez → 409) · confirmada (conteo detenido) ·
vendida (stand `ST-20` en `vendido`) · liberación con conteo.

Cancelación (con otra reserva):
```bat
curl -X POST %BASE%/reservas/%RES2%/cancelar -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"motivo\":\"Prueba\"}"
```
✅ Reserva `cancelado` y el stand vuelve a `disponible`.

---

## PRUEBA 9 — Plantillas y vista previa
```bat
curl -X POST %BASE%/plantillas -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"nombre\":\"Plantilla CMD\",\"tipo\":\"invitacion\",\"canal\":\"email\",\"contenido\":\"Hola {{nombre_contacto}}, somos {{evento}}. Escríbenos a {{ejecutivo_correo}}.\"}"
curl %BASE%/plantillas -H "Authorization: Bearer %TOKEN%"
```
✅ Plantilla creada (usa sintaxis `{{variable}}` internamente; el panel la
muestra como campos visuales). Copia su `id` a `set PLANT=...`:
```bat
curl -X POST %BASE%/plantillas/preview -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"plantilla_id\":\"%PLANT%\",\"empresa_id\":\"%EMP%\"}"
```
✅ `contenido` renderizado con los datos de la empresa y
`variables_detectadas` listando las variables usadas.

---

## PRUEBA 10 — Comunicaciones (con control de frecuencia)
```bat
curl -X POST %BASE%/comunicaciones -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"plantilla_id\":\"%PLANT%\",\"empresa_id\":\"%EMP%\",\"canal\":\"email\"}"
curl -X POST %BASE%/comunicaciones -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"plantilla_id\":\"%PLANT%\",\"empresa_id\":\"%EMP%\",\"canal\":\"email\"}"
curl "%BASE%/comunicaciones?empresa_id=%EMP%" -H "Authorization: Bearer %TOKEN%"
```
✅ 201 la primera · **429 la segunda** («ya recibió una comunicación en las
últimas 24 horas») · registro con estado `enviado` (o `pendiente` sin n8n).

Callback (simula a n8n):
```bat
curl -X POST %BASE%/comunicaciones/callback -H "Content-Type: application/json" -H "X-Emc-Token: miclave" -d "{\"comunicacion_id\":\"COM_ID\",\"estado\":\"leido\"}"
```
✅ Estado `leido` (401 si `CALLBACK_TOKEN` está configurado y no coincide).

---

## PRUEBA 11 — Propuesta PDF
```bat
curl -X POST %BASE%/comunicaciones/propuestas -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"empresa_id\":\"%EMP%\",\"condiciones\":\"Pago 50% anticipo\",\"vigencia_dias\":15}"
curl %BASE%/comunicaciones/documentos -H "Authorization: Bearer %TOKEN%"
curl -X GET %BASE%/comunicaciones/documentos/DOC_ID/descargar -H "Authorization: Bearer %TOKEN%" -o propuesta.pdf
```
✅ Documento registrado · PDF descargado (ábrelo y verifica datos).

---

## PRUEBA 12 — Campañas
```bat
curl -X POST %BASE%/campanas -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"nombre\":\"Campaña CMD\",\"segmento\":\"todos\",\"plantilla_id\":\"%PLANT%\",\"canal\":\"email\",\"limite_diario\":10}"
set CAMP=*** (último id) -H "Authorization: Bearer %TOKEN%"
curl -X POST %BASE%/campanas/%CAMP%/enviar -H "Authorization: Bearer %TOKEN%"
```
✅ Primero **409** («debe estar aprobada» — revisión humana obligatoria).
Aprueba y reintenta:
```bat
curl -X POST %BASE%/campanas/%CAMP%/aprobar -H "Authorization: Bearer %TOKEN%"
curl -X POST %BASE%/campanas/%CAMP%/enviar -H "Authorization: Bearer %TOKEN%"
```
✅ `CampanaEnvioResultado` con `destinatarios/enviados/omitidos/errores`.

---

## PRUEBA 13 — Chat con respuesta automática (sin IA)
```bat
curl -X POST %BASE%/ia/chat -H "Content-Type: application/json" -d "{\"mensajes\":[{\"rol\":\"usuario\",\"contenido\":\"¿Cuándo se realiza el evento?\"}]}"
curl -X POST %BASE%/ia/chat -H "Content-Type: application/json" -d "{\"mensajes\":[{\"rol\":\"usuario\",\"contenido\":\"¿Cuántos stands disponibles hay?\"}]}"
curl -X POST %BASE%/ia/chat -H "Content-Type: application/json" -d "{\"mensajes\":[{\"rol\":\"usuario\",\"contenido\":\"Explícame la teoría de cuerdas\"}]}"
```
✅ 1ª y 2ª responden con `proveedor:"respuesta_automatica"` (al instante,
con datos reales de stands en la 2ª). La 3ª usa la IA
(`proveedor:"gemini"` u otro) o 503 si no hay claves.

---

## PRUEBA 14 — FAQ (admin)
```bat
curl -X POST %BASE%/faq -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"pregunta\":\"¿Tienen estacionamiento?\",\"palabras_clave\":\"estacionamiento, auto, carro, parqueo\",\"respuesta\":\"Sí, el Polideportivo cuenta con estacionamiento.\"}"
curl %BASE%/faq
curl -X POST %BASE%/ia/chat -H "Content-Type: application/json" -d "{\"mensajes\":[{\"rol\":\"usuario\",\"contenido\":\"¿Hay estacionamiento para mi auto?\"}]}"
```
✅ FAQ creada · listada · el chat responde automáticamente con esa
respuesta (`respuesta_automatica`).

---

## PRUEBA 15 — Agentes de IA
```bat
curl %BASE%/agentes-ia/agentes -H "Authorization: Bearer %TOKEN%"
curl -X PATCH %BASE%/agentes-ia/agentes/AG_ID -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"modo\":\"automatico\",\"objetivo\":\"Nuevo objetivo de prueba\"}"
curl -X POST %BASE%/agentes-ia/estrategia/generar -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{}"
curl %BASE%/agentes-ia/estrategias -H "Authorization: Bearer %TOKEN%"
curl -X POST %BASE%/agentes-ia/estrategias/EST_ID/aprobar -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"notas_admin\":\"Aprobada por cmd\"}"
```
✅ 4 agentes listados · agente actualizado · propuesta generada (estado
`propuesta`) · al aprobar queda `aprobada` y se fija como vigente.

Prospección y envíos:
```bat
curl -X POST %BASE%/agentes-ia/prospeccion/ejecutar -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"consulta\":\"fabricas de ceramica en Bolivia\",\"cantidad\":5}"
curl -X POST %BASE%/agentes-ia/envios/organizar -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"canal\":\"email\"}"
curl "%BASE%/agentes-ia/envios/aprobaciones?estado=pendiente" -H "Authorization: Bearer %TOKEN%"
curl -X POST %BASE%/agentes-ia/envios/aprobaciones/APR_ID/aprobar -H "Authorization: Bearer %TOKEN%"
curl %BASE%/agentes-ia/configuraciones -H "Authorization: Bearer %TOKEN%"
curl -X PUT %BASE%/agentes-ia/configuraciones/envio_invitacion -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"valor\":\"automatico\"}"
```
✅ Prospección: sin API key devuelve `modo:"asistido"` con plan de
búsqueda; con key registra y reparte. Envíos: `procesadas/enviados/
pendientes_aprobacion`. Aprobación resuelta. Configuración actualizada
(solo acepta `automatico`/`confirmacion`).

---

## PRUEBA 16 — Registro público de empresa (Agente 4)
```bat
curl -X POST %BASE%/publico/registro -H "Content-Type: application/json" -d "{\"stand_codigo\":\"X\",\"empresa\":{\"razon_social\":\"Registro Web SRL\",\"rubro\":\"construccion\",\"ciudad\":\"La Paz\"},\"contacto\":{\"nombre\":\"Ana Web\",\"email\":\"ana@registroweb.bo\",\"whatsapp\":\"59174444444\"}}"
```
✅ 201 con `empresa_id`, mensaje y `agente_ia` (ejecutivo asignado
equitativamente + estado de la comunicación inicial).

---

## PRUEBA 17 — Notificaciones
```bat
curl "%BASE%/notificaciones?solo_pendientes=true" -H "Authorization: Bearer %TOKEN%"
curl -X POST %BASE%/notificaciones/NOT_ID/leer -H "Authorization: Bearer %TOKEN%"
```
✅ Bandeja con las notificaciones generadas por las pruebas anteriores ·
marcada como `leido`.

---
**Tip:** para automatizar, guarda cada curl en un `.bat` y ejecuta por
lote. Los IDs (`UID`, `EMP`, `LEAD`, `RES`…) se copian de la respuesta
JSON anterior.
