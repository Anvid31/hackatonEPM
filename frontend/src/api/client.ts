import type {
  AnalyticsOverviewResponse,
  AuthenticatedUser,
  ClientDashboardResponse,
  DemoAccountInfo,
  ElNinoSimulationRequest,
  ElNinoSimulationResponse,
  LoginResponse,
} from '../types/epm';

const API_BASE = '/api';
const TOKEN_STORAGE_KEY = 'epm_ice_access_token';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

function authHeaders(): HeadersInit {
  const token = getStoredToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function loginRequest(username: string, password: string): Promise<LoginResponse> {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const errBody = await res.json().catch(() => ({}));
    throw new Error(errBody.detail || `Error de autenticación (${res.status})`);
  }
  const data: LoginResponse = await res.json();
  setStoredToken(data.access_token);
  return data;
}

export async function fetchDemoAccounts(): Promise<DemoAccountInfo[]> {
  const res = await fetch(`${API_BASE}/auth/demo-accounts`);
  if (!res.ok) throw new Error('No se pudieron cargar las cuentas demo');
  return res.json();
}

export async function fetchCurrentUser(): Promise<AuthenticatedUser> {
  const res = await fetch(`${API_BASE}/auth/me`, { headers: authHeaders() });
  if (!res.ok) {
    setStoredToken(null);
    throw new Error('Sesión expirada');
  }
  return res.json();
}

export async function fetchClientDashboard(): Promise<ClientDashboardResponse> {
  const res = await fetch(`${API_BASE}/client/me`, { headers: authHeaders() });
  if (!res.ok) {
    throw new Error(`No se pudo cargar la información de tu hogar (${res.status})`);
  }
  return res.json();
}

export async function fetchAnalyticsOverview(): Promise<AnalyticsOverviewResponse> {
  const res = await fetch(`${API_BASE}/analytics/overview`, { headers: authHeaders() });
  if (!res.ok) {
    throw new Error(`No se pudo consultar el panel analítico (${res.status})`);
  }
  return res.json();
}

export async function simulateElNino(
  payload: ElNinoSimulationRequest
): Promise<ElNinoSimulationResponse> {
  const res = await fetch(`${API_BASE}/analytics/el-nino/simulate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(`Error al simular El Niño (${res.status})`);
  }
  return res.json();
}
