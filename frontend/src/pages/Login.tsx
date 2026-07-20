import { useState } from 'react';
import { login } from '../api/client';

export function Login({ onLogin }: { onLogin: (token: string) => void }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      const result = await login(username, password);
      onLogin(result.token);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
    } finally {
      setBusy(false);
    }
  }

  return <div className="flex min-h-screen items-center justify-center bg-cloud px-4">
    <form onSubmit={submit} className="w-full max-w-xl rounded-lg border border-line bg-white p-8 shadow-sm">
      <div className="mb-8 text-center">
        <img src="/app-logo.png" alt="Azure Regional Readiness" className="mx-auto h-64 w-auto max-w-full object-contain sm:h-72" />
      </div>
      <label className="mb-4 block text-sm font-medium text-slate-700">User
        <input className="mt-1 w-full rounded-md border border-line px-3 py-2" value={username} onChange={event => setUsername(event.target.value)} />
      </label>
      <label className="mb-4 block text-sm font-medium text-slate-700">Password
        <input className="mt-1 w-full rounded-md border border-line px-3 py-2" type="password" value={password} onChange={event => setPassword(event.target.value)} />
      </label>
      {error && <div className="mb-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</div>}
      <button className="flex w-full items-center justify-center gap-2 rounded-md bg-azure px-4 py-2 font-medium text-white disabled:opacity-60" disabled={busy}>{busy ? 'Signing in...' : 'Sign in'}</button>
    </form>
  </div>;
}
