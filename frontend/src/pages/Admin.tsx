import { useEffect, useState } from 'react';
import { get } from '../api';
import { useAuth } from '../auth';
import { PageHeader, Card, EmptyState } from './shared';

export default function AdminPage() {
  const { user } = useAuth();
  const [users, setUsers] = useState<any[]>([]);
  const [err, setErr] = useState('');
  useEffect(()=>{ if(user?.role==='admin') get<any>('/api/admin/users').then(d=>setUsers(d.users||[])).catch(e=>setErr(e.detail||'Failed')); }, [user]);
  if (user?.role !== 'admin') return <Card><div className="text-sm muted">Admin access required.</div></Card>;
  return <div>
    <PageHeader title="Admin" subtitle="Registered users (admin only)." />
    {err && <div className="alert alert-error mb-4">{err}</div>}
    <Card>
      {!users.length ? <EmptyState title="No users" text="No registered users found." /> : (
        <div className="overflow-auto">
          <table className="w-full text-sm">
            <thead><tr className="text-left border-b" style={{borderColor:'var(--border)'}}><th className="py-2 pr-4">ID</th><th className="py-2 pr-4">Username</th><th className="py-2">Role</th></tr></thead>
            <tbody>{users.map(u=><tr key={u.id} className="border-b" style={{borderColor:'var(--border)'}}><td className="py-2 pr-4">{u.id}</td><td className="py-2 pr-4">{u.username}</td><td className="py-2">{u.role}</td></tr>)}</tbody>
          </table>
        </div>
      )}
    </Card>
  </div>;
}
