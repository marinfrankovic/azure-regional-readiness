import { FormEvent, useState } from 'react';
import { login } from '../api/client';

export function LoginPage({ onLogin }: { onLogin: (token: string) => void }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      const response = await login(username, password);
      onLogin(response.token);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
    } finally {
      setBusy(false);
    }
  }

  return <main className="grid min-h-screen place-items-center bg-cloud px-4">
    <form onSubmit={submit} className="w-full max-w-xl rounded-lg border border-line bg-white p-8 shadow-sm">
      <div className="mb-8 text-center">
        <img src="/app-logo.png" alt="Azure Regional Readiness" className="mx-auto h-64 w-auto max-w-full object-contain sm:h-72" />
      </div>
      <label className="mb-4 block text-sm font-medium text-slate-700">User
        <input value={username} onChange={e => setUsername(e.target.value)} className="mt-1 w-full rounded-md border border-line px-3 py-2" />
      </label>
      <label className="mb-4 block text-sm font-medium text-slate-700">Password
        <input value={password} onChange={e => setPassword(e.target.value)} type="password" className="mt-1 w-full rounded-md border border-line px-3 py-2" />
      </label>
      {error && <div className="mb-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</div>}
      <button disabled={busy} className="w-full rounded-md bg-azure px-4 py-2 font-medium text-white disabled:opacity-60">{busy ? 'Signing in...' : 'Sign in'}</button>
    </form>
  </main>;
}
