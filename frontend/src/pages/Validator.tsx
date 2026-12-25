import { useState } from 'react';
import { post } from '../api';
import { PageHeader, Card, CodeBlock, EmptyState } from './shared';

export default function Validator() {
  const [tab, setTab] = useState<'syntax'|'safety'|'compare'>('syntax');
  const [language, setLanguage] = useState('SQL');
  const [code, setCode] = useState('');
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState('');
  const [a, setA] = useState('');
  const [b, setB] = useState('');
  const runValidate = async () => { setErr(''); try { setResult(await post<any>('/api/validate',{code,language})); } catch(e:any){ setErr(e.detail||'Failed'); } };
  const runSafety = async () => { setErr(''); try { setResult(await post<any>('/api/safety',{code,language})); } catch(e:any){ setErr(e.detail||'Failed'); } };
  const diff = () => {
    const al=a.split('\n'); const bl=b.split('\n');
    // simple unified diff display
    const lines: string[] = [];
    const max=Math.max(al.length,bl.length);
    for(let i=0;i<max;i++){ if(al[i]===bl[i]) lines.push(' '+(al[i]??'')); else { if(al[i]!==undefined) lines.push('-'+al[i]); if(bl[i]!==undefined) lines.push('+'+bl[i]); } }
    return lines.join('\n');
  };
  return <div>
    <PageHeader title="Code Validator" subtitle="Static syntax checks, SQL safety analysis, and code comparison. No code is executed." />
    <div className="flex gap-2 mb-4 flex-wrap">
      {(['syntax','safety','compare'] as const).map(t => <button key={t} className={`btn ${tab===t?'btn-primary':'btn-secondary'}`} onClick={()=>{setTab(t); setResult(null); setErr('');}}>{t==='syntax'?'Syntax Validation':t==='safety'?'SQL Safety':'Compare'}</button>)}
    </div>
    {tab!=='compare' ? (
      <div className="grid xl:grid-cols-2 gap-6">
        <Card className="space-y-4">
          <div><label className="label">Language / dialect</label><select className="select" value={language} onChange={e=>setLanguage(e.target.value)}>{['SQL','MySQL','PostgreSQL','SQLite','Microsoft SQL Server (T-SQL)','Python'].map(d=><option key={d}>{d}</option>)}</select></div>
          <div><label className="label">Code</label><textarea className="textarea mono" style={{minHeight:260}} value={code} onChange={e=>setCode(e.target.value)} /></div>
          {err && <div className="alert alert-error">{err}</div>}
          <button className="btn btn-primary w-full" onClick={tab==='syntax'?runValidate:runSafety}>{tab==='syntax'?'Validate Syntax':'Analyze Safety'}</button>
          <p className="help">Static analysis only. It does not guarantee runtime/database correctness or safety.</p>
        </Card>
        <Card>
          {!result ? <EmptyState title="No results yet" text="Run a check to see results." /> : (
            <div className="space-y-3">
              {result.issues && <>
                <div className={`alert ${result.ok?'alert-success':'alert-error'}`}>{result.ok ? `Syntax check passed (${result.statement_count} statement(s)).` : 'Issues found.'}</div>
                {result.issues.map((i:any,idx:number)=><div key={idx} className={`alert ${i.level==='error'?'alert-error':i.level==='warning'?'alert-warn':'alert-info'}`}><strong>{i.level.toUpperCase()}</strong>{i.line?` (line ${i.line}${i.column?`, col ${i.column}`:''})`:''}: {i.message}</div>)}
                {result.normalized && <><div className="font-medium text-sm">Normalized SQL</div><CodeBlock code={result.normalized} /></>}
              </>}
              {result.findings && <>
                <div className={`alert ${result.safe?'alert-success':'alert-warn'}`}>{result.safe?'No high/medium-risk patterns detected (advisory).':'Potentially risky patterns detected (advisory).'}</div>
                <div className="text-sm muted">Statements analyzed: {result.statement_count}</div>
                {result.findings.map((f:any,idx:number)=><div key={idx} className={`alert ${f.severity==='high'?'alert-error':f.severity==='medium'?'alert-warn':'alert-info'}`}><strong>{f.severity.toUpperCase()}</strong>: {f.message}{f.recommendation && <div className="mt-1">Recommendation: {f.recommendation}</div>}</div>)}
              </>}
            </div>
          )}
        </Card>
      </div>
    ) : (
      <div className="grid xl:grid-cols-2 gap-6">
        <Card className="space-y-4">
          <div><label className="label">Original</label><textarea className="textarea mono" style={{minHeight:220}} value={a} onChange={e=>setA(e.target.value)} /></div>
          <div><label className="label">Modified</label><textarea className="textarea mono" style={{minHeight:220}} value={b} onChange={e=>setB(e.target.value)} /></div>
        </Card>
        <Card>
          <h2 className="font-semibold mb-3">Unified diff</h2>
          {(a||b) ? <CodeBlock code={diff()} /> : <EmptyState title="Nothing to compare" text="Enter original and modified code." />}
        </Card>
      </div>
    )}
  </div>;
}
