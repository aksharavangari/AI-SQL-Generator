import Editor from '@monaco-editor/react';
import { useEffect, useState } from 'react';

type Props = {
  value: string;
  onChange?: (v: string) => void;
  language?: string;
  height?: number | string;
  readOnly?: boolean;
};

function mapLang(lang?: string) {
  const l = (lang || '').toLowerCase();
  if (l.includes('python')) return 'python';
  if (l.includes('sql') || l.includes('postgres') || l.includes('mysql') || l.includes('sqlite') || l.includes('tsql')) return 'sql';
  return 'plaintext';
}

export default function CodeEditor({ value, onChange, language, height = 260, readOnly }: Props) {
  const [useTextarea, setUseTextarea] = useState(false);
  useEffect(() => {
    const small = window.matchMedia('(max-width: 768px)').matches;
    setUseTextarea(small);
  }, []);
  const theme = document.documentElement.getAttribute('data-theme') === 'dark' ? 'vs-dark' : 'light';
  if (useTextarea) {
    return (
      <textarea className="textarea mono" style={{ minHeight: typeof height === 'number' ? height : 260 }}
        value={value} onChange={(e) => onChange?.(e.target.value)} readOnly={readOnly} />
    );
  }
  return (
    <div className="rounded-xl overflow-hidden border" style={{ borderColor: 'var(--border)' }}>
      <Editor
        height={height}
        language={mapLang(language)}
        value={value}
        theme={theme}
        onChange={(v) => onChange?.(v || '')}
        options={{
          minimap: { enabled: false },
          fontSize: 13,
          lineNumbers: 'on',
          readOnly,
          scrollBeyondLastLine: false,
          wordWrap: 'on',
          automaticLayout: true,
        }}
        loading={<div className="p-4 text-sm muted">Loading editor...</div>}
      />
    </div>
  );
}
