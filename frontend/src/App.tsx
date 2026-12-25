import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './auth';
import { ThemeProvider, useTheme } from './theme';
import Layout from './components/Layout';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import Generator from './pages/Generator';
import SchemaAssistant from './pages/SchemaAssistant';
import Explainer from './pages/Explainer';
import Debugger from './pages/Debugger';
import Optimizer from './pages/Optimizer';
import Validator from './pages/Validator';
import Converter from './pages/Converter';
import TestGenerator from './pages/TestGenerator';
import Assistant from './pages/Assistant';
import HistoryPage from './pages/History';
import FavouritesPage from './pages/Favourites';
import SettingsPage from './pages/Settings';
import AdminPage from './pages/Admin';
import { useEffect } from 'react';

function Protected({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="min-h-screen flex items-center justify-center" style={{ color: 'var(--text-muted)' }}>Loading...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function PublicOnly({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="min-h-screen flex items-center justify-center" style={{ color: 'var(--text-muted)' }}>Loading...</div>;
  if (user) return <Navigate to="/" replace />;
  return <>{children}</>;
}

function ThemeSync() {
  // ThemeProvider already applies localStorage theme; this component is placeholder
  const { theme } = useTheme();
  useEffect(() => { document.documentElement.setAttribute('data-theme', theme); }, [theme]);
  return null;
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <ThemeSync />
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<PublicOnly><Login /></PublicOnly>} />
            <Route path="/register" element={<PublicOnly><Register /></PublicOnly>} />
            <Route path="/" element={<Protected><Layout /></Protected>}>
              <Route index element={<Dashboard />} />
              <Route path="generator" element={<Generator />} />
              <Route path="schema" element={<SchemaAssistant />} />
              <Route path="explain" element={<Explainer />} />
              <Route path="debug" element={<Debugger />} />
              <Route path="optimize" element={<Optimizer />} />
              <Route path="validator" element={<Validator />} />
              <Route path="convert" element={<Converter />} />
              <Route path="tests" element={<TestGenerator />} />
              <Route path="assistant" element={<Assistant />} />
              <Route path="history" element={<HistoryPage />} />
              <Route path="favourites" element={<FavouritesPage />} />
              <Route path="settings" element={<SettingsPage />} />
              <Route path="admin" element={<AdminPage />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}
