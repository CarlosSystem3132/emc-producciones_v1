/* Dashboard (métricas + gráficos) y Reportes del panel. */

import type { Lead, Reserva, Stand, Usuario, Zona } from '../panelApi';
import { AvisoError, Badge, Cargando, Tabla, fechaCorta, monto, useDatos } from './comun';

interface PropsDashboard {
  usuario: Usuario;
}

// ---------------------------------------------------------------------------
// Cálculos compartidos
// ---------------------------------------------------------------------------
function resumenStands(stands: Stand[]) {
  const total = stands.length;
  const porEstado: Record<string, number> = {
    disponible: 0,
    bloqueado_temporal: 0,
    reservado: 0,
    vendido: 0,
    no_disponible: 0,
  };
  for (const s of stands) porEstado[s.estado] = (porEstado[s.estado] ?? 0) + 1;
  const ocupados = porEstado.reservado + porEstado.vendido + porEstado.bloqueado_temporal;
  const porcentaje = total ? Math.round((ocupados / total) * 100) : 0;
  return { total, porEstado, ocupados, porcentaje };
}

// ---------------------------------------------------------------------------
// Dashboard
// ---------------------------------------------------------------------------
export function Dashboard({ usuario }: PropsDashboard) {
  const stands = useDatos<Stand[]>('/inventario/stands');
  const leads = useDatos<Lead[]>('/leads?limit=500');
  const reservas = useDatos<Reserva[]>('/reservas?limit=500');

  if (stands.cargando || leads.cargando || reservas.cargando) return <Cargando />;
  const error = stands.error ?? leads.error ?? reservas.error;
  if (error) return <AvisoError error={error} />;

  const listaStands = stands.datos ?? [];
  const listaLeads = (leads.datos ?? []).filter((l) => l.activo);
  const listaReservas = reservas.datos ?? [];

  const resumen = resumenStands(listaStands);
  const ventas = listaReservas.filter((r) => r.estado === 'vendido');
  const montoTotal = ventas.reduce(
    (acc, r) => acc + (typeof r.monto === 'string' ? parseFloat(r.monto) : r.monto ?? 0),
    0,
  );
  const leadsPorEstado: Record<string, number> = {};
  for (const l of listaLeads) leadsPorEstado[l.estado] = (leadsPorEstado[l.estado] ?? 0) + 1;

  const coloresDonut = {
    disponible: '#10b981',
    bloqueado_temporal: '#f59e0b',
    reservado: '#3b82f6',
    vendido: '#8b5cf6',
    no_disponible: '#9ca3af',
  };
  let acumulado = 0;
  const tramos: string[] = [];
  for (const [estado, color] of Object.entries(coloresDonut)) {
    const cantidad = resumen.porEstado[estado] ?? 0;
    if (!cantidad) continue;
    const inicio = acumulado;
    acumulado += (cantidad / Math.max(resumen.total, 1)) * 100;
    tramos.push(`${color} ${inicio}% ${acumulado}%`);
  }

  return (
    <>
      <div className="tarjetas">
        <div className="tarjeta">
          <div className="etiqueta">Ocupación del recinto</div>
          <div className="valor">{resumen.porcentaje}%</div>
          <div className="detalle">
            {resumen.ocupados} de {resumen.total} espacios comprometidos
          </div>
        </div>
        <div className="tarjeta">
          <div className="etiqueta">Stands disponibles</div>
          <div className="valor">{resumen.porEstado.disponible}</div>
          <div className="detalle">
            + {resumen.porEstado.bloqueado_temporal} en bloqueo temporal
          </div>
        </div>
        <div className="tarjeta">
          <div className="etiqueta">Ventas confirmadas</div>
          <div className="valor">{ventas.length}</div>
          <div className="detalle">{monto(montoTotal)} facturados</div>
        </div>
        <div className="tarjeta">
          <div className="etiqueta">Leads activos</div>
          <div className="valor">{listaLeads.length}</div>
          <div className="detalle">
            {leadsPorEstado.en_negociacion ?? 0} en negociación
          </div>
        </div>
      </div>

      <div className="panel-seccion">
        <h2>
          Estado de los stands <span className="sub">tiempo real</span>
        </h2>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
            gap: 24,
            alignItems: 'center',
          }}
        >
          <div
            className="dona"
            style={{ background: `conic-gradient(${tramos.join(', ') || '#e5e7eb 0 100%'})` }}
          >
            <div className="centro">
              <strong>{resumen.porcentaje}%</strong>
              <span>ocupado</span>
            </div>
          </div>
          <div className="barras">
            {Object.entries(coloresDonut).map(([estado, color]) => (
              <div className="barra-item" key={estado}>
                <div className="barra-cabecera">
                  <span>
                    <i
                      style={{
                        display: 'inline-block',
                        width: 10,
                        height: 10,
                        borderRadius: 3,
                        background: color,
                        marginRight: 6,
                      }}
                    />
                    {estado.replace(/_/g, ' ')}
                  </span>
                  <strong>{resumen.porEstado[estado] ?? 0}</strong>
                </div>
                <div className="barra-pista">
                  <div
                    className="barra-relleno"
                    style={{
                      width: `${((resumen.porEstado[estado] ?? 0) / Math.max(resumen.total, 1)) * 100}%`,
                      background: color,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="panel-seccion">
        <h2>
          Leads por estado <span className="sub">pipeline comercial</span>
        </h2>
        <div className="barras">
          {Object.entries(leadsPorEstado).length === 0 && (
            <div className="vacio">Sin leads registrados todavía.</div>
          )}
          {Object.entries(leadsPorEstado).map(([estado, cantidad]) => (
            <div className="barra-item" key={estado}>
              <div className="barra-cabecera">
                <span>{estado.replace(/_/g, ' ')}</span>
                <strong>{cantidad}</strong>
              </div>
              <div className="barra-pista">
                <div
                  className="barra-relleno"
                  style={{
                    width: `${(cantidad / Math.max(listaLeads.length, 1)) * 100}%`,
                  }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="panel-seccion">
        <h2>Últimas reservas</h2>
        {listaReservas.length === 0 ? (
          <div className="vacio">Aún no hay reservas registradas.</div>
        ) : (
          <Tabla columnas={['Fecha', 'Stand', 'Estado', 'Monto', 'Vence']}>
            {listaReservas.slice(0, 6).map((r) => (
              <tr key={r.id}>
                <td>{fechaCorta(r.created_at)}</td>
                <td>
                  <code>{r.stand_id.slice(0, 8)}</code>
                </td>
                <td>
                  <Badge estado={r.estado} />
                </td>
                <td>{monto(r.monto)}</td>
                <td>{fechaCorta(r.fecha_expiracion)}</td>
              </tr>
            ))}
          </Tabla>
        )}
      </div>
    </>
  );
}

// ---------------------------------------------------------------------------
// Reportes
// ---------------------------------------------------------------------------
export function Reportes({ usuario }: PropsDashboard) {
  const stands = useDatos<Stand[]>('/inventario/stands');
  const zonas = useDatos<Zona[]>('/inventario/zonas');
  const reservas = useDatos<Reserva[]>('/reservas?limit=500');
  const usuarios = useDatos<Usuario[]>(
    usuario.rol === 'admin' ? '/usuarios?limit=100' : null,
  );

  if (stands.cargando || zonas.cargando || reservas.cargando) return <Cargando />;
  const error = stands.error ?? zonas.error ?? reservas.error;
  if (error) return <AvisoError error={error} />;

  const listaStands = stands.datos ?? [];
  const listaZonas = zonas.datos ?? [];
  const listaReservas = reservas.datos ?? [];

  const filasZonas = listaZonas.map((z) => {
    const delZona = listaStands.filter((s) => s.zona_id === z.id);
    const vendidos = delZona.filter((s) => s.estado === 'vendido').length;
    const reservados = delZona.filter(
      (s) => s.estado === 'reservado' || s.estado === 'bloqueado_temporal',
    ).length;
    const disponibles = delZona.filter((s) => s.estado === 'disponible').length;
    const porcentaje = delZona.length
      ? Math.round(((vendidos + reservados) / delZona.length) * 100)
      : 0;
    return { zona: z.nombre, tipo: z.tipo, total: delZona.length, vendidos, reservados, disponibles, porcentaje };
  });

  const ventas = listaReservas.filter((r) => r.estado === 'vendido');
  const montoTotal = ventas.reduce(
    (acc, r) => acc + (typeof r.monto === 'string' ? parseFloat(r.monto) : r.monto ?? 0),
    0,
  );

  return (
    <>
      <div className="tarjetas">
        <div className="tarjeta">
          <div className="etiqueta">Ingreso por ventas</div>
          <div className="valor">{monto(montoTotal)}</div>
          <div className="detalle">{ventas.length} stands vendidos</div>
        </div>
        <div className="tarjeta">
          <div className="etiqueta">Reservas activas</div>
          <div className="valor">
            {
              listaReservas.filter((r) => r.estado === 'bloqueado' || r.estado === 'reservado')
                .length
            }
          </div>
          <div className="detalle">bloqueadas o en negociación</div>
        </div>
        <div className="tarjeta">
          <div className="etiqueta">Reservas expiradas</div>
          <div className="valor">
            {listaReservas.filter((r) => r.estado === 'expirado').length}
          </div>
          <div className="detalle">oportunidades para retomar</div>
        </div>
      </div>

      <div className="panel-seccion">
        <h2>
          Avance de ocupación por zona <span className="sub">meta: 100%</span>
        </h2>
        {filasZonas.length === 0 ? (
          <div className="vacio">Carga el inventario para ver los reportes por zona.</div>
        ) : (
          <Tabla columnas={['Zona', 'Tipo', 'Stands', 'Vendidos', 'Reservados', 'Disponibles', 'Avance']}>
            {filasZonas.map((f) => (
              <tr key={f.zona}>
                <td>{f.zona}</td>
                <td>{f.tipo}</td>
                <td>{f.total}</td>
                <td>{f.vendidos}</td>
                <td>{f.reservados}</td>
                <td>{f.disponibles}</td>
                <td style={{ minWidth: 140 }}>
                  <div className="barra-pista">
                    <div className="barra-relleno" style={{ width: `${f.porcentaje}%` }} />
                  </div>
                  <small>{f.porcentaje}%</small>
                </td>
              </tr>
            ))}
          </Tabla>
        )}
      </div>

      {usuario.rol === 'admin' && usuarios.datos && (
        <div className="panel-seccion">
          <h2>
            Equipo comercial <span className="sub">carga de cartera</span>
          </h2>
          <Tabla columnas={['Ejecutivo', 'Correo', 'Rol', 'Estado']}>
            {usuarios.datos.map((u) => (
              <tr key={u.id}>
                <td>{u.nombre_completo}</td>
                <td>{u.email}</td>
                <td>{u.rol}</td>
                <td>
                  <Badge estado={u.estado} />
                </td>
              </tr>
            ))}
          </Tabla>
        </div>
      )}
    </>
  );
}
