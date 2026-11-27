# Guía de pruebas visuales (desde el frontend)

Cómo probar **todas** las funcionalidades navegando la interfaz: dónde
ingresar, qué datos usar y qué resultado esperar. Marca ✅ si ves lo
esperado.

**Preparación (una sola vez):**
```bash
docker compose up --build
docker compose exec api alembic upgrade head
docker compose exec api python scripts/seed_admin.py --email admin@emc.bo --password Admin12345
docker compose exec api python scripts/seed_inventario.py
docker compose exec api python scripts/seed_agentes.py
docker compose exec api python scripts/seed_demo.py
```

---

## PRUEBA 1 — Login del panel
1. Abre `http://localhost:4321/panel`.
2. Ingresa `admin@emc.bo` / `Admin12345`.
3. ✅ Esperado: dashboard con tarjetas de ocupación y gráficos.
4. Cierra sesión (botón inferior del menú) e ingresa como
   `ana.perez@emc.bo` / `demo12345`.
5. ✅ Esperado: mismo panel SIN la sección «Equipo» ni «Agentes IA».

## PRUEBA 2 — Dashboard y métricas
1. Como admin, sección **Dashboard**.
2. ✅ Esperado: % de ocupación > 0 (los 52 stands cargados), donut con
   colores, pipeline de leads (las 5 empresas demo generaron leads),
   últimas reservas (vacío hasta la Prueba 6).

## PRUEBA 3 — Stands: tabla y gráfico
1. Sección **Stands** → botón **▦ Tabla**.
2. ✅ Esperado: 52 filas `ST-01`…`ST-52`, zona, tipo, dimensiones
   3 × 3 m, precio $us 882, estado Disponible.
3. Filtra por Zona «Lateral Este» → ✅ solo sus stands.
4. Botón **▨ Gráfico** → ✅ mapa de cuadros estilo web: fondo oscuro,
   disponibles en amarillo, leyenda y barras de ocupación por zona.
5. Como admin, cambia el estado de `ST-52` a `no_disponible` → ✅ la fila
   y el tile cambian de estado.

## PRUEBA 4 — Equipo de ventas (solo admin)
1. Sección **Equipo** → ✅ 4 ejecutivos demo listados (uno sin WhatsApp:
   Luis Fernández).
2. Crea un usuario: nombre «Prueba Panel», correo `prueba@emc.bo`,
   contraseña `prueba1234`, rol Ejecutivo.
3. ✅ Esperado: aparece en la lista con estado Activo.
4. Pulsa **Bloquear** en «Prueba Panel» → ✅ badge cambia a Bloqueado.
5. Intenta iniciar sesión con esa cuenta en otra pestaña → ✅ rechazado
   (cuenta no activa). Actívalo de nuevo.

## PRUEBA 5 — Empresas, contactos y seguimiento
1. Sección **Empresas** → ✅ 5 empresas demo (Cerabol, Soboce…).
2. Busca `ceramica` → ✅ aparece Cerabol.
3. Pulsa **Ver** en Cerabol → ✅ contacto «Juan Ruiz» + **Estado de
   seguimiento** (línea de tiempo; vacío al inicio, se llena con las
   pruebas siguientes).
4. Registra una empresa nueva: razón social «Empresa de Prueba S.A.»,
   rubro «pruebas», ciudad «El Alto» → ✅ aparece en la lista.
5. Registra otra vez «Empresa de Prueba S.A.» → ✅ error 409 «Ya existe…».

## PRUEBA 6 — Reserva desde la web pública (flujo completo)
1. Abre `http://localhost:4321` (sin sesión) → baja al plano.
2. ✅ Esperado: el plano carga con disponibilidad real (si un stand está
   vendido desde el panel, se pinta como reservado).
3. Clic en el stand **ST-10** → panel derecho muestra medidas y tarifa.
4. Completa el formulario «Registro rápido de reserva»:
   - Razón social: `Comercial Andina S.R.L.`
   - Contacto: `Pedro López` · WhatsApp: `59176666666` · correo:
     `pedro@andina.bo` · rubro: `ferreteria` · ciudad: `Oruro`
5. Pulsa **Reservar este Stand** → ✅ mensaje de confirmación «Reserva
   temporal registrada… bloqueado 30 minutos» y el stand queda como
   ocupado en el plano.
6. Como ejecutivo asignado (el sistema reparte equitativamente) →
   sección **Notificaciones** → ✅ «Nueva reserva temporal: stand ST-10».
7. Sección **Reservas** → ✅ la reserva en estado «Bloqueado» con
   vencimiento.

## PRUEBA 7 — Ciclo de vida de la reserva
1. (Ejecutivo) En **Reservas**, la reserva de ST-10 → **Confirmar** →
   ✅ estado «Reservado» y el vencimiento desaparece.
2. **+30 min** → escribe «negociación activa» → ✅ aparece «Sí · fecha»
   en Extensión.
3. **Registrar venta** → monto `882` → ✅ estado «Vendido», stand ST-10
   vendido en la vista de stands.
4. Crea otra reserva desde la web (ST-11) y pulsa **Cancelar** →
   ✅ el stand vuelve a Disponible.
