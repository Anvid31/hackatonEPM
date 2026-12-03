import { useEffect, useState } from 'react';
import { fetchCurrentUser, getStoredToken, loginRequest, setStoredToken } from './api/client';
import { AnalystWorkspace } from './components/analyst/AnalystWorkspace';
import { ClientWorkspace } from './components/client/ClientWorkspace';
import { LoginPage } from './components/LoginPage';
import type { AuthenticatedUser } from './types/epm';

export function App() {
  const [user, setUser] = useState<AuthenticatedUser | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const demoRole = params.get('demo');

    // Modo presentación embebida: autentica automáticamente con cuenta demo contra la API real
    if (demoRole === 'analyst') {
      loginRequest('analista@epm.com.co', 'epm2026')
        .then((res) => setUser(res.user))
        .catch(() => setUser(null))
        .finally(() => setCheckingSession(false));
      return;
    }

    if (demoRole === 'client') {
      const home = params.get('home') || 'H12';
      loginRequest(home, 'hogar2026')
        .then((res) => setUser(res.user))
        .catch(() => setUser(null))
        .finally(() => setCheckingSession(false));
      return;
    }

    if (!getStoredToken()) {
      setCheckingSession(false);
      return;
    }
    fetchCurrentUser()
      .then((u) => setUser(u))
      .catch(() => {
        setStoredToken(null);
        setUser(null);
      })
      .finally(() => setCheckingSession(false));
  }, []);

  const handleLogout = () => {
    setStoredToken(null);
    setUser(null);
    if (window.location.search.includes('demo=')) {
      window.history.replaceState({}, '', window.location.pathname);
    }
  };

  if (checkingSession) {
    return (
      <div className="status-box">
        <h2 style={{ color: '#007934', marginTop: 0 }}>Cargando plataforma...</h2>
        <p style={{ color: '#64748b' }}>EPM Smart Energy · Índice de Comportamiento Energético</p>
      </div>
    );
  }

  if (!user) {
    return <LoginPage onLoginSuccess={setUser} />;
  }

  if (user.role === 'analyst') {
    return <AnalystWorkspace user={user} onLogout={handleLogout} />;
  }

  return <ClientWorkspace user={user} onLogout={handleLogout} />;
}

export default App;
