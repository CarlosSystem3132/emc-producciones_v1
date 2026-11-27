/* Operación: reservas y notificaciones. */

import { useState } from 'react';
import type { Notificacion, Reserva, Usuario } from '../panelApi';
import { api } from '../panelApi';
import { AvisoError, Badge, Cargando, Tabla, fechaCorta, monto, useDatos } from './comun';

interface Props {
  usuario: Usuario;
}

// ===========================================================================
// Reservas
// ===========================================================================
export function ReservasVista({ usuario }: Props) {
  const [filtroEstado, setFiltroEstado] = useState('');
  const reservas = useDatos<Reserva[]>(
    `/reservas?limit=500${filtroEstado ? `&estado=${filtroEstado}` : ''}`,
  );
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const esAdmin = usuario.rol === 'admin';

  const accion = async (
    ruta: string,
    metodo: string,
    cuerpo: Record<string, unknown> | null,
    mensaje: string,
  ) => {
    setError(null);
    try {
      await api(ruta, {
        method: metodo,
        body: cuerpo ? JSON.stringify(cuerpo) : undefined,
      });
      setAviso(mensaje);
      reservas.recargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'La operación falló');
    }
  };

  const confirmar = (r: Reserva) =>
    accion(`/reservas/${r.id}/confirmar`, 'POST', null, 'Reserva confirmada (negociación activa)');

  const extender = (r: Reserva, minutos: number) => {
    const motivo = window.prompt(`Motivo de la extensión de ${minutos} minutos:`);
    if (!motivo) return;
    accion(
      `/reservas/${r.id}/extender`,
      'POST',
      { minutos, motivo },
      `Reserva extendida ${minutos} minutos`,
    );
  };

  const vender = (r: Reserva) => {
    const montoStr = window.prompt('Monto de la venta ($us):');
    if (!montoStr) return;
    const valor = parseFloat(montoStr);
    if (Number.isNaN(valor) || valor <= 0) {
      setError('Ingresa un monto válido');
      return;
    }
    accion(`/reservas/${r.id}/vender`, 'POST', { monto: valor }, `¡Venta registrada por $us ${valor}!`);
  };

  const cancelar = (r: Reserva) => {
    const motivo = window.prompt('Motivo de la cancelación (opcional):') ?? undefined;
    accion(
      `/reservas/${r.id}/cancelar`,
      'POST',
      { motivo: motivo || null },
      'Reserva cancelada y stand liberado',
    );
  };

  const liberarExpiradas = () =>
    accion('/reservas/liberar-expiradas', 'POST', null, 'Liberación de expirados ejecutada');

  return (
    <div className="panel-seccion">
      <h2>
        Reservas <span className="sub">{(reservas.datos ?? []).length} registros</span>
        {esAdmin && (
          <button
            type="button"
            className="btn-mini"
            style={{ marginLeft: 'auto' }}
            onClick={liberarExpiradas}
          >
            Liberar expiradas ahora
          </button>
        )}
      </h2>

      <div className="filtros">
        <div className="campo">
          <label>Estado</label>
          <select value={filtroEstado} onChange={(e) => setFiltroEstado(e.target.value)}>
            <option value="">Todas</option>
            <option value="bloqueado">Bloqueado (30 min)</option>
            <option value="reservado">Reservado</option>
            <option value="vendido">Vendido</option>
            <option value="expirado">Expirado</option>
            <option value="cancelado">Cancelado</option>
          </select>
        </div>
      </div>

      {aviso && <div className="mensaje-ok">{aviso}</div>}
      {error && <div className="mensaje-error">{error}</div>}

      {reservas.cargando ? (
        <Cargando />
      ) : reservas.error ? (
        <AvisoError error={reservas.error} />
      ) : (reservas.datos ?? []).length === 0 ? (
        <div className="vacio">No hay reservas con este filtro.</div>
      ) : (
        <Tabla columnas={['Creada', 'Estado', 'Vence', 'Extensión', 'Monto', 'Acciones']}>
          {(reservas.datos ?? []).map((r) => (
            <tr key={r.id}>
              <td>{fechaCorta(r.created_at)}</td>
              <td>
                <Badge estado={r.estado} />
              </td>
              <td>{fechaCorta(r.fecha_expiracion)}</td>
              <td>
                {r.fecha_extension
                  ? `Sí · ${fechaCorta(r.fecha_extension)}`
                  : '—'}
              </td>
              <td>{monto(r.monto)}</td>
              <td>
                <div className="acciones">
                  {r.estado === 'bloqueado' && (
                    <>
                      <button type="button" className="btn-mini primario" onClick={() => confirmar(r)}>
                        Confirmar
                      </button>
                      <button type="button" className="btn-mini" onClick={() => extender(r, 30)}>
                        +30 min
                      </button>
                      <button type="button" className="btn-mini" onClick={() => extender(r, 60)}>
                        +60 min
                      </button>
                    </>
                  )}
                  {r.estado === 'reservado' && (
                    <>
                      <button type="button" className="btn-mini primario" onClick={() => vender(r)}>
                        Registrar venta
                      </button>
                      {!r.fecha_extension && (
                        <>
                          <button type="button" className="btn-mini" onClick={() => extender(r, 30)}>
                            +30 min
                          </button>
                          <button type="button" className="btn-mini" onClick={() => extender(r, 60)}>
                            +60 min
                          </button>
                        </>
                      )}
                    </>
                  )}
                  {(r.estado === 'bloqueado' || r.estado === 'reservado') && (
                    <button type="button" className="btn-mini peligro" onClick={() => cancelar(r)}>
                      Cancelar
                    </button>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </Tabla>
      )}
    </div>
  );
}

// ===========================================================================
// Notificaciones
// ===========================================================================
export function NotificacionesVista({ usuario: _usuario }: Props) {
  const notificaciones = useDatos<Notificacion[]>('/notificaciones?limit=100');
  const [error, setError] = useState<string | null>(null);

  const marcarLeida = async (n: Notificacion) => {
    setError(null);
    try {
      await api(`/notificaciones/${n.id}/leer`, { method: 'POST' });
      notificaciones.recargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo marcar');
    }
  };

  return (
    <div className="panel-seccion">
      <h2>
        Notificaciones <span className="sub">panel del ejecutivo</span>
      </h2>
      {error && <div className="mensaje-error">{error}</div>}
      {notificaciones.cargando ? (
        <Cargando />
      ) : notificaciones.error ? (
        <AvisoError error={notificaciones.error} />
      ) : (notificaciones.datos ?? []).length === 0 ? (
        <div className="vacio">No tienes notificaciones.</div>
      ) : (
        <Tabla columnas={['Fecha', 'Tipo', 'Título', 'Mensaje', 'Estado', '']}>
          {(notificaciones.datos ?? []).map((n) => (
            <tr key={n.id}>
              <td>{fechaCorta(n.created_at)}</td>
              <td>{n.tipo}</td>
              <td>
                <strong>{n.titulo}</strong>
              </td>
              <td style={{ maxWidth: 320 }}>{n.mensaje}</td>
              <td>
                <Badge estado={n.estado} />
              </td>
              <td>
                {n.estado === 'pendiente' && (
                  <button type="button" className="btn-mini" onClick={() => marcarLeida(n)}>
                    Marcar leída
                  </button>
                )}
              </td>
            </tr>
          ))}
        </Tabla>
      )}
    </div>
  );
}
