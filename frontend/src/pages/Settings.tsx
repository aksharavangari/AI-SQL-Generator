import { useEffect, useState } from 'react';
import { get, post } from '../api';
import { useAuth } from '../auth';
import { useTheme } from '../theme';
import { PageHeader, Card } from './shared';

export default function SettingsPage() {
  const { user, refresh } = useAuth();
  const { theme, setTheme } = useTheme();
  const [settings, setSettings] = useState<any>(null);
  const [msg, setMsg] = useState('');
  useEffect(()=>{ get<any>('/api/settings').then(d=>setSettings(d.settings)); }, []);
  const save = async (patch: any) => {
    const d = await post<any>('/api/settings', patch);
    setSettings(d.settings);
    setMsg('Settings saved.');
    await refresh();
    setTimeout(()=>setMsg(''), 1500);
  };
  return <div>
    <PageHeader title="Settings" subtitle="Workspace preferences and account information." />
    {msg && <div className="alert alert-success mb-4">{msg}</div>}
    <div className="space-y-6 max-w-3xl">
      <Card>
        <h2 className="font-semibold mb-3">Appearance</h2>
        <label className="label">Theme</label>
        <div className="flex gap-2 flex-wrap">
          <button className={`btn ${theme==='light'?'btn-primary':'btn-secondary'}`} onClick={()=>{ setTheme('light'); save({theme:'light'}); }}>Light</button>
          <button className={`btn ${theme==='dark'?'btn-primary':'btn-secondary'}`} onClick={()=>{ setTheme('dark'); save({theme:'dark'}); }}>Dark</button>
        </div>
        <p className="help mt-3">Theme is saved for this browser and account. It is the only place where theme is changed.</p>
      </Card>
      <Card>
        <h2 className="font-semibold mb-3">Data & privacy</h2>
        <label className="flex items-center gap-3 text-sm">
          <input type="checkbox" checked={!!settings?.history_enabled} onChange={e=>save({history_enabled: e.target.checked})} />
          Save my history (prompts and generated code)
        </label>
        <div className="mt-4">
          <label className="label">Default explanation style</label>
          <select className="select max-w-xs" value={settings?.explanation_style || 'beginner'} onChange={e=>save({explanation_style:e.target.value})}>
            <option value="beginner">Beginner-friendly</option>
            <option value="technical">Technical</option>
          </select>
        </div>
      </Card>
      <Card>
        <h2 className="font-semibold mb-3">Account</h2>
        <div className="text-sm"><span className="muted">Signed in as:</span> <span className="font-medium">{user?.username}</span> ({user?.role})</div>
        <p className="help mt-3">AI service configuration is managed by the application owner. API keys are never shown in the browser.</p>
      </Card>
    </div>
  </div>;
}
