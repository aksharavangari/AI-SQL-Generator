import { useState } from 'react';
import { post } from '../api';
import { PageHeader, Card, CodeBlock, EmptyState } from './shared';
import CodeEditor from '../components/CodeEditor';

export default function Debugger() {
  const [language, setLanguage] = useState('SQL');
  const [code, setCode] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [out, setOut] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const run = async () => { setErr(''); setLoading(true); try { const d=await post<any>('/api/correct',{code,language,error_message:errorMsg||null}); setOut(d.result||''); } catch(e:any){ setErr(e.detail||'Request failed.'); } finally{ setLoading(false);} };
  return <div>
    <PageHeader title="Error Debugger" subtitle="Paste broken code and the error message to get a suggested fix." />
    <div className="grid xl:grid-cols-2 gap-6">
      <Card className="space-y-4">
        <div><label className="label">Language</label><select className="select" value={language} onChange={e=>setLanguage(e.target.value)}>{['SQL','MySQL','PostgreSQL','SQLite','Microsoft SQL Server (T-SQL)','Python'].map(d=><option key={d}>{d}</option>)}</select></div>
        <div><label className="label">Broken code</label><CodeEditor value={code} onChange={setCode} language={language} height={220} /></div>
        <div><label className="label">Error message (optional)</label><textarea className="textarea" style={{minHeight:100}} value={errorMsg} onChange={e=>setErrorMsg(e.target.value)} /></div>
        {err && <div className="alert alert-error">{err}</div>}
        <button className="btn btn-primary w-full" onClick={run} disabled={loading || !code.trim()}>{loading?'Analyzing...':'Suggest Fix'}</button>
      </Card>
      <Card>{out ? <><h2 className="font-semibold mb-3">Suggested fix</h2><CodeBlock code={out} /></> : <EmptyState title="No fix yet" text="Paste failing code and click Suggest Fix." />}</Card>
    </div>
  </div>;
}
