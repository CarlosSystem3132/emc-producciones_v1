/* Comunicación comercial: plantillas, campañas y propuestas PDF. */

import { useRef, useState } from 'react';
import type { FormEvent } from 'react';
import type { Empresa, Usuario } from '../panelApi';
import { api, descargarDocumento } from '../panelApi';
import { AvisoError, Badge, Cargando, Tabla, fechaCorta, useDatos } from './comun';

interface Props {
  usuario: Usuario;
}

interface Plantilla {
  id: string;
  nombre: string;
  tipo: string;
  canal: string;
  contenido: string;
  estado: string;
  ambito?: string;
  creado_por?: string | null;
  created_at: string;
}

// Campos visibles para el administrador (sin sintaxis técnica).
// El editor muestra [Etiqueta] y al guardar se convierte a {{clave}}.
const CAMPOS_PLANTILLA: { etiqueta: string; clave: string; ejemplo: string }[] = [
  { etiqueta: 'Nombre de la empresa', clave: 'razon_social', ejemplo: 'Cerabol S.A.' },
  { etiqueta: 'Nombre comercial', clave: 'nombre_comercial', ejemplo: 'Cerabol' },
  { etiqueta: 'Nombre del contacto', clave: 'nombre_contacto', ejemplo: 'Juan Ruiz' },
  { etiqueta: 'Cargo del contacto', clave: 'cargo_contacto', ejemplo: 'Gerente Comercial' },
  { etiqueta: 'Correo del contacto', clave: 'email_contacto', ejemplo: 'juan@cerabol.bo' },
  { etiqueta: 'WhatsApp del contacto', clave: 'whatsapp_contacto', ejemplo: '+591 7xxxxxx' },
  { etiqueta: 'Rubro', clave: 'rubro', ejemplo: 'ceramica' },
  { etiqueta: 'Ciudad', clave: 'ciudad', ejemplo: 'Cochabamba' },
  { etiqueta: 'País', clave: 'pais', ejemplo: 'Bolivia' },
  { etiqueta: 'Nombre del ejecutivo', clave: 'ejecutivo_nombre', ejemplo: 'Ana Pérez' },
  { etiqueta: 'WhatsApp del ejecutivo', clave: 'ejecutivo_whatsapp', ejemplo: '+591 7yyyyyy' },
  { etiqueta: 'Correo del ejecutivo', clave: 'ejecutivo_correo', ejemplo: 'ana@emc.bo' },
  { etiqueta: 'Nombre del evento', clave: 'evento', ejemplo: 'EXPOINCO 2027' },
  { etiqueta: 'Enlace de reserva', clave: 'enlace_reserva', ejemplo: 'expoinmobiliariayconstruccion.com' },
];

function aLegible(texto: string): string {
  // {{clave}} → [Etiqueta visible]
  return texto.replace(/\{\{\s*([a-zA-Z0-9_]+)\s*\}\}/g, (_m, clave) => {
    const campo = CAMPOS_PLANTILLA.find((c) => c.clave === clave);
    return campo ? `[${campo.etiqueta}]` : `[${clave}]`;
  });
}

function aVariables(texto: string): string {
  // [Etiqueta visible] → {{clave}}
  let salida = texto;
  for (const campo of CAMPOS_PLANTILLA) {
    salida = salida.split(`[${campo.etiqueta}]`).join(`{{${campo.clave}}}`);
  }
  return salida;
}

function previsualizar(texto: string): string {
  // Sustituye [Etiqueta] por valores de ejemplo para la vista previa.
  let salida = texto;
  for (const campo of CAMPOS_PLANTILLA) {
    salida = salida.split(`[${campo.etiqueta}]`).join(campo.ejemplo);
  }
  return salida;
}

interface Campana {
  id: string;
  nombre: string;
  segmento?: string | null;
  canal: string;
  estado: string;
  limite_diario?: number | null;
  created_at: string;
}

interface Documento {
  id: string;
  empresa_id?: string | null;
  nombre: string;
  tipo: string;
  url: string;
  created_at: string;
}

export function ComunicacionVista({ usuario }: Props) {
  const esAdmin = usuario.rol === 'admin';

  return (
    <>
      <PlantillasSeccion usuario={usuario} />
      {esAdmin && <CampanasSeccion />}
      {usuario.rol !== 'presidencia' && <PropuestasSeccion />}
    </>
  );
}

