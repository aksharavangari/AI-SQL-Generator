import { createContext, useContext, useEffect, useState } from 'react';
import { get, post } from './api';

export type User = { username: string; role: string; settings: { theme: string; history_enabled: boolean; explanation_style: string } };

type AuthCtx = {
  user: User | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, password: string) => Promise<string>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
};

const Ctx = createContext<AuthCtx>(null as any);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = async () => {
    try {
      const data = await get<{ user: User }>('/api/me');
      setUser(data.user);
      // Apply server-side theme preference only if no explicit local theme exists? 
      // We respect browser local theme (sqlgen_theme) as source of truth on client.
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { refresh(); }, []);

  const login = async (username: string, password: string) => {
    const data = await post<{ user: User }>('/api/auth/login', { username, password });
    setUser(data.user);
  };
  const register = async (username: string, password: string) => {
    const data = await post<{ message: string }>('/api/auth/register', { username, password });
    return data.message || 'Account created.';
  };
  const logout = async () => {
    try { await post('/api/auth/logout', {}); } finally { setUser(null); }
  };

  return <Ctx.Provider value={{ user, loading, login, register, logout, refresh }}>{children}</Ctx.Provider>;
}

export function useAuth() { return useContext(Ctx); }
