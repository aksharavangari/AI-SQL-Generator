import { useState } from 'react';
import { post } from '../api';
import { PageHeader, Card, EmptyState } from './shared';
import CodeEditor from '../components/CodeEditor';

export default function Optimizer() {
  const [language, setLanguage] = useState('SQL');
  const [code, setCode] = useState('');
  const [schema, setSchema] = useState('');
  const [out, setOut] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const run = async () => { setErr(''); setLoading(true); try { const d=await post<any>('/api/optimize',{code,language,schema:schema||null}); setOut(d.result||''); } catch(e:any){ setErr(e.detail||'Request failed.'); } finally{ setLoading(false);} };
  return <div>
    <PageHeader title="Optimizer" subtitle="Static-analysis review for performance and readability. No code is executed." />
    <div className="grid xl:grid-cols-2 gap-6">
      <Card className="space-y-4">
        <div><label className="label">Language</label><select className="select" value={language} onChange={e=>setLanguage(e.target.value)}>{['SQL','MySQL','PostgreSQL','SQLite','Microsoft SQL Server (T-SQL)','Python'].map(d=><option key={d}>{d}</option>)}</select></div>
        <div><label className="label">Code to review</label><CodeEditor value={code} onChange={setCode} language={language} height={220} /></div>
        <div><label className="label">Optional schema</label><CodeEditor value={schema} onChange={setSchema} language="sql" height={160} /></div>
        {err && <div className="alert alert-error">{err}</div>}
        <button className="btn btn-primary w-full" onClick={run} disabled={loading || !code.trim()}>{loading?'Analyzing...':'Analyze'}</button>
      </Card>
      <Card>{out ? <><h2 className="font-semibold mb-3">Review</h2><div className="text-sm whitespace-pre-wrap leading-7">{out}</div></> : <EmptyState title="No review yet" text="Paste code and click Analyze." />}</Card>
    </div>
  </div>;
}
