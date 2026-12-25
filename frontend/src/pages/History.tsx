import { useEffect, useState } from 'react';
import { get, del, post } from '../api';
import { PageHeader, Card, CodeBlock, EmptyState, CopyButton } from './shared';

export default function HistoryPage() {
  const [items, setItems] = useState<any[]>([]);
  const [q, setQ] = useState('');
  const [err, setErr] = useState('');
  const load = async () => { try { const d = await get<any>('/api/history' + (q?`?q=${encodeURIComponent(q)}`:'')); setItems(d.items||[]);} catch(e:any){ setErr(e.detail||'Failed to load history.'); } };
  useEffect(() => { void load(); }, []); // initial load; search uses button
  return <div>
    <PageHeader title="History" subtitle="Your saved prompts and generated results." />
    <Card className="mb-4">
      <div className="flex gap-2 flex-wrap">
        <input className="input max-w-md" placeholder="Search history..." value={q} onChange={e=>setQ(e.target.value)} />
        <button className="btn btn-secondary" onClick={load}>Search</button>
        <button className="btn btn-danger" onClick={async()=>{ if(confirm('Clear all history?')){ await post('/api/history/clear',{}); load(); } }}>Clear history</button>
      </div>
      {err && <div className="alert alert-error mt-3">{err}</div>}
    </Card>
    {!items.length ? <EmptyState title="No history yet" text="Generated results will appear here when history is enabled." /> : (
      <div className="space-y-4">
        {items.map(item => (
          <Card key={item.id}>
            <div className="flex items-start justify-between gap-3 flex-wrap">
              <div>
                <div className="text-xs muted mb-1">{new Date(item.created_at*1000).toLocaleString()} · {item.operation} · {item.language}</div>
                <div className="text-sm font-medium">{item.prompt?.slice(0,160)}</div>
              </div>
              <div className="flex gap-2"><CopyButton text={item.output||''} /><button className="btn btn-secondary" onClick={async()=>{ await del(`/api/history/${item.id}`); load(); }}>Delete</button></div>
            </div>
            <details className="mt-3"><summary className="cursor-pointer text-sm font-medium">View output</summary><div className="mt-3"><CodeBlock code={item.output||''} /></div></details>
          </Card>
        ))}
      </div>
    )}
  </div>;
}
