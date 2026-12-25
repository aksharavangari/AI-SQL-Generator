import { useEffect, useState } from 'react';
import { get, post } from '../api';
import { PageHeader, Card, EmptyState } from './shared';
import CodeEditor from '../components/CodeEditor';

export default function SchemaAssistant() {
  const [schema, setSchema] = useState('');
  const [samples, setSamples] = useState<Record<string,string>>({});
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState('');
  useEffect(() => { get<any>('/api/schema/samples').then(d=>setSamples(d.samples||{})).catch(()=>{}); }, []);
  const analyze = async () => {
    setErr('');
    try { setResult(await post<any>('/api/schema/er', { code: schema, language: 'SQL' })); }
    catch(e:any){ setErr(e.detail || 'Could not parse schema.'); setResult(null); }
  };
  return (
    <div>
      <PageHeader title="Schema Assistant" subtitle="Inspect schema DDL, relationships, and an ER diagram." />
      <div className="grid xl:grid-cols-[1.05fr_0.95fr] gap-6">
        <Card>
          <div className="label">Sample schemas</div>
          <div className="grid sm:grid-cols-2 gap-2 mb-4">
            {Object.keys(samples).map(name => <button key={name} className="btn btn-secondary" onClick={()=>setSchema(samples[name])}>{name}</button>)}
          </div>
          <label className="label">CREATE TABLE statements</label>
          <CodeEditor value={schema} onChange={setSchema} language="sql" height={280} />
          <div className="flex gap-2 mt-4 flex-wrap">
            <button className="btn btn-primary" onClick={analyze} disabled={!schema.trim()}>Analyze schema</button>
            <button className="btn btn-secondary" onClick={()=>{setSchema(''); setResult(null); setErr('');}}>Clear</button>
          </div>
          {err && <div className="alert alert-error mt-4">{err}</div>}
        </Card>
        <Card>
          <h2 className="font-semibold mb-3">Schema preview</h2>
          {!result ? <EmptyState title="No schema analyzed" text="Paste a schema or load a sample, then click Analyze schema." /> : (
            <div className="space-y-3">
              <div className="text-sm muted">Tables: {Object.keys(result.tables||{}).length}</div>
              {Object.entries(result.tables||{}).map(([name, cols]: any) => (
                <details key={name} className="rounded-xl border p-3" style={{borderColor:'var(--border)'}}>
                  <summary className="cursor-pointer font-medium text-sm">{name} ({cols.length} columns)</summary>
                  <div className="mt-2 text-sm mono muted">{cols.join(', ') || 'No columns parsed'}</div>
                </details>
              ))}
              {!!(result.relationships||[]).length && <div><div className="text-sm font-medium mb-1">Relationships</div><div className="text-sm muted">{result.relationships.join(', ')}</div></div>}
            </div>
          )}
        </Card>
      </div>
      {result?.svg && (
        <Card className="mt-6">
          <h2 className="font-semibold mb-3">ER diagram</h2>
          <div className="overflow-auto rounded-xl border p-3" style={{borderColor:'var(--border)', background:'var(--surface-2)'}} dangerouslySetInnerHTML={{__html: result.svg}} />
          <p className="help mt-3">Diagram is generated from parsed schema (best-effort). Review complex constraints manually.</p>
        </Card>
      )}
    </div>
  );
}
