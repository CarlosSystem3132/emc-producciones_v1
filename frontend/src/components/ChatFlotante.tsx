/* Chat flotante con IA (Agente 5 — Atención y reservas).
   Posicionado abajo a la izquierda para no chocar con el botón de WhatsApp. */

import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';

const API_BASE: string =
  (import.meta as any).env?.VITE_API_URL ?? 'http://localhost:8000/api/v1';

const WA_RESERVAS = '59178873090';

interface Mensaje {
  rol: 'usuario' | 'asistente';
  texto: string;
}

const BIENVENIDA: Mensaje = {
  rol: 'asistente',
  texto:
    '¡Hola! 👋 Soy el asistente de EXPOINCO 2027 (Expo Inmobiliaria y Construcción, 21-23 de abril, El Alto). ¿Te ayudo con stands, paquetes o reservas?',
};

export default function ChatFlotante() {
  const [abierto, setAbierto] = useState(false);
  const [mensajes, setMensajes] = useState<Mensaje[]>([BIENVENIDA]);
  const [entrada, setEntrada] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const finRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    finRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [mensajes, enviando]);

  const enviar = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const texto = entrada.trim();
    if (!texto || enviando) return;

    const historial: Mensaje[] = [...mensajes, { rol: 'usuario', texto }];
    setMensajes(historial);
    setEntrada('');
    setEnviando(true);
    setError(null);

    try {
      const resp = await fetch(`${API_BASE}/ia/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          mensajes: historial.slice(-10).map((m) => ({ rol: m.rol, contenido: m.texto })),
        }),
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        throw new Error(
          typeof data?.detail === 'string' ? data.detail : 'No pude responder ahora',
        );
      }
      setMensajes((prev) => [...prev, { rol: 'asistente', texto: data.respuesta }]);
    } catch (err) {
      const detalle = err instanceof Error ? err.message : 'Error inesperado';
      setError(detalle);
      setMensajes((prev) => [
        ...prev,
        {
          rol: 'asistente',
          texto:
            'Estoy con dificultades técnicas en este momento. 😅 Puedes escribirnos por WhatsApp y un ejecutivo te atiende.',
        },
      ]);
    } finally {
      setEnviando(false);
    }
  };

  return (
    <>
      {/* Botón flotante */}
      <button
        type="button"
        onClick={() => setAbierto(!abierto)}
        aria-label={abierto ? 'Cerrar chat' : 'Abrir chat de ayuda'}
        style={{
          position: 'fixed',
          left: 20,
          bottom: 20,
          zIndex: 9000,
          width: 58,
          height: 58,
          borderRadius: '50%',
          border: 'none',
          background: '#fab800',
          color: '#0e1015',
          fontSize: '1.55rem',
          cursor: 'pointer',
          boxShadow: '0 8px 24px rgba(0,0,0,0.28)',
        }}
      >
        {abierto ? '✕' : '💬'}
      </button>

      {/* Panel de chat */}
      {abierto && (
        <div
          style={{
            position: 'fixed',
            left: 20,
            bottom: 90,
            zIndex: 9000,
            width: 'min(360px, calc(100vw - 40px))',
            maxHeight: 'min(70vh, 560px)',
            display: 'flex',
            flexDirection: 'column',
            background: '#fff',
            borderRadius: 16,
            overflow: 'hidden',
            boxShadow: '0 18px 50px rgba(0,0,0,0.32)',
            border: '1px solid rgba(14,16,21,0.08)',
          }}
        >
          {/* Cabecera */}
          <div
            style={{
              background: '#0e1015',
              color: '#fff',
              padding: '14px 16px',
              display: 'flex',
              alignItems: 'center',
              gap: 10,
            }}
          >
            <div
              style={{
                width: 36,
                height: 36,
                borderRadius: '50%',
                background: '#fab800',
                color: '#0e1015',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: 700,
              }}
            >
              E
            </div>
            <div>
              <strong style={{ fontSize: '0.92rem' }}>Asistente EXPOINCO</strong>
              <div style={{ fontSize: '0.72rem', opacity: 0.75 }}>
                Atención 24/7 · IA · responde al instante
              </div>
            </div>
          </div>

          {/* Mensajes */}
          <div
            style={{
              flex: 1,
              overflowY: 'auto',
              padding: 14,
              display: 'flex',
              flexDirection: 'column',
              gap: 10,
              background: '#f4f6f9',
            }}
          >
            {mensajes.map((m, i) => (
              <div
                key={i}
                style={{
                  alignSelf: m.rol === 'usuario' ? 'flex-end' : 'flex-start',
                  maxWidth: '85%',
                  padding: '9px 13px',
                  borderRadius: 14,
                  fontSize: '0.85rem',
                  lineHeight: 1.5,
                  whiteSpace: 'pre-wrap',
                  background: m.rol === 'usuario' ? '#fab800' : '#fff',
                  color: '#0e1015',
                  border: m.rol === 'usuario' ? 'none' : '1px solid #e4e7ee',
                }}
              >
                {m.texto}
              </div>
            ))}
            {enviando && (
              <div
                style={{
                  alignSelf: 'flex-start',
                  padding: '9px 13px',
                  borderRadius: 14,
                  background: '#fff',
                  border: '1px solid #e4e7ee',
                  fontSize: '0.85rem',
                  opacity: 0.7,
                }}
              >
                escribiendo…
              </div>
            )}
            <div ref={finRef} />
          </div>

          {/* Error + fallback WhatsApp */}
          {error && (
            <div
              style={{
                padding: '8px 14px',
                fontSize: '0.75rem',
                background: '#fef2f2',
                color: '#b91c1c',
                borderTop: '1px solid #fecaca',
              }}
            >
              <a
                href={`https://wa.me/${WA_RESERVAS}?text=Hola,%20tengo%20una%20consulta%20sobre%20EXPOINCO%202027`}
                target="_blank"
                rel="noopener noreferrer"
                style={{ color: '#b91c1c', textDecoration: 'underline' }}
              >
                Continuar por WhatsApp →
              </a>
            </div>
          )}

          {/* Entrada */}
          <form
            onSubmit={enviar}
            style={{
              display: 'flex',
              gap: 8,
              padding: 12,
              background: '#fff',
              borderTop: '1px solid #e4e7ee',
            }}
          >
            <input
              value={entrada}
              onChange={(e) => setEntrada(e.target.value)}
              placeholder="Escribe tu consulta…"
              maxLength={500}
              style={{
                flex: 1,
                padding: '10px 12px',
                borderRadius: 10,
                border: '1px solid #e4e7ee',
                fontSize: '0.87rem',
                outline: 'none',
              }}
            />
            <button
              type="submit"
              disabled={enviando || !entrada.trim()}
              style={{
                padding: '10px 16px',
                borderRadius: 10,
                border: 'none',
                background: '#fab800',
                color: '#0e1015',
                fontWeight: 700,
                cursor: enviando ? 'wait' : 'pointer',
                opacity: enviando || !entrada.trim() ? 0.6 : 1,
              }}
            >
              ➤
            </button>
          </form>
        </div>
      )}
    </>
  );
}
