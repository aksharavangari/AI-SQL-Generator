import { useState } from 'react';
import { post } from '../api';
import { PageHeader, Card, CodeBlock, CopyButton, DownloadButton, EmptyState } from './shared';
import CodeEditor from '../components/CodeEditor';

export default function TestGenerator() {
  const [language, setLanguage] = useState('Python');
  const [framework, setFramework] = useState('pytest');
  const [code, setCode] = useState('');
  const [out, setOut] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const run = async () => { setErr(''); setLoading(true); try { const d=await post<any>('/api/test-generate',{code,language,framework}); setOut(d.code||''); } catch(e:any){ setErr(e.detail||'Request failed.'); } finally{ setLoading(false);} };
  return <div>
    <PageHeader title="AI Test Generator" subtitle="Generate unit tests for code. Tests are never executed automatically." />
    <div className="grid xl:grid-cols-2 gap-6">
      <Card className="space-y-4">
        <div className="grid sm:grid-cols-2 gap-4">
          <div><label className="label">Language</label><select className="select" value={language} onChange={e=>setLanguage(e.target.value)}>{['Python','SQL','MySQL','PostgreSQL','SQLite','Microsoft SQL Server (T-SQL)'].map(d=><option key={d}>{d}</option>)}</select></div>
          <div><label className="label">Framework</label><select className="select" value={framework} onChange={e=>setFramework(e.target.value)}><option value="pytest">pytest</option><option value="unittest">unittest</option></select></div>
        </div>
        <div><label className="label">Code to test</label><CodeEditor value={code} onChange={setCode} language={language} height={280} /></div>
        {err && <div className="alert alert-error">{err}</div>}
        <button className="btn btn-primary w-full" onClick={run} disabled={loading||!code.trim()}>{loading?'Generating...':'Generate Tests'}</button>
      </Card>
      <Card>
        <div className="flex items-center justify-between mb-3 gap-2 flex-wrap"><h2 className="font-semibold">Generated tests</h2>{out && <div className="flex gap-2"><CopyButton text={out} /><DownloadButton text={out} filename="test_generated.py" /></div>}</div>
        {out ? <CodeBlock code={out} /> : <EmptyState title="No tests yet" text="Provide code and click Generate Tests." />}
      </Card>
    </div>
  </div>;
}
