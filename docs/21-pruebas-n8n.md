# Pruebas de los flujos n8n desde CMD

Cómo probar cada workflow de `n8n/` enviando datos desde la línea de
comandos y qué verificar. Prerrequisito: n8n corriendo
(`docker compose up` incluye el servicio) y los flujos **importados y
activos** (ver `docs/22-configuracion-n8n.md`).

```bat
set N8N=http://localhost:5678
```

---

## FLUJO 01 — Envío de comunicaciones (`01-comunicaciones-envio.json`)

**Disparador:** `POST {{N8N}}/webhook/emc-comunicacion`

### 1.1 Rama Email
```bat
curl -X POST %N8N%/webhook/emc-comunicacion -H "Content-Type: application/json" -d "{\"comunicacion_id\":\"prueba-001\",\"canal\":\"email\",\"destino\":\"tucorreo@ejemplo.com\",\"contenido\":\"PRUEBA FLUJO 01 - rama email de EXPOINCO 2027\",\"empresa\":\"Empresa de Prueba\",\"contacto\":\"Contacto Prueba\",\"evento\":\"EXPOINCO 2027\"}"
```
✅ n8n ejecuta: Webhook → ¿Canal email? (true) → Enviar por Gmail →
Respuesta OK. Llega el correo al destino. La respuesta al curl es
`{"ok": true}`.

### 1.2 Rama WhatsApp
```bat
curl -X POST %N8N%/webhook/emc-comunicacion -H "Content-Type: application/json" -d "{\"comunicacion_id\":\"prueba-002\",\"canal\":\"whatsapp\",\"destino\":\"5917xxxxxxx\",\"contenido\":\"PRUEBA FLUJO 01 - rama WhatsApp de EXPOINCO 2027\",\"empresa\":\"Empresa de Prueba\",\"contacto\":\"Contacto Prueba\",\"evento\":\"EXPOINCO 2027\"}"
```
✅ Webhook → ¿Canal email? (false) → Enviar por WhatsApp → Respuesta OK.
Llega el mensaje de WhatsApp al destino.

### 1.3 Notificación a ejecutivo (mismo flujo)
El backend usa este flujo para notificar a los ejecutivos
(`notificar_multicanal`): simúlalo con `canal:"email"` y como `destino`
el correo del ejecutivo. ✅ El ejecutivo recibe el correo.

### 1.4 Verificación en el backend
Después de cada envío, el backend marca la comunicación como `enviada`:
```bat
curl "http://localhost:8000/api/v1/comunicaciones?limit=5" -H "Authorization: Bearer %TOKEN%"
```
✅ Las comunicaciones recientes figuran con `estado:"enviado"` (si el
webhook respondió) o `"error"` (si el flujo falló).

### 1.5 Prueba de error controlado
Envía un destinatario inválido (ej. `destino:"no-es-correo"`):
```bat
curl -X POST %N8N%/webhook/emc-comunicacion -H "Content-Type: application/json" -d "{\"comunicacion_id\":\"prueba-err\",\"canal\":\"email\",\"destino\":\"no-es-correo\",\"contenido\":\"prueba de error\",\"empresa\":\"X\",\"contacto\":\"X\",\"evento\":\"X\"}"
```
✅ El nodo de Gmail falla → la ejecución queda marcada con error en n8n y
el backend registra la comunicación con `estado:"error"`.

---

## FLUJO 02 — Liberación de reservas expiradas (`02-liberacion-reservas.json`)

**Disparador:** Schedule (cada 5 min). Para probarlo **sin esperar**:

### 2.1 Ejecución manual desde n8n
Abre el flujo en n8n → botón **Execute workflow** (▶). ✅ Ejecuta los
nodos: Autenticar en la API → Liberar reservas expiradas.

### 2.2 Equivalente desde cmd (lo que hace el flujo)
```bat
curl -X POST http://localhost:8000/api/v1/auth/login -H "Content-Type: application/x-www-form-urlencoded" -d "username=admin@emc.bo&password=Admin12345"
curl -X POST http://localhost:8000/api/v1/reservas/liberar-expiradas -H "Authorization: Bearer %TOKEN%"
```
✅ `{"reservas_liberadas": n}` — `n` > 0 si había bloqueos vencidos
(créalos desde la web y mueve el reloj o espera 30 min).

### 2.3 Verificación
```bat
curl "http://localhost:8000/api/v1/reservas?estado=expirado" -H "Authorization: Bearer %TOKEN%"
```
✅ Las reservas expiradas aparecen en ese estado y sus stands vuelven a
`disponible`.

---

## FLUJO 03 — Reporte diario de ocupación (`03-reporte-ocupacion-diario.json`)

**Disparador:** Schedule (08:00 América/La_Paz). Para probarlo sin esperar:

### 3.1 Ejecución manual desde n8n
Abre el flujo → **Execute workflow**. ✅ Nodos: Obtener disponibilidad →
Resumir ocupación → Enviar reporte por Gmail.

### 3.2 Equivalente desde cmd (datos que consume el flujo)
```bat
curl http://localhost:8000/api/v1/publico/stands
```
✅ JSON con los 52 stands (el nodo Code calcula % de ocupación).
Comprueba que llegó el correo con asunto
«EXPOINCO 2027 · Reporte de ocupación <fecha>» y el resumen con totales
por estado.

### 3.3 Prueba del cálculo (opcional, en el editor de n8n)
Ejecuta solo el nodo **Resumir ocupación** → en la salida verás
`{resumen, porcentaje, fecha}`. ✅ `porcentaje` coincide con el % del
dashboard del panel.

---

## Callback de estado (prueba del ciclo completo)

1. Envía una comunicación real por el flujo 01 (o desde el panel).
2. Simula que n8n reporta la entrega:
```bat
curl -X POST http://localhost:8000/api/v1/comunicaciones/callback -H "Content-Type: application/json" -H "X-Emc-Token: miclave" -d "{\"comunicacion_id\":\"ID_REAL\",\"estado\":\"entregado\"}"
```
✅ La comunicación pasa a `entregado` (usa el valor de `CALLBACK_TOKEN`
del `.env`; si está vacío, cualquier valor es aceptado).

---

## Checklist de las 3 pruebas

| Flujo | Cómo se dispara | ✅ Esperado |
|---|---|---|
| 01 comunicaciones | curl al webhook (email y whatsapp) | Mensaje enviado + `{"ok":true}` + comunicación `enviada` |
| 02 liberación | Execute workflow o curl | `reservas_liberadas` y stands liberados |
| 03 reporte | Execute workflow | Correo con resumen de ocupación |
