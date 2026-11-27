/* Utilidades compartidas de las vistas del panel. */

import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { api } from '../panelApi';

// ---------------------------------------------------------------------------
// Etiquetas de estado
// ---------------------------------------------------------------------------
const ETIQUETAS: Record<string, string> = {
  disponible: 'Disponible',
  bloqueado_temporal: 'Bloqueado 30 min',
  reservado: 'Reservado',
  vendido: 'Vendido',
  no_disponible: 'No disponible',
  bloqueado: 'Bloqueado',
  expirado: 'Expirado',
  cancelado: 'Cancelado',
  activo: 'Activo',
  inactivo: 'Inactivo',
  pendiente: 'Pendiente',
  prospecto: 'Prospecto',
  contactado: 'Contactado',
  interesado: 'Interesado',
  propuesta_enviada: 'Propuesta enviada',
  en_negociacion: 'En negociación',
  reserva_temporal: 'Reserva temporal',
  descartado: 'Descartado',
  alta: 'Alta',
  media: 'Media',
  baja: 'Baja',
};

export function etiquetaEstado(estado: string): string {
  return ETIQUETAS[estado] ?? estado;
}

export function Badge({ estado }: { estado: string }) {
  return <span className={`badge ${estado}`}>{etiquetaEstado(estado)}</span>;
}

// ---------------------------------------------------------------------------
// Componentes básicos
// ---------------------------------------------------------------------------
export function Cargando({ texto = 'Cargando…' }: { texto?: string }) {
  return <div className="vacio">{texto}</div>;
}

export function AvisoError({ error }: { error: string | null }) {
  if (!error) return null;
  return <div className="mensaje-error">{error}</div>;
}

export function Tabla({
  columnas,
  children,
}: {
  columnas: string[];
  children: ReactNode;
}) {
  return (
    <div className="tabla-scroll">
      <table className="tabla">
        <thead>
          <tr>
            {columnas.map((c) => (
              <th key={c}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Hook de carga de datos
// ---------------------------------------------------------------------------
export function useDatos<T>(ruta: string | null) {
  const [datos, setDatos] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    if (!ruta) {
      setDatos(null);
      setCargando(false);
      return;
    }
    let cancelado = false;
    setCargando(true);
    api<T>(ruta)
      .then((d) => {
        if (!cancelado) {
          setDatos(d);
          setError(null);
        }
      })
      .catch((e: unknown) => {
        if (!cancelado) setError(e instanceof Error ? e.message : 'Error de carga');
      })
      .finally(() => {
        if (!cancelado) setCargando(false);
      });
    return () => {
      cancelado = true;
    };
  }, [ruta, version]);

  return {
    datos,
    error,
    cargando,
    recargar: () => setVersion((v) => v + 1),
  };
}

// ---------------------------------------------------------------------------
// Formateo
// ---------------------------------------------------------------------------
export function fechaCorta(iso: string | null | undefined): string {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString('es-BO', {
      dateStyle: 'short',
      timeStyle: 'short',
    });
  } catch {
    return iso;
  }
}

export function monto(valor: string | number | null | undefined): string {
  if (valor === null || valor === undefined) return '—';
  const n = typeof valor === 'string' ? parseFloat(valor) : valor;
  return Number.isNaN(n) ? String(valor) : `$us ${n.toLocaleString('es-BO')}`;
}
