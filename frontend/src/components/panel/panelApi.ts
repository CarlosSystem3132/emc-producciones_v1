/* Cliente HTTP compartido de los paneles (admin / ejecutivo / presidencia). */

const API_BASE: string =
  (import.meta as any).env?.VITE_API_URL ?? 'http://localhost:8000/api/v1';

const TOKEN_KEY = 'emc_token';

// ---------------------------------------------------------------------------
// Tipos (solo los campos que usan los paneles)
// ---------------------------------------------------------------------------
export interface Usuario {
  id: string;
  nombre_completo: string;
  email: string;
  telefono?: string | null;
  whatsapp?: string | null;
  correo_contacto?: string | null;
  cargo?: string | null;
  experiencia?: string | null;
  especialidad?: string | null;
  foto_url?: string | null;
  rol: 'admin' | 'ejecutivo' | 'presidencia';
  estado: 'activo' | 'bloqueado' | 'inactivo';
  creado_por?: string | null;
  created_at: string;
  updated_at: string;
}

export interface Zona {
  id: string;
  nombre: string;
  tipo: 'interior' | 'exterior';
  descripcion?: string | null;
  capacidad?: number | null;
}

export interface Stand {
  id: string;
  codigo: string;
  zona_id: string;
  tipo: string;
  dimensiones?: string | null;
  precio_base?: string | number | null;
  descripcion?: string | null;
  estado: 'disponible' | 'bloqueado_temporal' | 'reservado' | 'vendido' | 'no_disponible';
  ejecutivo_id?: string | null;
  reserva_activa_id?: string | null;
}

export interface Contacto {
  id: string;
  empresa_id: string;
  nombre: string;
  cargo?: string | null;
  email?: string | null;
  whatsapp?: string | null;
  telefono?: string | null;
  estado: string;
}

export interface Empresa {
  id: string;
  razon_social: string;
  nombre_comercial?: string | null;
  rubro?: string | null;
  ciudad?: string | null;
  pais?: string | null;
  estado?: string | null;
  ejecutivo_id?: string | null;
  origen?: string | null;
  activo: boolean;
  contactos?: Contacto[];
  created_at: string;
}

export interface Lead {
  id: string;
  empresa_id: string;
  contacto_id?: string | null;
  ejecutivo_id?: string | null;
  origen?: string | null;
  rubro?: string | null;
  interes?: string | null;
  prioridad?: string | null;
  estado: string;
  proxima_accion?: string | null;
  fecha_proxima_accion?: string | null;
  activo: boolean;
  created_at: string;
}

export interface Reserva {
  id: string;
  empresa_id: string;
  lead_id?: string | null;
  stand_id: string;
  ejecutivo_id?: string | null;
  estado: 'bloqueado' | 'reservado' | 'vendido' | 'expirado' | 'cancelado';
  fecha_inicio?: string | null;
  fecha_expiracion?: string | null;
  fecha_extension?: string | null;
  motivo_extension?: string | null;
  monto?: string | number | null;
  created_at: string;
}

export interface Notificacion {
  id: string;
  usuario_id: string;
  tipo: string;
  titulo: string;
  mensaje: string;
  canal: string;
  estado: 'pendiente' | 'enviado' | 'leido';
  referencia_id?: string | null;
  created_at: string;
}

// ---------------------------------------------------------------------------
// Sesión
// ---------------------------------------------------------------------------
export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* almacenamiento no disponible */
  }
}

// ---------------------------------------------------------------------------
// Peticiones
// ---------------------------------------------------------------------------
export async function api<T>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  const token = getToken();
  const resp = await fetch(`${API_BASE}${ruta}`, {
    ...opciones,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(opciones.headers ?? {}),
    },
  });

  if (!resp.ok) {
    let detalle = `Error ${resp.status}`;
    try {
      const data = await resp.json();
      if (data?.detail) {
        detalle =
          typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      /* respuesta sin cuerpo JSON */
    }
    if (resp.status === 401) setToken(null);
    throw new Error(detalle);
  }

  if (resp.status === 204) return undefined as T;
  return (await resp.json()) as T;
}

// Descarga autenticada de documentos (PDF) generados.
export async function descargarDocumento(documentoId: string, nombre: string): Promise<void> {
  const token = getToken();
  const resp = await fetch(`${API_BASE}/comunicaciones/documentos/${documentoId}/descargar`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!resp.ok) throw new Error(`No se pudo descargar el documento (${resp.status})`);
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const enlace = document.createElement('a');
  enlace.href = url;
  enlace.download = nombre;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  URL.revokeObjectURL(url);
}

export async function login(email: string, password: string): Promise<Usuario> {
  const cuerpo = new URLSearchParams({ username: email, password });
  const resp = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: cuerpo,
  });
  if (!resp.ok) {
    const data = await resp.json().catch(() => ({}));
    throw new Error(
      typeof data?.detail === 'string' ? data.detail : 'No se pudo iniciar sesión',
    );
  }
  const data = (await resp.json()) as { access_token: string };
  setToken(data.access_token);
  return api<Usuario>('/auth/me');
}
