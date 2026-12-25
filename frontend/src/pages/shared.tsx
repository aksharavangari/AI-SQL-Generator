import { useState } from 'react';
import { Copy, Download, Check } from 'lucide-react';

export function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div className="mb-6">
      <h1 className="page-title">{title}</h1>
      {subtitle && <p className="page-sub">{subtitle}</p>}
    </div>
  );
}

export function Card({ children, className = '' }: { children: React.ReactNode; className?: string }) {
  return <div className={`card p-5 ${className}`}>{children}</div>;
}

export function CodeBlock({ code }: { code: string; language?: string }) {
  return (
    <pre className="overflow-auto rounded-xl p-4 text-sm leading-6" style={{ background: 'var(--bg-subtle)', border: '1px solid var(--border)', color: 'var(--text)', minHeight: 120 }}>
      <code>{code}</code>
    </pre>
  );
}

export function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button className="btn btn-secondary" onClick={async () => { await navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 1200); }}>
      {copied ? <Check size={16} /> : <Copy size={16} />} {copied ? 'Copied' : 'Copy'}
    </button>
  );
}

export function DownloadButton({ text, filename }: { text: string; filename: string }) {
  return (
    <button className="btn btn-secondary" onClick={() => {
      const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a'); a.href = url; a.download = filename; a.click(); URL.revokeObjectURL(url);
    }}>
      <Download size={16} /> Download
    </button>
  );
}

export function EmptyState({ title, text }: { title: string; text: string }) {
  return (
    <div className="rounded-xl border border-dashed p-8 text-center" style={{ borderColor: 'var(--border-strong)', background: 'var(--surface-2)' }}>
      <div className="font-semibold mb-1" style={{ color: 'var(--text)' }}>{title}</div>
      <div className="text-sm" style={{ color: 'var(--text-muted)' }}>{text}</div>
    </div>
  );
}
