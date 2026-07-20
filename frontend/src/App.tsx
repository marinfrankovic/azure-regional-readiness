import { useState } from 'react';
import { Shell } from './components/Shell';
import { Login } from './pages/Login';
import { NewAssessment } from './pages/NewAssessment';
import { Runs } from './pages/Runs';
import { Settings } from './pages/Settings';
import type { AssessmentDraft } from './types';

type Page = 'new' | 'runs' | 'settings';

export default function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem('appToken') || '');
  const [page, setPage] = useState<Page>('new');
  const [draft, setDraft] = useState<AssessmentDraft | null>(null);
  function logout() {
    sessionStorage.removeItem('appToken');
    setToken('');
    setPage('new');
  }
  if (!token) return <Login onLogin={(next) => { sessionStorage.setItem('appToken', next); setToken(next); }} />;
  return <Shell page={page} setPage={setPage} onLogout={logout}>
    {page === 'new' && <NewAssessment appToken={token} draft={draft} onDraftLoaded={() => setDraft(null)} />}
    {page === 'runs' && <Runs appToken={token} onEditRun={(nextDraft) => { setDraft(nextDraft); setPage('new'); }} />}
    {page === 'settings' && <Settings />}
  </Shell>;
}
