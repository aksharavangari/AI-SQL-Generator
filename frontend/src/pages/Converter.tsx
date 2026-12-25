import { useState } from 'react';
import { post } from '../api';
import { PageHeader, Card, CodeBlock, CopyButton, EmptyState } from './shared';
import CodeEditor from '../components/CodeEditor';

const DIALECTS = ['SQL','MySQL','PostgreSQL','SQLite','Microsoft SQL Server (T-SQL)'];
export default function Converter() {
  const [source, setSource] = useState('MySQL');
  const [target, setTarget] = useState('PostgreSQL');
  const [sql, setSql] = useState('');
  const [res, setRes] = useState<any>(null);
  const [err, setErr] = useState('');
  const run = async () => { setErr(''); try { setRes(await post<any>('/api/convert',{sql,source_language:source,target_language:target})); } catch(e:any){ setErr(e.detail||'Conversion failed.'); } };
  return <div>
    <PageHeader title="SQL Dialect Converter" subtitle="Convert SQL between supported dialects. Review output before use." />
    <div className="grid xl:grid-cols-2 gap-6">
      <Card className="space-y-4">
        <div className="grid sm:grid-cols-2 gap-4">
          <div><label className="label">Source dialect</label><select className="select" value={source} onChange={e=>setSource(e.target.value)}>{DIALECTS.map(d=><option key={d}>{d}</option>)}</select></div>
          <div><label className="label">Target dialect</label><select className="select" value={target} onChange={e=>setTarget(e.target.value)}>{DIALECTS.filter(d=>d!==source).map(d=><option key={d}>{d}</option>)}</select></div>
        </div>
        <div><label className="label">Source SQL</label><CodeEditor value={sql} onChange={setSql} language="sql" height={280} /></div>
        {err && <div className="alert alert-error">{err}</div>}
        <button className="btn btn-primary w-full" onClick={run} disabled={!sql.trim()}>Convert SQL</button>
      </Card>
      <Card>
        <div className="flex items-center justify-between mb-3 gap-2 flex-wrap"><h2 className="font-semibold">Converted SQL</h2>{res?.converted && <CopyButton text={res.converted} />}</div>
        {!res ? <EmptyState title="No conversion yet" text="Enter SQL and click Convert SQL." /> : <div className="space-y-3">
          {res.errors?.map((e:string,i:number)=><div key={i} className="alert alert-error">{e}</div>)}
          {res.warnings?.map((w:string,i:number)=><div key={i} className="alert alert-warn">{w}</div>)}
          {res.converted ? <CodeBlock code={res.converted} /> : null}
        </div>}
      </Card>
    </div>
  </div>;
}
