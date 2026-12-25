import { useState } from 'react';
import { post } from '../api';
import { PageHeader, Card, CodeBlock, CopyButton, EmptyState } from './shared';
import CodeEditor from '../components/CodeEditor';

export default function Assistant() {
  const [language, setLanguage] = useState('SQL');
  const [code, setCode] = useState('');
  const [instruction, setInstruction] = useState('');
  const [out, setOut] = useState('');
  const [diff, setDiff] = useState('');
  const [err, setErr] = useState('');
  const [loading, setLoading] = useState(false);
  const run = async () => { setErr(''); setLoading(true); try { const d=await post<any>('/api/followup',{code,language,instruction}); setOut(d.code||''); setDiff(d.diff||''); } catch(e:any){ setErr(e.detail||'Request failed.'); } finally{ setLoading(false);} };
  return <div>
    <PageHeader title="Code Assistant" subtitle="Refine existing code with natural-language instructions." />
    <div className="grid xl:grid-cols-2 gap-6">
      <Card className="space-y-4">
        <div><label className="label">Language</label><select className="select" value={language} onChange={e=>setLanguage(e.target.value)}>{['SQL','MySQL','PostgreSQL','SQLite','Microsoft SQL Server (T-SQL)','Python'].map(d=><option key={d}>{d}</option>)}</select></div>
        <div><label className="label">Current code</label><CodeEditor value={code} onChange={setCode} language={language} height={240} /></div>
        <div><label className="label">Instruction</label><textarea className="textarea" style={{minHeight:120}} value={instruction} onChange={e=>setInstruction(e.target.value)} placeholder="e.g., Add pagination and handle empty input safely" /></div>
        {err && <div className="alert alert-error">{err}</div>}
        <button className="btn btn-primary w-full" onClick={run} disabled={loading||!code.trim()||!instruction.trim()}>{loading?'Applying...':'Apply Instruction'}</button>
      </Card>
      <Card>
        <div className="flex items-center justify-between mb-3 gap-2 flex-wrap"><h2 className="font-semibold">Revised code</h2>{out && <CopyButton text={out} />}</div>
        {out ? <><CodeBlock code={out} />{diff && <details className="mt-4"><summary className="cursor-pointer text-sm font-medium">Diff (original → revised)</summary><div className="mt-2"><CodeBlock code={diff} /></div></details>}</> : <EmptyState title="No revision yet" text="Enter code and an instruction, then click Apply Instruction." />}
      </Card>
    </div>
  </div>;
}
