import { useState } from 'react';
import { post } from '../api';
import { PageHeader, Card, EmptyState } from './shared';
import CodeEditor from '../components/CodeEditor';

export default function Explainer() {
  const [language, setLanguage] = useState('SQL');
  const [code, setCode] = useState('');
  const [style, setStyle] = useState<'beginner'|'technical'>('beginner');
  const [out, setOut] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const run = async () => { setErr(''); setLoading(true); try { const d=await post<any>('/api/explain',{code,language,style}); setOut(d.result||''); } catch(e:any){ setErr(e.detail||'Request failed.'); } finally{ setLoading(false);} };
  return <div>
    <PageHeader title="Code Explainer" subtitle="Get a clear explanation of SQL or Python code." />
    <div className="grid xl:grid-cols-2 gap-6">
      <Card className="space-y-4">
        <div><label className="label">Language</label><select className="select" value={language} onChange={e=>setLanguage(e.target.value)}>{['SQL','MySQL','PostgreSQL','SQLite','Microsoft SQL Server (T-SQL)','Python'].map(d=><option key={d}>{d}</option>)}</select></div>
        <div><label className="label">Explanation style</label><select className="select" value={style} onChange={e=>setStyle(e.target.value as any)}><option value="beginner">Beginner-friendly</option><option value="technical">Technical</option></select></div>
        <div><label className="label">Code</label><CodeEditor value={code} onChange={setCode} language={language} height={260} /></div>
        {err && <div className="alert alert-error">{err}</div>}
        <button className="btn btn-primary w-full" onClick={run} disabled={loading || !code.trim()}>{loading?'Explaining...':'Explain Code'}</button>
      </Card>
      <Card>{out ? <><h2 className="font-semibold mb-3">Explanation</h2><div className="text-sm whitespace-pre-wrap leading-7" style={{color:'var(--text)'}}>{out}</div></> : <EmptyState title="No explanation yet" text="Paste code and click Explain Code." />}</Card>
    </div>
  </div>;
}
