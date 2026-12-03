import type { ReactNode } from 'react';
import { LogOut } from 'lucide-react';
import type { AuthenticatedUser } from '../types/epm';

export interface NavItemConfig {
  id: string;
  label: string;
  icon: ReactNode;
}

interface AppShellProps {
  user: AuthenticatedUser;
  sectionLabel: string;
  navItems: NavItemConfig[];
  activeNav: string;
  onSelectNav: (id: string) => void;
  onLogout: () => void;
  children: ReactNode;
}

export function AppShell({
  user,
  sectionLabel,
  navItems,
  activeNav,
  onSelectNav,
  onLogout,
  children,
}: AppShellProps) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div>
          <div className="sidebar-brand-text">
            <div className="wordmark-compact">
              <span className="wordmark-epm">EPM</span>
              <span className="wordmark-rest">Smart Energy</span>
            </div>
            <span className="sidebar-brand-role">
              {user.role === 'analyst' ? 'Operación ICE' : 'Portal Mi Energía'}
            </span>
          </div>

          <div className="nav-section-label">{sectionLabel}</div>
          <nav className="nav-list" aria-label="Navegación principal">
            {navItems.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`nav-item ${activeNav === item.id ? 'active' : ''}`}
                onClick={() => onSelectNav(item.id)}
              >
                <span className="nav-icon-wrap">{item.icon}</span>
                <span>{item.label}</span>
              </button>
            ))}
          </nav>
        </div>

        <div className="sidebar-footer">
          <div className="user-pill">
            <div className="name">{user.display_name}</div>
            <div className="meta">
              {user.role === 'analyst' ? 'Analista EPM' : user.username}
            </div>
          </div>
          <button
            type="button"
            className="btn-ghost-logout"
            onClick={onLogout}
          >
            <LogOut size={15} />
            Cerrar sesión
          </button>
        </div>
      </aside>

      <main className="main-area">
        <div className="page-container">{children}</div>
      </main>
    </div>
  );
}
