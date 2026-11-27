/* Gestión de Agentes de IA (admin) y cola de aprobaciones (ejecutivo).

Flujo: Agente 1 (estrategia) → aprobación del admin → Agente 2
(prospección + reparto equitativo) → Agente 3 (envíos, automáticos o por
confirmación) → Agente 4 (registro web). Todo configurable desde aquí.
*/

import { useState } from 'react';
import type { FormEvent } from 'react';
import type { Usuario } from '../panelApi';
import { api } from '../panelApi';
import { AvisoError, Badge, Cargando, Tabla, fechaCorta, useDatos } from './comun';

interface Props {
  usuario: Usuario;
}

interface Agente {
  id: string;
  clave: string;
  nombre: string;
  descripcion?: string | null;
  objetivo?: string | null;
  meta?: string | null;
  reglas?: string | null;
  prompt_sistema?: string | null;
  modo: 'automatico' | 'confirmacion';
  activo: boolean;
}

interface Estrategia {
  id: string;
  objetivo: string;
  meta?: string | null;
  reglas?: string | null;
  propuesta: string;
  estado: string;
  notas_admin?: string | null;
  created_at: string;
}

interface Configuracion {
  clave: string;
  valor: string;
  descripcion?: string | null;
}

interface Aprobacion {
  id: string;
  empresa_id: string;
  tipo: string;
  canal: string;
  contenido: string;
  estado: string;
  created_at: string;
}

interface ResultadoProspeccion {
  modo: string;
  mensaje: string;
  plan_busqueda: string[];
  empresas_encontradas: number;
  empresas_creadas: number;
  duplicadas: number;
  errores: number;
  asignacion: { ejecutivo?: string; cantidad?: number }[];
}

interface ResultadoEnvios {
  procesadas: number;
  enviados: number;
  pendientes_aprobacion: number;
  omitidas: number;
  detalle: string;
}

// ===========================================================================
// Vista principal (admin)
// ===========================================================================
export function AgentesIAVista({ usuario }: Props) {
  if (usuario.rol !== 'admin') {
    return <div className="vacio">Esta sección es exclusiva del administrador.</div>;
  }
  return (
    <>
      <AgentesConfig />
      <EstrategiaSeccion />
      <ProspeccionSeccion />
      <EnviosSeccion />
      <FaqSeccion />
      <ConfiguracionesSeccion />
    </>
  );
}

