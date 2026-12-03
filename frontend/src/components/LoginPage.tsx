import { FormEvent, useEffect, useState } from 'react';
import { Eye, EyeOff, Home, ShieldCheck } from 'lucide-react';
import { fetchDemoAccounts, loginRequest } from '../api/client';
import type { AuthenticatedUser, DemoAccountInfo } from '../types/epm';
import { LoginParticles } from './LoginParticles';

interface LoginPageProps {
  onLoginSuccess: (user: AuthenticatedUser) => void;
}

export function LoginPage({ onLoginSuccess }: LoginPageProps) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [demoAccounts, setDemoAccounts] = useState<DemoAccountInfo[]>([]);
  const [selectedClient, setSelectedClient] = useState('');

  useEffect(() => {
    fetchDemoAccounts()
      .then((accounts) => {
        setDemoAccounts(accounts);
        const firstClient = accounts.find((a) => a.role === 'client');
        if (firstClient) setSelectedClient(firstClient.username);
      })
      .catch(() => {
        // Permite login manual si falla la carga de cuentas demo
      });
  }, []);

  const analystDemo = demoAccounts.find((a) => a.role === 'analyst');
  const clientDemos = demoAccounts.filter((a) => a.role === 'client');

  const performLogin = async (userVal: string, passVal: string) => {
    setError(null);
    setLoading(true);
    try {
      const res = await loginRequest(userVal, passVal);
      onLoginSuccess(res.user);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'No se pudo iniciar sesión');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !password.trim()) {
      setError('Completa usuario y contraseña');
      return;
    }
    void performLogin(username.trim(), password);
  };

  return (
    <div className="login-shell">
      <section className="login-visual" aria-label="EPM Smart Energy">
        <LoginParticles />

        <div className="login-visual-overlay">
          <div className="login-wordmark">
            <span className="wordmark-epm-light">EPM</span>
            <span className="wordmark-sep">/</span>
            <span className="wordmark-sub-light">Smart Energy</span>
          </div>

          <div className="login-visual-caption">
            <h1>Del medidor inteligente al cuidado de nuestros embalses.</h1>
            <p>
              Monitoreo horario AMI, desagregación de cargas y recomendaciones personalizadas para
              hogares y equipos operativos de EPM.
            </p>
          </div>
        </div>
      </section>

      <section className="login-panel">
        <div className="login-card">
          <div className="login-card-header">
            <div className="wordmark-compact">
              <span className="wordmark-epm">EPM</span>
              <span className="wordmark-rest">Smart Energy</span>
            </div>
            <h2>Iniciar sesión</h2>
          </div>

          {error && <div className="error-banner">{error}</div>}

          <form onSubmit={handleSubmit} noValidate>
            <div className="form-field">
              <label htmlFor="username">Usuario</label>
              <input
                id="username"
                type="text"
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
              />
            </div>

            <div className="form-field">
              <label htmlFor="password">Contraseña</label>
              <div className="password-input-wrap">
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                >
                  {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
            </div>

            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? 'Ingresando...' : 'Entrar'}
            </button>
          </form>

          {demoAccounts.length > 0 && (
            <div className="demo-box">
              <div className="demo-box-title">Acceso rápido demo</div>

              {analystDemo && (
                <button
                  type="button"
                  className="btn-secondary btn-full interactive-btn"
                  disabled={loading}
                  onClick={() => void performLogin(analystDemo.username, analystDemo.demo_password)}
                >
                  <ShieldCheck size={16} color="#007934" />
                  <span>Analista EPM</span>
                </button>
              )}

              {clientDemos.length > 0 && (
                <div className="demo-client-block">
                  <label htmlFor="demoClientSelect" className="demo-client-label">
                    Simular cliente ({clientDemos.length} hogares)
                  </label>
                  <select
                    id="demoClientSelect"
                    className="demo-select"
                    value={selectedClient}
                    onChange={(e) => setSelectedClient(e.target.value)}
                  >
                    {clientDemos.map((c) => (
                      <option key={c.username} value={c.username}>
                        {c.household_id} · ICE {c.ice_score?.toFixed(1) ?? '—'} ·{' '}
                        {c.arquetipo ?? 'Cliente'}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    className="btn-secondary btn-full interactive-btn"
                    disabled={loading || !selectedClient}
                    onClick={() => {
                      const acc = clientDemos.find((c) => c.username === selectedClient);
                      if (acc) void performLogin(acc.username, acc.demo_password);
                    }}
                  >
                    <Home size={15} />
                    <span>Entrar como hogar</span>
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
