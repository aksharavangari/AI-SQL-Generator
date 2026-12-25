import { useEffect, useState } from 'react';
import { get, post } from '../api';
import { PageHeader, Card, CopyButton, DownloadButton } from './shared';
import CodeEditor from '../components/CodeEditor';

const EXAMPLES: Record<string, string[]> = {
  "SQL": ["Find the top 5 customers by total purchase amount.", "Show monthly order counts for 2024.", "List employees earning above department average."],
  "MySQL": ["Find the top 5 customers by total purchase amount.", "Show monthly order counts for 2024.", "List employees earning above department average."],
  "PostgreSQL": ["Find the top 5 customers by total purchase amount.", "Show monthly order counts for 2024.", "List employees earning above department average."],
  "SQLite": ["Find the top 5 customers by total purchase amount.", "Show monthly order counts for 2024.", "List employees earning above department average."],
  "Microsoft SQL Server (T-SQL)": ["Find the top 5 customers by total purchase amount.", "Show monthly order counts for 2024.", "List employees earning above department average."],
  "Python": ["Read a CSV and print the top 5 rows by revenue.", "Count word frequency in a text file.", "Fetch JSON from an API and save selected fields to CSV."],
};

export default function Generator() {
  const [config, setConfig] = useState<any>(null);
  const [language, setLanguage] = useState('SQL');
  const [description, setDescription] = useState('');
  const [schema, setSchema] = useState('');
  const [output, setOutput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [samples, setSamples] = useState<Record<string,string>>({});
  const [favTitle, setFavTitle] = useState('');
  const [favMsg, setFavMsg] = useState('');

  useEffect(() => { get<any>('/api/config').then(setConfig).catch(() => {}); get<any>('/api/schema/samples').then(d=>setSamples(d.samples||{})).catch(()=>{}); }, []);
  const dialects: string[] = config?.dialects || Object.keys(EXAMPLES);
  const canGenerate = !!config?.ai_configured && description.trim().length > 0 && !loading;

  const generate = async () => {
    setError(''); setLoading(true);
    try {
      const data = await post<any>('/api/generate', { language, description, schema: schema.trim() || null });
      setOutput(data.code || '');
    } catch (e: any) {
      setError(e?.detail || 'Generation failed.');
    } finally { setLoading(false); }
  };

  const saveFavourite = async () => {
    setFavMsg('');
    try {
      await post('/api/favourites', { title: favTitle || 'Saved snippet', language, code: output, prompt: description });
      setFavMsg('Saved to favourites.');
      setFavTitle('');
    } catch (e:any) {
      setFavMsg(e?.detail || 'Could not save favourite.');
    }
  };

  return (
    <div>
      <PageHeader title="Code Generator" subtitle="Describe what you need. Review the result before using it." />
      <div className={`grid gap-6 ${output ? 'xl:grid-cols-[1.05fr_0.95fr]' : 'grid-cols-1'}`}>
        <Card>
          <div className="space-y-4">
            <div>
              <label className="label">Language / dialect</label>
              <select className="select" value={language} onChange={(e) => setLanguage(e.target.value)}>
                {dialects.map(d => <option key={d} value={d}>{d}</option>)}
              </select>
            </div>

            <div>
              <div className="label">Example prompts</div>
              <div className="grid sm:grid-cols-3 gap-2">
                {(EXAMPLES[language] || EXAMPLES['SQL']).slice(0,3).map((ex, i) => (
                  <button key={i} type="button" className="btn btn-secondary !justify-start !items-start text-left !h-auto !py-3" onClick={() => setDescription(ex)}>
                    <span className="text-xs leading-5">{ex}</span>
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="label">Describe your request</label>
              <textarea className="textarea" style={{ minHeight: 170 }} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Example: Find the top 5 customers by total purchase amount." />
              <p className="help">Your request is sent to the AI service. Omit confidential data.</p>
            </div>

            <details className="rounded-xl border p-4" style={{ borderColor: 'var(--border)', background: 'var(--surface-2)' }}>
              <summary className="cursor-pointer font-medium text-sm">Optional database schema (schema-aware generation)</summary>
              <div className="mt-3 space-y-3">
                <CodeEditor value={schema} onChange={setSchema} language="sql" height={180} />
                <div className="grid sm:grid-cols-2 gap-2">
                  {Object.keys(samples).map(name => (
                    <button key={name} type="button" className="btn btn-secondary" onClick={() => setSchema(samples[name])}>Sample: {name}</button>
                  ))}
                </div>
                {schema && <button type="button" className="btn btn-ghost" onClick={() => setSchema('')}>Clear schema</button>}
              </div>
            </details>

            <div className="text-sm muted">AI service: {config?.ai_configured ? 'Available' : 'Unavailable'}</div>
            {error && <div className="alert alert-error">{error}</div>}
            {!config?.ai_configured && <div className="alert alert-info">AI service is not available right now. Please try again later.</div>}

            <button className="btn btn-primary w-full" disabled={!canGenerate} onClick={generate}>
              {loading ? 'Generating...' : 'Generate Code'}
            </button>
          </div>
        </Card>

        {output && (
          <Card>
            <div className="flex items-center justify-between gap-3 mb-4 flex-wrap">
              <div>
                <h2 className="font-semibold">Generated code</h2>
                <p className="text-sm muted">{language}</p>
              </div>
              <div className="flex gap-2 flex-wrap">
                <CopyButton text={output} />
                <DownloadButton text={output} filename={language === 'Python' ? 'generated.py' : 'generated.sql'} />
              </div>
            </div>
            <CodeEditor value={output} language={language} height={420} readOnly />
            <div className="mt-4 flex gap-2 flex-wrap items-end">
              <div className="flex-1 min-w-[220px]">
                <label className="label">Save as favourite</label>
                <input className="input" value={favTitle} onChange={(e)=>setFavTitle(e.target.value)} placeholder="Title for this snippet" />
              </div>
              <button className="btn btn-secondary" onClick={saveFavourite} disabled={!output.trim()}>Save favourite</button>
            </div>
            {favMsg && <div className="text-sm mt-2 muted">{favMsg}</div>}
            <p className="help mt-3">Review generated code before use. It is never executed automatically.</p>
          </Card>
        )}
      </div>
      {!output && <div className="mt-4"><div className="text-sm muted">Output will appear here after generation.</div></div>}
    </div>
  );
}