// ===========================================================================
// Plantillas
// ===========================================================================
function PlantillasSeccion({ usuario }: { usuario: Usuario }) {
  const plantillas = useDatos<Plantilla[]>('/plantillas');
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const [form, setForm] = useState({
    nombre: '',
    tipo: 'invitacion',
    canal: 'email',
    contenido: '',
  });
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const puedeCrear = usuario.rol !== 'presidencia';

  const insertarCampo = (campo: (typeof CAMPOS_PLANTILLA)[number]) => {
    const etiqueta = `[${campo.etiqueta}]`;
    const area = textareaRef.current;
    if (!area) {
      setForm({ ...form, contenido: form.contenido + etiqueta });
      return;
    }
    const inicio = area.selectionStart ?? form.contenido.length;
    const fin = area.selectionEnd ?? inicio;
    const nuevo = form.contenido.slice(0, inicio) + etiqueta + form.contenido.slice(fin);
    setForm({ ...form, contenido: nuevo });
    requestAnimationFrame(() => {
      area.focus();
      const pos = inicio + etiqueta.length;
      area.setSelectionRange(pos, pos);
    });
  };

  const crear = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError(null);
    try {
      await api('/plantillas', {
        method: 'POST',
        body: JSON.stringify({
          nombre: form.nombre,
          tipo: form.tipo,
          canal: form.canal,
          contenido: aVariables(form.contenido),
        }),
      });
      setAviso(`Plantilla «${form.nombre}» creada`);
      setForm({ nombre: '', tipo: 'invitacion', canal: 'email', contenido: '' });
      plantillas.recargar();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo crear');
    }
  };

  return (
    <div className="panel-seccion">
      <h2>
        Plantillas{' '}
        <span className="sub">
          inserta campos con los botones — ej: [Nombre del contacto]
        </span>
      </h2>
      {aviso && <div className="mensaje-ok">{aviso}</div>}
      {error && <div className="mensaje-error">{error}</div>}
      {plantillas.cargando ? (
        <Cargando />
      ) : plantillas.error ? (
        <AvisoError error={plantillas.error} />
      ) : (plantillas.datos ?? []).length === 0 ? (
        <div className="vacio">Sin plantillas todavía.</div>
      ) : (
        <Tabla columnas={['Nombre', 'Tipo', 'Canal', 'Estado', 'Contenido']}>
          {(plantillas.datos ?? []).map((p) => (
            <tr key={p.id}>
              <td>
                <strong>{p.nombre}</strong>
              </td>
              <td>{p.tipo}</td>
              <td>{p.canal}</td>
              <td>
                <Badge estado={p.estado === 'activa' ? 'activo' : 'inactivo'} />{' '}
                <span style={{ fontSize: '0.72rem', color: 'var(--steel)' }}>
                  {p.ambito === 'personal' ? 'propia' : 'del administrador'}
                </span>
              </td>
              <td style={{ maxWidth: 360, fontSize: '0.8rem', opacity: 0.85 }}>
                {aLegible(p.contenido).slice(0, 120)}
                {p.contenido.length > 120 ? '…' : ''}
              </td>
            </tr>
          ))}
        </Tabla>
      )}

      {puedeCrear && (
        <form className="formulario" style={{ marginTop: 16 }} onSubmit={crear}>
          <div className="campo">
            <label>Nombre *</label>
            <input
              required
              value={form.nombre}
              onChange={(e) => setForm({ ...form, nombre: e.target.value })}
              placeholder={usuario.rol === 'admin' ? 'Invitación general' : 'Mi plantilla de seguimiento'}
            />
          </div>
          <div className="campo">
            <label>Tipo</label>
            <select value={form.tipo} onChange={(e) => setForm({ ...form, tipo: e.target.value })}>
              <option value="invitacion">Invitación</option>
              <option value="propuesta">Propuesta</option>
              <option value="contrato">Contrato</option>
              <option value="nutricion">Nutrición</option>
            </select>
          </div>
          <div className="campo">
            <label>Canal</label>
            <select value={form.canal} onChange={(e) => setForm({ ...form, canal: e.target.value })}>
              <option value="email">Email</option>
              <option value="whatsapp">WhatsApp</option>
              <option value="pdf">PDF</option>
            </select>
          </div>
          <div className="campo" style={{ gridColumn: '1 / -1' }}>
            <label>Campos que puedes insertar (haz clic para agregarlos al texto)</label>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {CAMPOS_PLANTILLA.map((campo) => (
                <button
                  key={campo.clave}
                  type="button"
                  className="btn-mini"
                  onClick={() => insertarCampo(campo)}
                  title={`Ejemplo: ${campo.ejemplo}`}
                >
                  + {campo.etiqueta}
                </button>
              ))}
            </div>
          </div>
          <div className="campo" style={{ gridColumn: '1 / -1' }}>
            <label>Mensaje *</label>
            <textarea
              required
              rows={5}
              ref={textareaRef}
              value={form.contenido}
              onChange={(e) => setForm({ ...form, contenido: e.target.value })}
              placeholder="Estimado/a [Nombre del contacto], en representación de EMC Producciones..."
            />
          </div>
          <div className="campo" style={{ gridColumn: '1 / -1' }}>
            <label>Vista previa (con datos de ejemplo)</label>
            <div
              style={{
                background: 'var(--concrete)',
                borderRadius: 8,
                padding: 12,
                fontSize: '0.85rem',
                lineHeight: 1.6,
                whiteSpace: 'pre-wrap',
                minHeight: 60,
              }}
            >
              {previsualizar(form.contenido) || 'El mensaje aparecerá aquí mientras escribes.'}
            </div>
          </div>
          <div style={{ gridColumn: '1 / -1' }}>
            <button type="submit" className="btn-mini primario">
              Crear plantilla {usuario.rol === 'admin' ? '(uso de todos)' : '(uso personal)'}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

// ===========================================================================
// Campañas (solo admin) — con revisión humana antes de enviar
// ===========================================================================
function CampanasSeccion() {
  const campanas = useDatos<Campana[]>('/campanas');
  const plantillas = useDatos<Plantilla[]>('/plantillas');
  const [form, setForm] = useState({
    nombre: '',
    segmento: 'todos',
    plantilla_id: '',
    canal: 'email',
    limite_diario: '50',
  });
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const accion = async (ruta: string, mensaje: string) => {
    setError(null);
    try {
      await api(ruta, { method: 'POST' });
      setAviso(mensaje);
      campanas.recargar();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'La operación falló');
    }
  };

  const crear = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError(null);
    try {
      await api('/campanas', {
        method: 'POST',
        body: JSON.stringify({
          nombre: form.nombre,
          segmento: form.segmento,
          plantilla_id: form.plantilla_id,
          canal: form.canal,
          limite_diario: form.limite_diario ? parseInt(form.limite_diario, 10) : null,
        }),
      });
      setAviso(`Campaña «${form.nombre}» creada (en borrador)`);
      setForm({ ...form, nombre: '' });
      campanas.recargar();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo crear');
    }
  };

  return (
    <div className="panel-seccion">
      <h2>
        Campañas <span className="sub">borrador → aprobación humana → envío</span>
      </h2>
      {aviso && <div className="mensaje-ok">{aviso}</div>}
      {error && <div className="mensaje-error">{error}</div>}
      {campanas.cargando ? (
        <Cargando />
      ) : campanas.error ? (
        <AvisoError error={campanas.error} />
      ) : (
        <Tabla columnas={['Nombre', 'Segmento', 'Canal', 'Límite/día', 'Estado', 'Acciones']}>
          {(campanas.datos ?? []).map((c) => (
            <tr key={c.id}>
              <td>
                <strong>{c.nombre}</strong>
              </td>
              <td>{c.segmento ?? 'todos'}</td>
              <td>{c.canal}</td>
              <td>{c.limite_diario ?? '—'}</td>
              <td>
                <Badge
                  estado={
                    c.estado === 'aprobada'
                      ? 'info'
                      : c.estado === 'finalizada'
                        ? 'ok'
                        : c.estado === 'enviando'
                          ? 'aviso'
                          : 'neutro'
                  }
                />
                {' '}{c.estado}
              </td>
              <td>
                <div className="acciones">
                  {c.estado === 'borrador' && (
                    <button
                      type="button"
                      className="btn-mini primario"
                      onClick={() => accion(`/campanas/${c.id}/aprobar`, 'Campaña aprobada')}
                    >
                      Aprobar
                    </button>
                  )}
                  {c.estado === 'aprobada' && (
                    <button
                      type="button"
                      className="btn-mini primario"
                      onClick={() => accion(`/campanas/${c.id}/enviar`, 'Campaña enviada')}
                    >
                      Enviar ahora
                    </button>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </Tabla>
      )}

      <form className="formulario" style={{ marginTop: 16 }} onSubmit={crear}>
        <div className="campo">
          <label>Nombre *</label>
          <input
            required
            value={form.nombre}
            onChange={(e) => setForm({ ...form, nombre: e.target.value })}
          />
        </div>
        <div className="campo">
          <label>Segmento</label>
          <input
            value={form.segmento}
            onChange={(e) => setForm({ ...form, segmento: e.target.value })}
            placeholder="todos | leads:interesado | empresas:ceramica"
          />
        </div>
        <div className="campo">
          <label>Plantilla *</label>
          <select
            required
            value={form.plantilla_id}
            onChange={(e) => setForm({ ...form, plantilla_id: e.target.value })}
          >
            <option value="">Selecciona…</option>
            {(plantillas.datos ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                {p.nombre} ({p.canal})
              </option>
            ))}
          </select>
        </div>
        <div className="campo">
          <label>Canal</label>
          <select value={form.canal} onChange={(e) => setForm({ ...form, canal: e.target.value })}>
            <option value="email">Email</option>
            <option value="whatsapp">WhatsApp</option>
          </select>
        </div>
        <div className="campo">
          <label>Límite diario</label>
          <input
            type="number"
            min="1"
            value={form.limite_diario}
            onChange={(e) => setForm({ ...form, limite_diario: e.target.value })}
          />
        </div>
        <div style={{ gridColumn: '1 / -1' }}>
          <button type="submit" className="btn-mini primario">
            Crear campaña
          </button>
        </div>
      </form>
    </div>
  );
}

// ===========================================================================
// Propuestas PDF
// ===========================================================================
function PropuestasSeccion() {
  const empresas = useDatos<Empresa[]>('/empresas?limit=500');
  const documentos = useDatos<Documento[]>('/comunicaciones/documentos');
  const [empresaId, setEmpresaId] = useState('');
  const [condiciones, setCondiciones] = useState('');
  const [generando, setGenerando] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const generar = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setGenerando(true);
    setError(null);
    try {
      const doc = await api<Documento>('/comunicaciones/propuestas', {
        method: 'POST',
        body: JSON.stringify({
          empresa_id: empresaId,
          condiciones: condiciones || null,
        }),
      });
      setAviso(`Propuesta generada: ${doc.nombre}`);
      documentos.recargar();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo generar');
    } finally {
      setGenerando(false);
    }
  };

  const descargar = async (doc: Documento) => {
    setError(null);
    try {
      await descargarDocumento(doc.id, doc.nombre);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo descargar');
    }
  };

  return (
    <div className="panel-seccion">
      <h2>
        Propuestas comerciales (PDF) <span className="sub">personalizadas</span>
      </h2>
      {aviso && <div className="mensaje-ok">{aviso}</div>}
      {error && <div className="mensaje-error">{error}</div>}

      <form className="formulario" onSubmit={generar}>
        <div className="campo">
          <label>Empresa *</label>
          <select
            required
            value={empresaId}
            onChange={(e) => setEmpresaId(e.target.value)}
          >
            <option value="">Selecciona…</option>
            {(empresas.datos ?? []).map((emp) => (
              <option key={emp.id} value={emp.id}>
                {emp.razon_social}
              </option>
            ))}
          </select>
        </div>
        <div className="campo" style={{ gridColumn: 'span 2' }}>
          <label>Condiciones comerciales (opcional)</label>
          <input
            value={condiciones}
            onChange={(e) => setCondiciones(e.target.value)}
            placeholder="Pago 50% anticipo, 50% 15 días antes del evento…"
          />
        </div>
        <div style={{ display: 'flex', alignItems: 'flex-end' }}>
          <button type="submit" className="btn-mini primario" disabled={generando}>
            {generando ? 'Generando…' : 'Generar PDF'}
          </button>
        </div>
      </form>

      {documentos.cargando ? (
        <Cargando />
      ) : documentos.error ? (
        <AvisoError error={documentos.error} />
      ) : (documentos.datos ?? []).length === 0 ? (
        <div className="vacio">Aún no hay propuestas generadas.</div>
      ) : (
        <Tabla columnas={['Fecha', 'Documento', 'Tipo', 'Descarga']}>
          {(documentos.datos ?? []).map((d) => (
            <tr key={d.id}>
              <td>{fechaCorta(d.created_at)}</td>
              <td>{d.nombre}</td>
              <td>{d.tipo}</td>
              <td>
                <button type="button" className="btn-mini" onClick={() => descargar(d)}>
                  Descargar PDF
                </button>
              </td>
            </tr>
          ))}
        </Tabla>
      )}
    </div>
  );
}
