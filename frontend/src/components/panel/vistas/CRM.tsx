/* Gestión comercial: ejecutivos, empresas y leads. */

import { Fragment, useState } from 'react';
import type { FormEvent } from 'react';
import type { Empresa, Lead, Usuario } from '../panelApi';
import { api } from '../panelApi';
import { AvisoError, Badge, Cargando, Tabla, fechaCorta, useDatos } from './comun';

interface Props {
  usuario: Usuario;
}

// ===========================================================================
// Ejecutivos (solo administrador)
// ===========================================================================
export function EjecutivosVista({ usuario }: Props) {
  const usuarios = useDatos<Usuario[]>('/usuarios?limit=200');
  const [form, setForm] = useState({
    nombre_completo: '',
    email: '',
    contrasena: '',
    whatsapp: '',
    correo_contacto: '',
    cargo: 'Ejecutivo de ventas',
    especialidad: '',
    rol: 'ejecutivo',
  });
  const [enviando, setEnviando] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (usuario.rol !== 'admin') {
    return <div className="vacio">Esta sección es exclusiva del administrador.</div>;
  }
  if (usuarios.cargando) return <Cargando />;
  if (usuarios.error) return <AvisoError error={usuarios.error} />;

  const cambiarEstado = async (u: Usuario, estado: 'activo' | 'bloqueado' | 'inactivo') => {
    setError(null);
    try {
      await api(`/usuarios/${u.id}`, { method: 'PATCH', body: JSON.stringify({ estado }) });
      setAviso(`${u.nombre_completo}: estado ${estado}`);
      usuarios.recargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo actualizar');
    }
  };

  const crear = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setEnviando(true);
    setError(null);
    try {
      await api('/usuarios', { method: 'POST', body: JSON.stringify(form) });
      setAviso(`Usuario ${form.email} creado`);
      setForm({ ...form, nombre_completo: '', email: '', contrasena: '', whatsapp: '', correo_contacto: '', especialidad: '' });
      usuarios.recargar();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo crear el usuario');
    } finally {
      setEnviando(false);
    }
  };

  return (
    <>
      <div className="panel-seccion">
        <h2>
          Equipo de ventas <span className="sub">{(usuarios.datos ?? []).length} usuarios</span>
        </h2>
        {aviso && <div className="mensaje-ok">{aviso}</div>}
        {error && <div className="mensaje-error">{error}</div>}
        <Tabla columnas={['Nombre', 'Correo', 'WhatsApp', 'Rol', 'Estado', 'Acciones']}>
          {(usuarios.datos ?? []).map((u) => (
            <tr key={u.id}>
              <td>{u.nombre_completo}</td>
              <td>{u.email}</td>
              <td>{u.whatsapp ?? '—'}</td>
              <td>{u.rol}</td>
              <td>
                <Badge estado={u.estado} />
              </td>
              <td>
                <div className="acciones">
                  {u.estado !== 'activo' && (
                    <button type="button" className="btn-mini" onClick={() => cambiarEstado(u, 'activo')}>
                      Activar
                    </button>
                  )}
                  {u.estado === 'activo' && (
                    <button type="button" className="btn-mini" onClick={() => cambiarEstado(u, 'bloqueado')}>
                      Bloquear
                    </button>
                  )}
                  {u.estado !== 'inactivo' && (
                    <button type="button" className="btn-mini peligro" onClick={() => cambiarEstado(u, 'inactivo')}>
                      Desactivar
                    </button>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </Tabla>
      </div>

      <div className="panel-seccion">
        <h2>Crear usuario</h2>
        <form className="formulario" onSubmit={crear}>
          <div className="campo">
            <label>Nombre completo *</label>
            <input
              required
              value={form.nombre_completo}
              onChange={(e) => setForm({ ...form, nombre_completo: e.target.value })}
            />
          </div>
          <div className="campo">
            <label>Correo *</label>
            <input
              required
              type="email"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
          </div>
          <div className="campo">
            <label>Contraseña * (mín. 8)</label>
            <input
              required
              type="password"
              minLength={8}
              value={form.contrasena}
              onChange={(e) => setForm({ ...form, contrasena: e.target.value })}
            />
          </div>
          <div className="campo">
            <label>WhatsApp</label>
            <input
              value={form.whatsapp}
              onChange={(e) => setForm({ ...form, whatsapp: e.target.value })}
              placeholder="591 7xxxxxxx"
            />
          </div>
          <div className="campo">
            <label>Correo de contacto</label>
            <input
              type="email"
              value={form.correo_contacto}
              onChange={(e) => setForm({ ...form, correo_contacto: e.target.value })}
            />
          </div>
          <div className="campo">
            <label>Rol</label>
            <select value={form.rol} onChange={(e) => setForm({ ...form, rol: e.target.value })}>
              <option value="ejecutivo">Ejecutivo</option>
              <option value="presidencia">Presidencia</option>
              <option value="admin">Administrador</option>
            </select>
          </div>
          <div className="campo">
            <label>Cargo</label>
            <input value={form.cargo} onChange={(e) => setForm({ ...form, cargo: e.target.value })} />
          </div>
          <div className="campo">
            <label>Especialidad</label>
            <input
              value={form.especialidad}
              onChange={(e) => setForm({ ...form, especialidad: e.target.value })}
            />
          </div>
          <div style={{ gridColumn: '1 / -1' }}>
            <button type="submit" className="btn-mini primario" disabled={enviando}>
              {enviando ? 'Guardando…' : 'Crear usuario'}
            </button>
          </div>
        </form>
      </div>
    </>
  );
}

// ===========================================================================
// Empresas
// ===========================================================================
export function EmpresasVista({ usuario }: Props) {
  const [busqueda, setBusqueda] = useState('');
  const empresas = useDatos<Empresa[]>(
    `/empresas?limit=200${busqueda ? `&q=${encodeURIComponent(busqueda)}` : ''}`,
  );
  const [form, setForm] = useState({
    razon_social: '',
    nombre_comercial: '',
    rubro: '',
    ciudad: '',
  });
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ampliada, setAmpliada] = useState<string | null>(null);

  const puedeCrear = usuario.rol !== 'presidencia';

  const crear = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError(null);
    try {
      await api('/empresas', {
        method: 'POST',
        body: JSON.stringify({
          razon_social: form.razon_social,
          nombre_comercial: form.nombre_comercial || null,
          rubro: form.rubro || null,
          ciudad: form.ciudad || null,
        }),
      });
      setAviso(`Empresa ${form.razon_social} registrada`);
      setForm({ razon_social: '', nombre_comercial: '', rubro: '', ciudad: '' });
      empresas.recargar();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo registrar');
    }
  };

  return (
    <>
      <div className="panel-seccion">
        <h2>
          Empresas <span className="sub">cartera comercial</span>
        </h2>
        <div className="filtros">
          <div className="campo">
            <label>Buscar (razón social, rubro, ciudad)</label>
            <input
              value={busqueda}
              onChange={(e) => setBusqueda(e.target.value)}
              placeholder="Buscar…"
            />
          </div>
        </div>
        {aviso && <div className="mensaje-ok">{aviso}</div>}
        {error && <div className="mensaje-error">{error}</div>}
        {empresas.cargando ? (
          <Cargando />
        ) : empresas.error ? (
          <AvisoError error={empresas.error} />
        ) : (empresas.datos ?? []).length === 0 ? (
          <div className="vacio">No hay empresas registradas. Importa tu base de clientes o crea una.</div>
        ) : (
          <Tabla columnas={['Razón social', 'Rubro', 'Ciudad', 'Origen', 'Estado', 'Contactos']}>
            {(empresas.datos ?? []).map((emp) => (
              <Fragment key={emp.id}>
                <tr>
                  <td>
                    <strong>{emp.razon_social}</strong>
                    {emp.nombre_comercial ? ` · ${emp.nombre_comercial}` : ''}
                  </td>
                  <td>{emp.rubro ?? '—'}</td>
                  <td>{emp.ciudad ?? '—'}</td>
                  <td>{emp.origen ?? '—'}</td>
                  <td>{emp.estado ?? '—'}</td>
                  <td>
                    <button
                      type="button"
                      className="btn-mini"
                      onClick={() => setAmpliada(ampliada === emp.id ? null : emp.id)}
                    >
                      {ampliada === emp.id ? 'Ocultar' : 'Ver'}
                    </button>
                  </td>
                </tr>
                {ampliada === emp.id && (
                  <tr key={`${emp.id}-detalle`}>
                    <td colSpan={6} style={{ background: 'var(--concrete)' }}>
                      {emp.contactos && emp.contactos.length > 0 ? (
                        <ul style={{ margin: 0, paddingLeft: 18, fontSize: '0.84rem' }}>
                          {emp.contactos.map((c) => (
                            <li key={c.id}>
                              <strong>{c.nombre}</strong>
                              {c.cargo ? ` — ${c.cargo}` : ''} · {c.email ?? 'sin correo'} ·{' '}
                              {c.whatsapp ?? 'sin WhatsApp'}
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <em style={{ fontSize: '0.82rem' }}>Sin contactos registrados.</em>
                      )}
                      <TimelineEmpresa empresaId={emp.id} />
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </Tabla>
        )}
      </div>

      {puedeCrear && (
        <div className="panel-seccion">
          <h2>Registrar empresa</h2>
          <form className="formulario" onSubmit={crear}>
            <div className="campo">
              <label>Razón social *</label>
              <input
                required
                value={form.razon_social}
                onChange={(e) => setForm({ ...form, razon_social: e.target.value })}
              />
            </div>
            <div className="campo">
              <label>Nombre comercial</label>
              <input
                value={form.nombre_comercial}
                onChange={(e) => setForm({ ...form, nombre_comercial: e.target.value })}
              />
            </div>
            <div className="campo">
              <label>Rubro</label>
              <input value={form.rubro} onChange={(e) => setForm({ ...form, rubro: e.target.value })} />
            </div>
            <div className="campo">
              <label>Ciudad</label>
              <input value={form.ciudad} onChange={(e) => setForm({ ...form, ciudad: e.target.value })} />
            </div>
            <div style={{ gridColumn: '1 / -1' }}>
              <button type="submit" className="btn-mini primario">
                Registrar empresa
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}

// ===========================================================================
// Leads
// ===========================================================================
const ESTADOS_LEAD = [
  'prospecto',
  'contactado',
  'interesado',
  'propuesta_enviada',
  'en_negociacion',
  'reserva_temporal',
  'reservado',
  'vendido',
  'descartado',
];

export function LeadsVista({ usuario }: Props) {
  const [filtroEstado, setFiltroEstado] = useState('');
  const leads = useDatos<Lead[]>(
    `/leads?limit=500${filtroEstado ? `&estado=${filtroEstado}` : ''}`,
  );
  const empresas = useDatos<Empresa[]>('/empresas?limit=500');
  const [form, setForm] = useState({ empresa_id: '', rubro: '', prioridad: 'media' });
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const puedeCrear = usuario.rol !== 'presidencia';

  const cambiarEstado = async (lead: Lead, estado: string) => {
    setError(null);
    try {
      await api(`/leads/${lead.id}/estado`, {
        method: 'POST',
        body: JSON.stringify({ estado, motivo: 'Cambio desde el panel' }),
      });
      setAviso(`Lead actualizado a ${estado.replace(/_/g, ' ')}`);
      leads.recargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo actualizar');
    }
  };

  const crear = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError(null);
    try {
      await api('/leads', {
        method: 'POST',
        body: JSON.stringify({
          empresa_id: form.empresa_id,
          rubro: form.rubro || null,
          prioridad: form.prioridad,
        }),
      });
      setAviso('Lead creado');
      setForm({ empresa_id: '', rubro: '', prioridad: 'media' });
      leads.recargar();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo crear');
    }
  };

  return (
    <>
      <div className="panel-seccion">
        <h2>
          Leads y oportunidades <span className="sub">{(leads.datos ?? []).length} registros</span>
        </h2>
        <div className="filtros">
          <div className="campo">
            <label>Estado</label>
            <select value={filtroEstado} onChange={(e) => setFiltroEstado(e.target.value)}>
              <option value="">Todos</option>
              {ESTADOS_LEAD.map((est) => (
                <option key={est} value={est}>
                  {est.replace(/_/g, ' ')}
                </option>
              ))}
            </select>
          </div>
        </div>
        {aviso && <div className="mensaje-ok">{aviso}</div>}
        {error && <div className="mensaje-error">{error}</div>}
        {leads.cargando ? (
          <Cargando />
        ) : leads.error ? (
          <AvisoError error={leads.error} />
        ) : (leads.datos ?? []).length === 0 ? (
          <div className="vacio">Sin leads con este filtro.</div>
        ) : (
          <Tabla
            columnas={
              puedeCrear
                ? ['Fecha', 'Origen', 'Rubro', 'Prioridad', 'Estado', 'Cambiar estado']
                : ['Fecha', 'Origen', 'Rubro', 'Prioridad', 'Estado']
            }
          >
            {(leads.datos ?? []).map((l) => (
              <tr key={l.id}>
                <td>{fechaCorta(l.created_at)}</td>
                <td>{l.origen ?? '—'}</td>
                <td>{l.rubro ?? '—'}</td>
                <td>{l.prioridad ?? '—'}</td>
                <td>
                  <Badge estado={l.estado} />
                </td>
                {puedeCrear && (
                  <td>
                    <select
                      value={l.estado}
                      onChange={(e) => cambiarEstado(l, e.target.value)}
                      style={{
                        padding: '6px 8px',
                        borderRadius: 8,
                        border: '1px solid var(--ink-border)',
                        fontSize: '0.76rem',
                      }}
                    >
                      {ESTADOS_LEAD.map((est) => (
                        <option key={est} value={est}>
                          {est.replace(/_/g, ' ')}
                        </option>
                      ))}
                    </select>
                  </td>
                )}
              </tr>
            ))}
          </Tabla>
        )}
      </div>

      {puedeCrear && (
        <div className="panel-seccion">
          <h2>Crear lead</h2>
          <form className="formulario" onSubmit={crear}>
            <div className="campo">
              <label>Empresa *</label>
              <select
                required
                value={form.empresa_id}
                onChange={(e) => setForm({ ...form, empresa_id: e.target.value })}
              >
                <option value="">Selecciona…</option>
                {(empresas.datos ?? []).map((emp) => (
                  <option key={emp.id} value={emp.id}>
                    {emp.razon_social}
                  </option>
                ))}
              </select>
            </div>
            <div className="campo">
              <label>Rubro</label>
              <input value={form.rubro} onChange={(e) => setForm({ ...form, rubro: e.target.value })} />
            </div>
            <div className="campo">
              <label>Prioridad</label>
              <select
                value={form.prioridad}
                onChange={(e) => setForm({ ...form, prioridad: e.target.value })}
              >
                <option value="alta">Alta</option>
                <option value="media">Media</option>
                <option value="baja">Baja</option>
              </select>
            </div>
            <div style={{ gridColumn: '1 / -1' }}>
              <button type="submit" className="btn-mini primario">
                Crear lead
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}

// ===========================================================================
// Línea de tiempo de seguimiento de la empresa
// ===========================================================================
interface EventoSeguimiento {
  fecha: string;
  tipo: string;
  titulo: string;
  detalle?: string | null;
  estado?: string | null;
}

function TimelineEmpresa({ empresaId }: { empresaId: string }) {
  const eventos = useDatos<EventoSeguimiento[]>(`/empresas/${empresaId}/seguimiento`);

  if (eventos.cargando) return <div className="vacio">Cargando seguimiento…</div>;
  if (eventos.error) return <AvisoError error={eventos.error} />;
  if ((eventos.datos ?? []).length === 0) {
    return (
      <p style={{ marginTop: 12, fontSize: '0.82rem', color: 'var(--steel)' }}>
        Sin seguimiento registrado todavía.
      </p>
    );
  }

  return (
    <div style={{ marginTop: 14 }}>
      <strong style={{ fontSize: '0.85rem' }}>Estado de seguimiento</strong>
      <ol style={{ margin: '8px 0 0', paddingLeft: 18, fontSize: '0.82rem', lineHeight: 1.7 }}>
        {(eventos.datos ?? []).slice(0, 15).map((ev, i) => (
          <li key={i}>
            <span style={{ color: 'var(--steel)' }}>{fechaCorta(ev.fecha)}</span> ·{' '}
            <strong>{ev.titulo}</strong>{' '}
            <span style={{ opacity: 0.75 }}>({ev.tipo.replace(/_/g, ' ')})</span>
            {ev.estado ? <> · <Badge estado={ev.estado} /></> : null}
            {ev.detalle ? <div style={{ opacity: 0.75 }}>{ev.detalle}</div> : null}
          </li>
        ))}
      </ol>
    </div>
  );
}
