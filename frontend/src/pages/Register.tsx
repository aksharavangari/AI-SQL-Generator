import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth';
import { Code2, Eye, EyeOff } from 'lucide-react';

export default function Register() {
  const { register } = useAuth();
  const nav = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [show, setShow] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(''); setSuccess('');
    setLoading(true);
    try {
      const msg = await register(username.trim(), password);
      setSuccess(msg);
      setTimeout(() => nav('/login'), 700);
    } catch (err: any) {
      setError(err?.detail || 'Unable to create account.');
    } finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4" style={{ background: 'var(--bg)' }}>
      <div className="w-full max-w-[440px]">
        <div className="card p-8">
          <div className="flex flex-col items-center text-center mb-6">
            <div className="w-12 h-12 rounded-2xl flex items-center justify-center mb-4" style={{ background: 'var(--accent-soft)', color: 'var(--accent)', border: '1px solid var(--border)' }}>
              <Code2 size={22} />
            </div>
            <h1 className="text-2xl font-bold tracking-tight" style={{ color: 'var(--text)' }}>Create account</h1>
            <p className="mt-2 text-sm" style={{ color: 'var(--text-muted)' }}>Set up your workspace account</p>
          </div>
          {error && <div className="alert alert-error mb-4">{error}</div>}
          {success && <div className="alert alert-success mb-4">{success}</div>}
          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="label" htmlFor="username">Username</label>
              <input id="username" className="input" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" placeholder="Choose a username" />
            </div>
            <div>
              <label className="label" htmlFor="password">Password</label>
              <div className="relative">
                <input id="password" className="input pr-11" type={show ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" placeholder="Create a password" />
                <button type="button" className="absolute right-2 top-1/2 -translate-y-1/2 p-2 rounded-md" style={{ color: 'var(--text-muted)' }}
                  onClick={() => setShow(!show)} aria-label={show ? 'Hide password' : 'Show password'}>
                  {show ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
              <p className="help">Use a strong, unique password.</p>
            </div>
            <button type="submit" className="btn btn-primary w-full" disabled={loading || !username.trim() || !password}>
              {loading ? 'Creating account...' : 'Create account'}
            </button>
          </form>
          <div className="mt-6 pt-5 border-t text-center" style={{ borderColor: 'var(--border)' }}>
            <Link to="/login" className="text-sm font-medium" style={{ color: 'var(--accent)' }}>Back to sign in</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
