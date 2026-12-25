import { useEffect, useState } from 'react';
import { get, del } from '../api';
import { PageHeader, Card, CodeBlock, EmptyState } from './shared';

export default function FavouritesPage() {
  const [items, setItems] = useState<any[]>([]);
  const load = async () => { const d = await get<any>('/api/favourites'); setItems(d.items||[]); };
  useEffect(()=>{ load(); }, []);
  return <div>
    <PageHeader title="Favourites" subtitle="Saved code snippets for quick reuse." />
    {!items.length ? <EmptyState title="No favourites yet" text="Save generated code from your workflow to see it here." /> : (
      <div className="space-y-4">
        {items.map(item => (
          <Card key={item.id}>
            <div className="flex items-start justify-between gap-3 flex-wrap">
              <div>
                <div className="text-xs muted mb-1">{item.language}</div>
                <div className="font-semibold">{item.title}</div>
                {item.prompt && <div className="text-sm muted mt-1">{item.prompt.slice(0,140)}</div>}
              </div>
              <button className="btn btn-secondary" onClick={async()=>{ await del(`/api/favourites/${item.id}`); load(); }}>Remove</button>
            </div>
            <details className="mt-3"><summary className="cursor-pointer text-sm font-medium">View code</summary><div className="mt-3"><CodeBlock code={item.code||''} /></div></details>
          </Card>
        ))}
      </div>
    )}
  </div>;
}
