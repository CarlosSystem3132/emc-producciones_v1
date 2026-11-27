/* Inventario de stands: vista de TABLA y vista GRÁFICA (responsivas). */

import { useState } from 'react';
import type { FormEvent } from 'react';
import type { Stand, Usuario, Zona } from '../panelApi';
import { api } from '../panelApi';
import { AvisoError, Badge, Cargando, Tabla, etiquetaEstado, monto, useDatos } from './comun';

interface Props {
  usuario: Usuario;
}

const ESTADOS: Stand['estado'][] = [
  'disponible',
  'bloqueado_temporal',
  'reservado',
  'vendido',
  'no_disponible',
];

// Misma paleta que el plano de la web (amarillo institucional + oscuros).
const COLOR_TILES: Record<string, string> = {
  disponible: '#fab800',
  bloqueado_temporal: '#333028',
  reservado: '#333028',
  vendido: '#28241c',
  no_disponible: '#242936',
};

export function StandsVista({ usuario }: Props) {
  const [vista, setVista] = useState<'tabla' | 'grafico'>('tabla');
  const [filtroEstado, setFiltroEstado] = useState('');
  const [filtroZona, setFiltroZona] = useState('');
  const [busqueda, setBusqueda] = useState('');
  const [aviso, setAviso] = useState<string | null>(null);
  const [errorAccion, setErrorAccion] = useState<string | null>(null);

  const stands = useDatos<Stand[]>('/inventario/stands');
  const zonas = useDatos<Zona[]>('/inventario/zonas');

  const esAdmin = usuario.rol === 'admin';

  if (stands.cargando || zonas.cargando) return <Cargando />;
  const error = stands.error ?? zonas.error;
  if (error) return <AvisoError error={error} />;

  const todasZonas = zonas.datos ?? [];
  const nombreZona = (id: string) =>
    todasZonas.find((z) => z.id === id)?.nombre ?? '—';

  const lista = (stands.datos ?? []).filter((s) => {
    if (filtroEstado && s.estado !== filtroEstado) return false;
    if (filtroZona && s.zona_id !== filtroZona) return false;
    if (busqueda && !s.codigo.toLowerCase().includes(busqueda.toLowerCase())) return false;
    return true;
  });

  const conteos: Record<string, number> = {};
  for (const s of stands.datos ?? []) conteos[s.estado] = (conteos[s.estado] ?? 0) + 1;

  const cambiarEstado = async (stand: Stand, estado: Stand['estado']) => {
    setErrorAccion(null);
    try {
      await api(`/inventario/stands/${stand.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ estado }),
      });
      setAviso(`Stand ${stand.codigo}: ${etiquetaEstado(stand.estado)} → ${etiquetaEstado(estado)}`);
      stands.recargar();
    } catch (e) {
      setErrorAccion(e instanceof Error ? e.message : 'No se pudo actualizar');
    }
  };

  return (
    <>
      <div className="panel-seccion">
        <h2>
          Inventario de stands
          <span className="sub">{lista.length} espacios</span>
          <span className="vista-toggle" style={{ marginLeft: 'auto' }}>
            <button
              type="button"
              className={vista === 'tabla' ? 'activa' : ''}
              onClick={() => setVista('tabla')}
            >
              ▦ Tabla
            </button>
            <button
              type="button"
              className={vista === 'grafico' ? 'activa' : ''}
              onClick={() => setVista('grafico')}
            >
              ▨ Gráfico
            </button>
          </span>
        </h2>

        <div className="filtros">
          <div className="campo">
            <label>Buscar por código</label>
            <input
              value={busqueda}
              onChange={(e) => setBusqueda(e.target.value)}
              placeholder="ST-01…"
            />
          </div>
          <div className="campo">
            <label>Zona</label>
            <select value={filtroZona} onChange={(e) => setFiltroZona(e.target.value)}>
              <option value="">Todas</option>
              {todasZonas.map((z) => (
                <option key={z.id} value={z.id}>
                  {z.nombre}
                </option>
              ))}
            </select>
          </div>
          <div className="campo">
            <label>Estado</label>
            <select value={filtroEstado} onChange={(e) => setFiltroEstado(e.target.value)}>
              <option value="">Todos</option>
              {ESTADOS.map((e) => (
                <option key={e} value={e}>
                  {etiquetaEstado(e)}
                </option>
              ))}
            </select>
          </div>
        </div>

        {aviso && <div className="mensaje-ok">{aviso}</div>}
        {errorAccion && <div className="mensaje-error">{errorAccion}</div>}

        {vista === 'tabla' ? (
          lista.length === 0 ? (
            <div className="vacio">No hay stands que coincidan con el filtro.</div>
          ) : (
            <Tabla
              columnas={
                esAdmin
                  ? ['Código', 'Zona', 'Tipo', 'Dimensiones', 'Precio base', 'Estado', 'Acciones']
                  : ['Código', 'Zona', 'Tipo', 'Dimensiones', 'Precio base', 'Estado']
              }
            >
              {lista.map((s) => (
                <tr key={s.id}>
                  <td>
                    <strong>{s.codigo}</strong>
                  </td>
                  <td>{nombreZona(s.zona_id)}</td>
                  <td>{s.tipo.replace(/_/g, ' ')}</td>
                  <td>{s.dimensiones ?? '—'}</td>
                  <td>{monto(s.precio_base)}</td>
                  <td>
                    <Badge estado={s.estado} />
                  </td>
                  {esAdmin && (
                    <td>
                      <div className="acciones">
                        <select
                          value={s.estado}
                          onChange={(e) =>
                            cambiarEstado(s, e.target.value as Stand['estado'])
                          }
                          style={{
                            padding: '6px 8px',
                            borderRadius: 8,
                            border: '1px solid var(--ink-border)',
                            fontSize: '0.76rem',
                          }}
                        >
                          {ESTADOS.map((e) => (
                            <option key={e} value={e}>
                              {etiquetaEstado(e)}
                            </option>
                          ))}
                        </select>
                      </div>
                    </td>
                  )}
                </tr>
              ))}
            </Tabla>
          )
        ) : (
          <>
            <div className="stand-grid">
              {lista.map((s) => (
                <div key={s.id} className={`stand-tile ${s.estado}`} title={s.descripcion ?? s.codigo}>
                  {s.codigo}
                  <small>{etiquetaEstado(s.estado)}</small>
                </div>
              ))}
            </div>
            <div className="leyenda">
              {Object.entries(COLOR_TILES).map(([estado, color]) => (
                <span key={estado}>
                  <i style={{ background: color }} />
                  {etiquetaEstado(estado)} ({conteos[estado] ?? 0})
                </span>
              ))}
            </div>
            <div className="barras" style={{ marginTop: 18 }}>
              {todasZonas.map((z) => {
                const delZona = (stands.datos ?? []).filter((s) => s.zona_id === z.id);
                const ocupados = delZona.filter((s) => s.estado !== 'disponible').length;
                const pct = delZona.length
                  ? Math.round((ocupados / delZona.length) * 100)
                  : 0;
                return (
                  <div className="barra-item" key={z.id}>
                    <div className="barra-cabecera">
                      <span>{z.nombre}</span>
                      <strong>
                        {ocupados}/{delZona.length} · {pct}%
                      </strong>
                    </div>
                    <div className="barra-pista">
                      <div className="barra-relleno" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </>
        )}
      </div>

      {esAdmin && <FormularioStand zonas={todasZonas} onCreado={stands.recargar} />}
    </>
  );
}

// ---------------------------------------------------------------------------
// Alta de stands (solo administrador)
// ---------------------------------------------------------------------------
function FormularioStand({
  zonas,
  onCreado,
}: {
  zonas: Zona[];
  onCreado: () => void;
}) {
  const [abierto, setAbierto] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState({
    codigo: '',
    zona_id: '',
    tipo: 'stand',
    dimensiones: '',
    precio_base: '',
    descripcion: '',
  });

  const enviar = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setEnviando(true);
    setError(null);
    try {
      await api('/inventario/stands', {
        method: 'POST',
        body: JSON.stringify({
          codigo: form.codigo,
          zona_id: form.zona_id,
          tipo: form.tipo,
          dimensiones: form.dimensiones || null,
          precio_base: form.precio_base ? parseFloat(form.precio_base) : null,
          descripcion: form.descripcion || null,
        }),
      });
      setForm({ codigo: '', zona_id: '', tipo: 'stand', dimensiones: '', precio_base: '', descripcion: '' });
      setAbierto(false);
      onCreado();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo crear el stand');
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div className="panel-seccion">
      <h2>
        Nuevo stand
        <button type="button" className="btn-mini" onClick={() => setAbierto(!abierto)}>
          {abierto ? 'Ocultar' : 'Mostrar formulario'}
        </button>
      </h2>
      {abierto && (
        <form className="formulario" onSubmit={enviar}>
          <div className="campo">
            <label>Código *</label>
            <input
              required
              value={form.codigo}
              onChange={(e) => setForm({ ...form, codigo: e.target.value })}
              placeholder="ST-53"
            />
          </div>
          <div className="campo">
            <label>Zona *</label>
            <select
              required
              value={form.zona_id}
              onChange={(e) => setForm({ ...form, zona_id: e.target.value })}
            >
              <option value="">Selecciona…</option>
              {zonas.map((z) => (
                <option key={z.id} value={z.id}>
                  {z.nombre}
                </option>
              ))}
            </select>
          </div>
          <div className="campo">
            <label>Tipo</label>
            <select
              value={form.tipo}
              onChange={(e) => setForm({ ...form, tipo: e.target.value })}
            >
              <option value="stand">Stand</option>
              <option value="cancha">Cancha</option>
              <option value="espacio_exterior">Espacio exterior</option>
            </select>
          </div>
          <div className="campo">
            <label>Dimensiones</label>
            <input
              value={form.dimensiones}
              onChange={(e) => setForm({ ...form, dimensiones: e.target.value })}
              placeholder="3 × 3 m"
            />
          </div>
          <div className="campo">
            <label>Precio base ($us)</label>
            <input
              type="number"
              min="0"
              step="0.01"
              value={form.precio_base}
              onChange={(e) => setForm({ ...form, precio_base: e.target.value })}
            />
          </div>
          <div className="campo">
            <label>Descripción</label>
            <input
              value={form.descripcion}
              onChange={(e) => setForm({ ...form, descripcion: e.target.value })}
            />
          </div>
          <div style={{ gridColumn: '1 / -1', display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <button type="submit" className="btn-mini primario" disabled={enviando}>
              {enviando ? 'Guardando…' : 'Crear stand'}
            </button>
            {error && <span style={{ color: '#b91c1c', fontSize: '0.82rem' }}>{error}</span>}
          </div>
        </form>
      )}
    </div>
  );
}