// ---------------------------------------------------------------------------
// Configuración de agentes
// ---------------------------------------------------------------------------
function AgentesConfig() {
  const agentes = useDatos<Agente[]>('/agentes-ia/agentes');
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [borradores, setBorradores] = useState<Record<string, Agente>>({});

  const borradorDe = (agente: Agente): Agente => borradores[agente.id] ?? agente;

  const editar = (agente: Agente, campo: keyof Agente, valor: unknown) => {
    setBorradores({ ...borradores, [agente.id]: { ...borradorDe(agente), [campo]: valor } });
  };

  const guardar = async (agente: Agente) => {
    setError(null);
    try {
      const b = borradorDe(agente);
      await api(`/agentes-ia/agentes/${agente.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          objetivo: b.objetivo,
          meta: b.meta,
          reglas: b.reglas,
          prompt_sistema: b.prompt_sistema,
          modo: b.modo,
          activo: b.activo,
        }),
      });
      setAviso(`Agente «${agente.nombre}» actualizado`);
      setBorradores({});
      agentes.recargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo guardar');
    }
  };

  return (
    <div className="panel-seccion">
      <h2>
        Agentes de IA <span className="sub">objetivo, meta, reglas, prompt y modo</span>
      </h2>
      {aviso && <div className="mensaje-ok">{aviso}</div>}
      {error && <div className="mensaje-error">{error}</div>}
      {agentes.cargando ? (
        <Cargando />
      ) : agentes.error ? (
        <AvisoError error={agentes.error} />
      ) : (
        (agentes.datos ?? []).map((agente) => {
          const b = borradorDe(agente);
          return (
            <div
              key={agente.id}
              style={{
                border: '1px solid var(--ink-border)',
                borderRadius: 12,
                padding: 16,
                marginBottom: 14,
                background: '#fff',
              }}
            >
              <h2 style={{ marginBottom: 8 }}>
                {agente.nombre}{' '}
                <Badge estado={agente.activo ? 'activo' : 'inactivo'} />{' '}
                <span className="sub">{agente.modo === 'automatico' ? 'automático' : 'con confirmación humana'}</span>
              </h2>
              <p style={{ fontSize: '0.83rem', color: 'var(--steel)', marginTop: 0 }}>
                {agente.descripcion}
              </p>
              <div className="formulario">
                <div className="campo" style={{ gridColumn: '1 / -1' }}>
                  <label>Objetivo</label>
                  <textarea
                    rows={2}
                    value={b.objetivo ?? ''}
                    onChange={(e) => editar(agente, 'objetivo', e.target.value)}
                  />
                </div>
                <div className="campo" style={{ gridColumn: '1 / -1' }}>
                  <label>Meta</label>
                  <textarea
                    rows={2}
                    value={b.meta ?? ''}
                    onChange={(e) => editar(agente, 'meta', e.target.value)}
                  />
                </div>
                <div className="campo" style={{ gridColumn: '1 / -1' }}>
                  <label>Reglas</label>
                  <textarea
                    rows={3}
                    value={b.reglas ?? ''}
                    onChange={(e) => editar(agente, 'reglas', e.target.value)}
                  />
                </div>
                <div className="campo" style={{ gridColumn: '1 / -1' }}>
                  <label>Prompt del sistema (instrucciones internas de la IA)</label>
                  <textarea
                    rows={2}
                    value={b.prompt_sistema ?? ''}
                    onChange={(e) => editar(agente, 'prompt_sistema', e.target.value)}
                  />
                </div>
                <div className="campo">
                  <label>Modo de operación</label>
                  <select
                    value={b.modo}
                    onChange={(e) => editar(agente, 'modo', e.target.value)}
                  >
                    <option value="confirmacion">Con confirmación humana</option>
                    <option value="automatico">Automático</option>
                  </select>
                </div>
                <div className="campo">
                  <label>Estado</label>
                  <select
                    value={b.activo ? 'activo' : 'inactivo'}
                    onChange={(e) => editar(agente, 'activo', e.target.value === 'activo')}
                  >
                    <option value="activo">Activo</option>
                    <option value="inactivo">Inactivo</option>
                  </select>
                </div>
              </div>
              <button type="button" className="btn-mini primario" onClick={() => guardar(agente)}>
                Guardar agente
              </button>
            </div>
          );
        })
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Estrategia (Agente 1)
// ---------------------------------------------------------------------------
function EstrategiaSeccion() {
  const estrategias = useDatos<Estrategia[]>('/agentes-ia/estrategias');
  const [generando, setGenerando] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const generar = async () => {
    setGenerando(true);
    setError(null);
    try {
      await api('/agentes-ia/estrategia/generar', {
        method: 'POST',
        body: JSON.stringify({}),
      });
      setAviso('Propuesta generada. Revísala y apruébala abajo.');
      estrategias.recargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo generar');
    } finally {
      setGenerando(false);
    }
  };

  const resolver = async (id: string, accion: 'aprobar' | 'rechazar') => {
    setError(null);
    const notas = window.prompt(`Notas de la decisión (opcional):`) ?? null;
    try {
      await api(`/agentes-ia/estrategias/${id}/${accion}`, {
        method: 'POST',
        body: JSON.stringify({ notas_admin: notas }),
      });
      setAviso(accion === 'aprobar' ? 'Estrategia aprobada y vigente' : 'Estrategia rechazada');
      estrategias.recargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo resolver');
    }
  };

  return (
    <div className="panel-seccion">
      <h2>
        Estrategia comercial <span className="sub">Agente 1 propone · tú apruebas</span>
        <button
          type="button"
          className="btn-mini primario"
          style={{ marginLeft: 'auto' }}
          onClick={generar}
          disabled={generando}
        >
          {generando ? 'Generando…' : 'Generar propuesta'}
        </button>
      </h2>
      {aviso && <div className="mensaje-ok">{aviso}</div>}
      {error && <div className="mensaje-error">{error}</div>}
      {estrategias.cargando ? (
        <Cargando />
      ) : (estrategias.datos ?? []).length === 0 ? (
        <div className="vacio">
          Aún no hay propuestas. Define el objetivo/meta/reglas de los agentes y pulsa
          «Generar propuesta».
        </div>
      ) : (
        (estrategias.datos ?? []).map((est) => (
          <div
            key={est.id}
            style={{
              border: '1px solid var(--ink-border)',
              borderRadius: 12,
              padding: 16,
              marginBottom: 12,
            }}
          >
            <h2>
              Propuesta del {fechaCorta(est.created_at)} <Badge estado={est.estado === 'aprobada' ? 'ok' : est.estado === 'rechazada' ? 'neutro' : 'aviso'} />{' '}
              {est.estado}
            </h2>
            <pre
              style={{
                whiteSpace: 'pre-wrap',
                fontSize: '0.83rem',
                lineHeight: 1.6,
                background: 'var(--concrete)',
                padding: 12,
                borderRadius: 8,
                maxHeight: 320,
                overflowY: 'auto',
              }}
            >
              {est.propuesta}
            </pre>
            {est.estado === 'propuesta' && (
              <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                <button type="button" className="btn-mini primario" onClick={() => resolver(est.id, 'aprobar')}>
                  ✅ Aprobar estrategia
                </button>
                <button type="button" className="btn-mini peligro" onClick={() => resolver(est.id, 'rechazar')}>
                  ✕ Rechazar
                </button>
              </div>
            )}
          </div>
        ))
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Prospección (Agente 2)
// ---------------------------------------------------------------------------
function ProspeccionSeccion() {
  const [consulta, setConsulta] = useState('');
  const [cantidad, setCantidad] = useState('10');
  const [resultado, setResultado] = useState<ResultadoProspeccion | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const ejecutar = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setEnviando(true);
    setError(null);
    try {
      const resp = await api<ResultadoProspeccion>('/agentes-ia/prospeccion/ejecutar', {
        method: 'POST',
        body: JSON.stringify({ consulta, cantidad: parseInt(cantidad, 10) || 10 }),
      });
      setResultado(resp);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo ejecutar');
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div className="panel-seccion">
      <h2>
        Prospección de empresas <span className="sub">Agente 2 · web, redes y Google Maps</span>
      </h2>
      {error && <div className="mensaje-error">{error}</div>}
      <form className="formulario" onSubmit={ejecutar}>
        <div className="campo" style={{ gridColumn: 'span 2' }}>
          <label>¿Qué empresas quieres encontrar?</label>
          <input
            required
            value={consulta}
            onChange={(e) => setConsulta(e.target.value)}
            placeholder="Ej: fábricas de cerámica y materiales de construcción en Bolivia"
          />
        </div>
        <div className="campo">
          <label>Cantidad</label>
          <input
            type="number"
            min="1"
            max="50"
            value={cantidad}
            onChange={(e) => setCantidad(e.target.value)}
          />
        </div>
        <div style={{ display: 'flex', alignItems: 'flex-end' }}>
          <button type="submit" className="btn-mini primario" disabled={enviando}>
            {enviando ? 'Buscando…' : 'Ejecutar prospección'}
          </button>
        </div>
      </form>

      {resultado && (
        <div style={{ marginTop: 12 }}>
          <div className="mensaje-ok">{resultado.mensaje}</div>
          {resultado.modo === 'asistido' && resultado.plan_busqueda.length > 0 && (
            <>
              <strong style={{ fontSize: '0.85rem' }}>Plan de búsqueda recomendado:</strong>
              <ol style={{ fontSize: '0.85rem', lineHeight: 1.8 }}>
                {resultado.plan_busqueda.map((linea, i) => (
                  <li key={i}>{linea}</li>
                ))}
              </ol>
            </>
          )}
          {resultado.modo === 'busqueda' && (
            <Tabla columnas={['Encontradas', 'Registradas', 'Duplicadas', 'Incompletas']}>
              <tr>
                <td>{resultado.empresas_encontradas}</td>
                <td>{resultado.empresas_creadas}</td>
                <td>{resultado.duplicadas}</td>
                <td>{resultado.errores}</td>
              </tr>
            </Tabla>
          )}
          {resultado.asignacion.length > 0 && (
            <p style={{ fontSize: '0.85rem' }}>
              Reparto:{' '}
              {resultado.asignacion
                .map((a) => `${a.ejecutivo ?? '—'}: ${a.cantidad ?? 0}`)
                .join(' · ')}
            </p>
          )}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Envíos (Agente 3)
// ---------------------------------------------------------------------------
function EnviosSeccion() {
  const [resultado, setResultado] = useState<ResultadoEnvios | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const organizar = async () => {
    setEnviando(true);
    setError(null);
    try {
      const resp = await api<ResultadoEnvios>('/agentes-ia/envios/organizar', {
        method: 'POST',
        body: JSON.stringify({ canal: 'email' }),
      });
      setResultado(resp);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo organizar');
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div className="panel-seccion">
      <h2>
        Difusión comercial <span className="sub">Agente 3 · invitaciones, propuestas y contratos</span>
        <button
          type="button"
          className="btn-mini primario"
          style={{ marginLeft: 'auto' }}
          onClick={organizar}
          disabled={enviando}
        >
          {enviando ? 'Procesando…' : 'Organizar envíos ahora'}
        </button>
      </h2>
      {error && <div className="mensaje-error">{error}</div>}
      {resultado && <div className="mensaje-ok">{resultado.detalle}</div>}
      <p style={{ fontSize: '0.82rem', color: 'var(--steel)' }}>
        Según la configuración por acción, cada comunicación se envía automáticamente o
        queda en la cola de <strong>Aprobaciones</strong> del ejecutivo asignado.
      </p>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Configuraciones por acción
// ---------------------------------------------------------------------------
function ConfiguracionesSeccion() {
  const configs = useDatos<Configuracion[]>('/agentes-ia/configuraciones');
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const cambiar = async (clave: string, valor: string) => {
    setError(null);
    try {
      await api(`/agentes-ia/configuraciones/${clave}`, {
        method: 'PUT',
        body: JSON.stringify({ valor }),
      });
      setAviso(`Configuración «${clave}» = ${valor}`);
      configs.recargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo actualizar');
    }
  };

  return (
    <div className="panel-seccion">
      <h2>
        Configuración por acción <span className="sub">automático o con confirmación</span>
      </h2>
      {aviso && <div className="mensaje-ok">{aviso}</div>}
      {error && <div className="mensaje-error">{error}</div>}
      {configs.cargando ? (
        <Cargando />
      ) : (
        <Tabla columnas={['Acción', 'Descripción', 'Modo']}>
          {(configs.datos ?? [])
            .filter((c) => c.clave !== 'estrategia_activa')
            .map((c) => (
              <tr key={c.clave}>
                <td>
                  <strong>{c.clave}</strong>
                </td>
                <td style={{ maxWidth: 380, fontSize: '0.82rem' }}>{c.descripcion}</td>
                <td>
                  <select
                    value={c.valor}
                    onChange={(e) => cambiar(c.clave, e.target.value)}
                    style={{
                      padding: '6px 8px',
                      borderRadius: 8,
                      border: '1px solid var(--ink-border)',
                      fontSize: '0.8rem',
                    }}
                  >
                    <option value="automatico">Automático</option>
                    <option value="confirmacion">Con confirmación</option>
                  </select>
                </td>
              </tr>
            ))}
        </Tabla>
      )}
    </div>
  );
}

// ===========================================================================
// Cola de aprobaciones (ejecutivo y admin)
// ===========================================================================
export function AprobacionesVista({ usuario: _usuario }: Props) {
  const aprobaciones = useDatos<Aprobacion[]>('/agentes-ia/envios/aprobaciones?estado=pendiente');
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const resolver = async (id: string, accion: 'aprobar' | 'rechazar') => {
    setError(null);
    try {
      await api(`/agentes-ia/envios/aprobaciones/${id}/${accion}`, { method: 'POST' });
      setAviso(accion === 'aprobar' ? '✅ Mensaje enviado' : 'Mensaje rechazado');
      aprobaciones.recargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo resolver');
    }
  };

  return (
    <div className="panel-seccion">
      <h2>
        Envíos por confirmar <span className="sub">aprueba o rechaza antes de enviar</span>
      </h2>
      {aviso && <div className="mensaje-ok">{aviso}</div>}
      {error && <div className="mensaje-error">{error}</div>}
      {aprobaciones.cargando ? (
        <Cargando />
      ) : (aprobaciones.datos ?? []).length === 0 ? (
        <div className="vacio">No hay envíos pendientes de confirmación. 👍</div>
      ) : (
        (aprobaciones.datos ?? []).map((ap) => (
          <div
            key={ap.id}
            style={{
              border: '1px solid var(--ink-border)',
              borderRadius: 12,
              padding: 16,
              marginBottom: 12,
            }}
          >
            <h2>
              {ap.tipo.replace(/_/g, ' ')} por {ap.canal}{' '}
              <span className="sub">{fechaCorta(ap.created_at)}</span>
            </h2>
            <pre
              style={{
                whiteSpace: 'pre-wrap',
                fontSize: '0.84rem',
                lineHeight: 1.6,
                background: 'var(--concrete)',
                padding: 12,
                borderRadius: 8,
              }}
            >
              {ap.contenido}
            </pre>
            <div style={{ display: 'flex', gap: 10 }}>
              <button type="button" className="btn-mini primario" onClick={() => resolver(ap.id, 'aprobar')}>
                ✅ Aprobar y enviar
              </button>
              <button type="button" className="btn-mini peligro" onClick={() => resolver(ap.id, 'rechazar')}>
                ✕ Rechazar
              </button>
            </div>
          </div>
        ))
      )}
    </div>
  );
}

// ===========================================================================
// Preguntas frecuentes del chat (respuestas automáticas sin IA)
// ===========================================================================
interface Faq {
  id: string;
  pregunta: string;
  palabras_clave?: string | null;
  respuesta: string;
  activo: boolean;
}

function FaqSeccion() {
  const faqs = useDatos<Faq[]>('/faq');
  const [form, setForm] = useState({ pregunta: '', respuesta: '', palabras_clave: '' });
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const crear = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError(null);
    try {
      await api('/faq', {
        method: 'POST',
        body: JSON.stringify({
          pregunta: form.pregunta,
          respuesta: form.respuesta,
          palabras_clave: form.palabras_clave || null,
        }),
      });
      setAviso('Respuesta automática creada para el chat');
      setForm({ pregunta: '', respuesta: '', palabras_clave: '' });
      faqs.recargar();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo crear');
    }
  };

  const alternar = async (faq: Faq) => {
    await api(`/faq/${faq.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ activo: !faq.activo }),
    });
    faqs.recargar();
  };

  const eliminar = async (faq: Faq) => {
    if (!window.confirm('¿Eliminar esta pregunta frecuente?')) return;
    await api(`/faq/${faq.id}`, { method: 'DELETE' });
    faqs.recargar();
  };

  return (
    <div className="panel-seccion">
      <h2>
        Preguntas frecuentes del chat{' '}
        <span className="sub">respuestas automáticas sin consumir IA</span>
      </h2>
      {aviso && <div className="mensaje-ok">{aviso}</div>}
      {error && <div className="mensaje-error">{error}</div>}
      {faqs.cargando ? (
        <Cargando />
      ) : (
        <Tabla columnas={['Pregunta', 'Palabras clave', 'Respuesta', 'Estado', '']}>
          {(faqs.datos ?? []).map((f) => (
            <tr key={f.id}>
              <td style={{ maxWidth: 220 }}>{f.pregunta}</td>
              <td style={{ fontSize: '0.78rem', opacity: 0.8 }}>{f.palabras_clave ?? '—'}</td>
              <td style={{ maxWidth: 320, fontSize: '0.8rem' }}>
                {f.respuesta.slice(0, 110)}
                {f.respuesta.length > 110 ? '…' : ''}
              </td>
              <td>
                <Badge estado={f.activo ? 'activo' : 'inactivo'} />
              </td>
              <td>
                <div className="acciones">
                  <button type="button" className="btn-mini" onClick={() => alternar(f)}>
                    {f.activo ? 'Desactivar' : 'Activar'}
                  </button>
                  <button type="button" className="btn-mini peligro" onClick={() => eliminar(f)}>
                    Eliminar
                  </button>
                </div>
              </td>
            </tr>
          ))}
        </Tabla>
      )}

      <form className="formulario" style={{ marginTop: 16 }} onSubmit={crear}>
        <div className="campo" style={{ gridColumn: '1 / -1' }}>
          <label>Pregunta del visitante *</label>
          <input
            required
            value={form.pregunta}
            onChange={(e) => setForm({ ...form, pregunta: e.target.value })}
            placeholder="¿Cuándo se realiza el evento?"
          />
        </div>
        <div className="campo">
          <label>Palabras clave (separadas por comas)</label>
          <input
            value={form.palabras_clave}
            onChange={(e) => setForm({ ...form, palabras_clave: e.target.value })}
            placeholder="fecha, fechas, cuando, sede"
          />
        </div>
        <div className="campo" style={{ gridColumn: '1 / -1' }}>
          <label>Respuesta automática *</label>
          <textarea
            required
            rows={3}
            value={form.respuesta}
            onChange={(e) => setForm({ ...form, respuesta: e.target.value })}
            placeholder="📍 Se realiza del 21 al 23 de abril de 2027 en..."
          />
        </div>
        <div style={{ gridColumn: '1 / -1' }}>
          <button type="submit" className="btn-mini primario">
            Crear respuesta automática
          </button>
        </div>
      </form>
    </div>
  );
}
