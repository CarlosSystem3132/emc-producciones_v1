/* Shell del panel: login, navegación responsiva y ruteo de secciones. */

import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import type { Usuario } from './panelApi';
import { api, getToken, login, setToken } from './panelApi';
import { Dashboard, Reportes } from './vistas/Dashboard';
import { StandsVista } from './vistas/Stands';
import { EjecutivosVista, EmpresasVista, LeadsVista } from './vistas/CRM';
import { ComunicacionVista } from './vistas/Comunicacion';
import { AgentesIAVista, AprobacionesVista } from './vistas/Agentes';
import { NotificacionesVista, ReservasVista } from './vistas/Operacion';

interface Seccion {
  id: string;
  etiqueta: string;
  icono: string;
  soloAdmin?: boolean;
  titulo: string;
}

const SECCIONES: Seccion[] = [
  { id: 'dashboard', etiqueta: 'Dashboard', icono: '📊', titulo: 'Dashboard comercial' },
  { id: 'stands', etiqueta: 'Stands', icono: '▦', titulo: 'Inventario de stands' },
  { id: 'reservas', etiqueta: 'Reservas', icono: '🗓', titulo: 'Reservas y bloqueos' },
  { id: 'leads', etiqueta: 'Leads', icono: '🎯', titulo: 'Leads y oportunidades' },
  { id: 'empresas', etiqueta: 'Empresas', icono: '🏢', titulo: 'Cartera de empresas' },
  { id: 'equipo', etiqueta: 'Equipo', icono: '👥', titulo: 'Equipo de ventas', soloAdmin: true },
  {
    id: 'comunicacion',
    etiqueta: 'Comunicación',
    icono: '✉️',
    titulo: 'Comunicación comercial',
  },
  {
    id: 'aprobaciones',
    etiqueta: 'Aprobaciones',
    icono: '✅',
    titulo: 'Envíos por confirmar',
  },
  {
    id: 'agentes',
    etiqueta: 'Agentes IA',
    icono: '🤖',
    titulo: 'Agentes de inteligencia artificial',
    soloAdmin: true,
  },
  { id: 'notificaciones', etiqueta: 'Notificaciones', icono: '🔔', titulo: 'Notificaciones' },
  { id: 'reportes', etiqueta: 'Reportes', icono: '📈', titulo: 'Reportes comerciales' },
];

export default function PanelApp() {
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [verificando, setVerificando] = useState(true);
  const [seccion, setSeccion] = useState('dashboard');
  const [sidebarAbierta, setSidebarAbierta] = useState(false);

  // Restaura la sesión si ya hay token.
  useEffect(() => {
    if (!getToken()) {
      setVerificando(false);
      return;
    }
    api<Usuario>('/auth/me')
      .then((u) => setUsuario(u))
      .catch(() => setToken(null))
      .finally(() => setVerificando(false));
  }, []);

  if (verificando) {
    return <div className="panel-login"><div className="login-caja">Verificando sesión…</div></div>;
  }

  if (!usuario) {
    return <LoginScreen onLogin={(u) => { setUsuario(u); setSeccion('dashboard'); }} />;
  }

  const visibles = SECCIONES.filter((s) => !s.soloAdmin || usuario.rol === 'admin');
  const actual = visibles.find((s) => s.id === seccion) ?? visibles[0];

  const navegar = (id: string) => {
    setSeccion(id);
    setSidebarAbierta(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const cerrarSesion = () => {
    setToken(null);
    setUsuario(null);
  };

  return (
    <div className="panel">
      <div
        className={`panel-backdrop ${sidebarAbierta ? 'visible' : ''}`}
        onClick={() => setSidebarAbierta(false)}
      />

      <aside className={`panel-sidebar ${sidebarAbierta ? 'abierta' : ''}`}>
        <div className="panel-marca">
          <strong>EXPOINCO 2027</strong>
          <span>Panel comercial · EMC Producciones</span>
        </div>
        <nav className="panel-nav">
          {visibles.map((s) => (
            <button
              key={s.id}
              type="button"
              className={actual.id === s.id ? 'activa' : ''}
              onClick={() => navegar(s.id)}
            >
              <span aria-hidden="true">{s.icono}</span> {s.etiqueta}
            </button>
          ))}
        </nav>
        <div className="panel-usuario">
          <div className="nombre">{usuario.nombre_completo}</div>
          <div className="rol">{usuario.rol}</div>
          <button type="button" onClick={cerrarSesion}>
            Cerrar sesión
          </button>
        </div>
      </aside>

      <main className="panel-main">
        <header className="panel-topbar">
          <button
            type="button"
            className="panel-hamburguesa"
            aria-label="Abrir menú"
            onClick={() => setSidebarAbierta(true)}
          >
            ☰
          </button>
          <h1>{actual.titulo}</h1>
        </header>

        {actual.id === 'dashboard' && <Dashboard usuario={usuario} />}
        {actual.id === 'stands' && <StandsVista usuario={usuario} />}
        {actual.id === 'reservas' && <ReservasVista usuario={usuario} />}
        {actual.id === 'leads' && <LeadsVista usuario={usuario} />}
        {actual.id === 'empresas' && <EmpresasVista usuario={usuario} />}
        {actual.id === 'equipo' && <EjecutivosVista usuario={usuario} />}
        {actual.id === 'comunicacion' && <ComunicacionVista usuario={usuario} />}
        {actual.id === 'aprobaciones' && <AprobacionesVista usuario={usuario} />}
        {actual.id === 'agentes' && <AgentesIAVista usuario={usuario} />}
        {actual.id === 'notificaciones' && <NotificacionesVista usuario={usuario} />}
        {actual.id === 'reportes' && <Reportes usuario={usuario} />}
      </main>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Pantalla de login
// ---------------------------------------------------------------------------
function LoginScreen({ onLogin }: { onLogin: (u: Usuario) => void }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  const enviar = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setEnviando(true);
    setError(null);
    try {
      const usuario = await login(email, password);
      onLogin(usuario);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo iniciar sesión');
    } finally {
      setEnviando(false);
    }
  };

  return (
    <div className="panel-login">
      <form className="login-caja" onSubmit={enviar}>
        <h1>EXPOINCO 2027</h1>
        <p className="sub">Panel comercial · EMC Producciones</p>
        {error && <div className="login-error">{error}</div>}
        <div className="campo">
          <label>Correo</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="username"
          />
        </div>
        <div className="campo">
          <label>Contraseña</label>
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
          />
        </div>
        <button type="submit" disabled={enviando}>
          {enviando ? 'Ingresando…' : 'Iniciar sesión'}
        </button>
      </form>
    </div>
  );
}
