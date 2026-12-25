import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { get } from '../api';
import { useAuth } from '../auth';
import { PageHeader, Card } from './shared';
import { Code2, Database, BookOpen, Bug, Gauge, ShieldCheck, ArrowRightLeft, FlaskConical, Wand2, History, Star, Settings } from 'lucide-react';

const tools = [
  { to: '/generator', label: 'Code Generator', desc: 'Generate SQL or Python from natural language.', icon: Code2 },
  { to: '/schema', label: 'Schema Assistant', desc: 'Inspect schema and visualize ER diagrams.', icon: Database },
  { to: '/explain', label: 'Code Explainer', desc: 'Understand existing code.', icon: BookOpen },
  { to: '/debug', label: 'Error Debugger', desc: 'Find and fix issues.', icon: Bug },
  { to: '/optimize', label: 'Optimizer', desc: 'Review performance and readability.', icon: Gauge },
  { to: '/validator', label: 'Code Validator', desc: 'Static syntax and SQL safety checks.', icon: ShieldCheck },
  { to: '/convert', label: 'SQL Converter', desc: 'Convert SQL between dialects.', icon: ArrowRightLeft },
  { to: '/tests', label: 'Test Generator', desc: 'Generate tests (not executed).', icon: FlaskConical },
  { to: '/assistant', label: 'Code Assistant', desc: 'Refine code with follow-up instructions.', icon: Wand2 },
  { to: '/history', label: 'History', desc: 'Search and reuse past work.', icon: History },
  { to: '/favourites', label: 'Favourites', desc: 'Saved snippets.', icon: Star },
  { to: '/settings', label: 'Settings', desc: 'Theme and preferences.', icon: Settings },
];

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState('');
  useEffect(() => { get<any>('/api/dashboard').then(setData).catch((e) => setErr(e.detail || 'Failed to load dashboard.')); }, []);
  const stats = data?.stats;
  const quota = data?.quota;
  return (
    <div>
      <PageHeader title={`Welcome back, ${user?.username || ''}`} subtitle="Your workspace overview. Metrics are based on your saved activity." />
      {err && <div className="alert alert-error mb-4">{err}</div>}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <Card><div className="text-sm muted">Total operations</div><div className="text-3xl font-bold mt-2">{stats?.total_operations ?? '—'}</div></Card>
        <Card><div className="text-sm muted">Generations</div><div className="text-3xl font-bold mt-2">{stats?.total_generations ?? '—'}</div></Card>
        <Card><div className="text-sm muted">Favourites</div><div className="text-3xl font-bold mt-2">{stats?.favourites ?? '—'}</div></Card>
        <Card><div className="text-sm muted">Quota left today</div><div className="text-3xl font-bold mt-2">{quota ? (quota.remaining ?? 'Unlimited') : '—'}</div></Card>
      </div>

      <Card className="mb-6">
        <div className="grid md:grid-cols-3 gap-4 text-sm">
          <div><span className="muted">AI service:</span> <span className="font-medium">{data?.ai_configured ? 'Available' : 'Unavailable'}</span></div>
          <div><span className="muted">History storage:</span> <span className="font-medium">{user?.settings?.history_enabled ? 'On' : 'Off'}</span></div>
          <div><span className="muted">Role:</span> <span className="font-medium">{user?.role}</span></div>
        </div>
      </Card>

      <div className="mb-6">
        <h2 className="text-lg font-semibold mb-3">Developer tools</h2>
        <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
          {tools.map((t) => {
            const Icon = t.icon;
            return (
              <Link key={t.to} to={t.to} className="card p-4 hover:shadow-md transition-shadow block">
                <div className="flex items-start gap-3">
                  <div className="w-9 h-9 rounded-xl flex items-center justify-center shrink-0" style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}><Icon size={18} /></div>
                  <div className="min-w-0">
                    <div className="font-semibold text-sm">{t.label}</div>
                    <div className="text-xs mt-1 muted leading-5">{t.desc}</div>
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      </div>

      <div className="grid lg:grid-cols-[1.2fr_0.8fr] gap-6">
        <Card>
          <h2 className="text-lg font-semibold mb-4">Recent activity</h2>
          {!stats?.recent?.length ? <div className="text-sm muted">No saved activity yet.</div> : (
            <div className="space-y-3">
              {stats.recent.slice(0, 8).map((r: any, i: number) => (
                <div key={i} className="p-3 rounded-xl" style={{ background: 'var(--bg-subtle)', border: '1px solid var(--border)' }}>
                  <div className="text-xs muted mb-1">{new Date(r.created_at * 1000).toLocaleString()} · {r.operation} · {r.language}</div>
                  <div className="text-sm">{(r.prompt || '').slice(0, 120)}</div>
                </div>
              ))}
            </div>
          )}
        </Card>
        <Card>
          <h2 className="text-lg font-semibold mb-4">Saved favourites</h2>
          {!data?.favourites?.length ? <div className="text-sm muted">No favourites yet.</div> : (
            <div className="space-y-3">
              {data.favourites.map((f: any) => (
                <div key={f.id} className="p-3 rounded-xl" style={{ background: 'var(--bg-subtle)', border: '1px solid var(--border)' }}>
                  <div className="text-xs muted mb-1">{f.language}</div>
                  <div className="text-sm font-medium">{f.title}</div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
