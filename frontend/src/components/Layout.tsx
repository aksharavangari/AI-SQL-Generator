import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth';
import {
  LayoutDashboard, Code2, Database, BookOpen, Bug, Gauge, ShieldCheck, ArrowRightLeft,
  FlaskConical, Wand2, History, Star, Settings, LogOut, Menu, X, User
} from 'lucide-react';
import { useState } from 'react';

const nav = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/generator', label: 'Code Generator', icon: Code2 },
  { to: '/schema', label: 'Schema Assistant', icon: Database },
  { to: '/explain', label: 'Code Explainer', icon: BookOpen },
  { to: '/debug', label: 'Error Debugger', icon: Bug },
  { to: '/optimize', label: 'Optimizer', icon: Gauge },
  { to: '/validator', label: 'Code Validator', icon: ShieldCheck },
  { to: '/convert', label: 'SQL Converter', icon: ArrowRightLeft },
  { to: '/tests', label: 'Test Generator', icon: FlaskConical },
  { to: '/assistant', label: 'Code Assistant', icon: Wand2 },
  { to: '/history', label: 'History', icon: History },
  { to: '/favourites', label: 'Favourites', icon: Star },
  { to: '/settings', label: 'Settings', icon: Settings },
  { to: '/admin', label: 'Admin', icon: User, adminOnly: true },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  const doLogout = async () => { await logout(); navigate('/login'); };

  const navItems = (onClick?: () => void) => (
    <nav className="flex flex-col gap-1">
      {nav.filter((item: any) => !item.adminOnly || user?.role === 'admin').map((item) => {
        const Icon = item.icon;
        return (
          <NavLink key={item.to} to={item.to} end={item.to === '/'} onClick={onClick}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                isActive ? 'bg-[var(--accent-soft)] text-[var(--accent)]' : 'text-[var(--text-muted)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text)]'
              }`
            }>
            <Icon size={18} />
            <span>{item.label}</span>
          </NavLink>
        );
      })}
    </nav>
  );

  return (
    <div className="min-h-screen app-bg" style={{ background: 'var(--bg)' }}>
      <div className="lg:hidden sticky top-0 z-40 flex items-center justify-between px-4 h-14 border-b"
           style={{ background: 'var(--surface)', borderColor: 'var(--border)' }}>
        <button className="btn btn-ghost !p-2" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
        <div className="font-semibold text-sm">SQL Generator</div>
        <div className="w-9" />
      </div>

      {open && <div className="fixed inset-0 bg-black/30 z-40 lg:hidden" onClick={() => setOpen(false)} />}

      <aside className={`fixed top-0 left-0 z-50 h-full w-[280px] border-r flex flex-col transition-transform lg:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full'}`}
             style={{ background: 'var(--surface)', borderColor: 'var(--border)' }}>
        <div className="px-5 py-5 border-b flex items-center justify-between" style={{ borderColor: 'var(--border)' }}>
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl flex items-center justify-center" style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}>
              <Code2 size={18} />
            </div>
            <div>
              <div className="font-bold text-sm" style={{ color: 'var(--text)' }}>SQL Generator</div>
              <div className="text-xs" style={{ color: 'var(--text-muted)' }}>Developer workspace</div>
            </div>
          </div>
          <button className="lg:hidden btn btn-ghost !p-2" onClick={() => setOpen(false)} aria-label="Close menu"><X size={18} /></button>
        </div>
        <div className="flex-1 overflow-y-auto p-3">{navItems(() => setOpen(false))}</div>
        <div className="p-4 border-t" style={{ borderColor: 'var(--border)' }}>
          <div className="flex items-center gap-3 mb-3 px-2">
            <div className="w-8 h-8 rounded-full flex items-center justify-center" style={{ background: 'var(--bg-subtle)', color: 'var(--text-muted)' }}>
              <User size={16} />
            </div>
            <div className="min-w-0">
              <div className="text-sm font-semibold truncate">{user?.username}</div>
              <div className="text-xs" style={{ color: 'var(--text-muted)' }}>{user?.role}</div>
            </div>
          </div>
          <button onClick={doLogout} className="btn btn-secondary w-full justify-center">
            <LogOut size={16} /> Sign out
          </button>
        </div>
      </aside>

      <main className="lg:pl-[280px] min-h-screen">
        <div className="max-w-[1520px] mx-auto p-4 sm:p-6 lg:p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