5. Crea otra (ST-12) y **no hagas nada 30 minutos** (o pulsa como admin
   «Liberar expiradas ahora») → ✅ pasa a «Expirado» y el stand se libera.

## PRUEBA 8 — Leads
1. Sección **Leads** → ✅ leads de las empresas demo + de las reservas
   (estado `reserva_temporal`).
2. Cambia el estado de un lead a `en_negociacion` → ✅ badge actualizado.
3. Abre **Empresas → Ver** (la empresa del lead) → ✅ la línea de tiempo
   registra el «cambio_estado».

## PRUEBA 9 — Plantillas con campos visuales
1. Sección **Comunicación** → formulario «Plantillas».
2. Nombre: `Invitación de prueba` · tipo Invitación · canal Email.
3. Pulsa los botones **+ Nombre del contacto**, **+ Nombre de la empresa**,
   **+ Nombre del ejecutivo** y escribe texto alrededor.
4. ✅ Esperado: la vista previa muestra «Juan Ruiz», «Cerabol S.A.»,
   «Ana Pérez» (datos de ejemplo) — nunca verás llaves `{{ }}`.
5. **Crear plantilla** → ✅ aparece en la lista marcada «del
   administrador».

## PRUEBA 10 — Propuesta PDF
1. Sección **Comunicación → Propuestas comerciales**.
2. Elige «Cerabol S.A.», condiciones «Pago 50% anticipo», **Generar PDF**.
3. ✅ Esperado: «Propuesta generada: propuesta-Cerabol…pdf».
4. **Descargar PDF** → ✅ se descarga y contiene datos de la empresa,
   inversión y tu contacto.

## PRUEBA 11 — Campañas con aprobación humana
1. Sección **Comunicación → Campañas**: nombre «Campaña prueba»,
   segmento `todos`, plantilla «Invitación de prueba», canal Email,
   límite 10 → **Crear campaña** → ✅ estado «borrador».
2. **Aprobar** → ✅ estado «aprobada».
3. **Enviar ahora** → ✅ reporte (procesados/enviados/omitidos) y las
   comunicaciones aparecen en `GET /comunicaciones` (Swagger).

## PRUEBA 12 — Chat público con respuestas automáticas
1. Web pública → botón **💬** (abajo a la izquierda).
2. Escribe `¿Cuándo se realiza el evento?` → ✅ respuesta inmediata con
   fechas y sede (sin IA — sin demora).
3. Escribe `¿Cuántos stands hay disponibles?` → ✅ números REALES de la BD.
4. Escribe `¿Qué paquetes tienen?` → ✅ Oro/Platino/Diamante con precios.
5. Escribe algo sin coincidencia, ej. `¿Me regalan un descuento?` →
   ✅ responde la IA (puede tardar unos segundos) y nunca promete
   descuentos.

## PRUEBA 13 — Agentes IA (solo admin)
1. Sección **Agentes IA** → ✅ 4 agentes con objetivo/meta/reglas.
2. Cambia el Modo del Agente 3 a `automatico` → **Guardar agente** →
   ✅ aviso de guardado.
3. **Estrategia → Generar propuesta** → ✅ aparece una propuesta con
   secciones (diagnóstico, segmentos, cronograma…).
4. **✅ Aprobar estrategia** → ✅ badge «aprobada / vigente».
5. **Prospección**: consulta `fábricas de cerámica en Bolivia`,
   cantidad 5 → **Ejecutar prospección** → ✅ sin API key: devuelve el
   «Plan de búsqueda recomendado» (lista); con API key: reporte de
   encontradas/registradas/reparto.
6. **Difusión → Organizar envíos ahora** → ✅ resumen (enviadas o
   «por confirmar» según configuración).
7. **Preguntas frecuentes**: crea «¿Tienen estacionamiento?» con respuesta
   «Sí, el Polideportivo cuenta con estacionamiento.» → pruébala en el
   chat → ✅ respuesta automática.
8. **Configuración por acción**: cambia `envio_invitacion` a
   `automatico` → ✅ la tabla refleja el cambio.

## PRUEBA 14 — Aprobaciones (ejecutivo)
1. Con el Agente 3 en modo `confirmacion`, pulsa «Organizar envíos ahora»
   (admin).
2. Ingresa como `ana.perez@emc.bo` → sección **Aprobaciones** → ✅ los
   mensajes pendientes con su contenido.
3. **✅ Aprobar y enviar** → ✅ aviso «Mensaje enviado» y la comunicación
   queda registrada (Swagger `GET /comunicaciones`).
4. **✕ Rechazar** en otro → ✅ desaparece de pendientes.

## PRUEBA 15 — Notificaciones multi-canal
1. Desde la web registra una empresa nueva (formulario del plano o
   reserva) → ✅ el ejecutivo asignado ve la notificación en su panel.
2. ✅ Con n8n configurado: recibe correo (y WhatsApp si tiene número).
3. Con Luis Fernández (sin WhatsApp) asignado → ✅ solo panel y correo.

---
**Registro sugerido:** marca cada prueba como ✅/❌ y guarda los fallos
con captura + mensaje de error para corregirlos.
