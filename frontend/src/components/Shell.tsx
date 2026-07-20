import { Activity, History, LogOut, Settings } from 'lucide-react';

type Page = 'new' | 'runs' | 'settings';

export function Shell({ page, setPage, onLogout, children }: { page: Page; setPage: (page: Page) => void; onLogout: () => void; children: React.ReactNode }) {
  const nav = [
    { key: 'new' as const, label: 'New assessment', icon: Activity },
    { key: 'runs' as const, label: 'Runs', icon: History },
    { key: 'settings' as const, label: 'Settings / diagnostics', icon: Settings }
  ];
  return <div className="min-h-screen bg-cloud">
    <aside className="fixed inset-y-0 left-0 hidden w-72 border-r border-line bg-white px-5 py-6 lg:block">
      <div className="mb-8 flex items-center gap-3">
        <img src="/app-logo.png" alt="Azure Readiness" className="h-12 w-12 rounded-md object-cover" />
        <div>
          <div className="text-xl font-semibold text-ink">Azure Readiness</div>
          <div className="mt-1 text-sm text-slate-500">Regional migration, DR, and HA checks</div>
        </div>
      </div>
      <nav className="space-y-2">
        {nav.map(item => {
          const Icon = item.icon;
          return <button key={item.key} onClick={() => setPage(item.key)} className={`flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-sm ${page === item.key ? 'bg-azure text-white' : 'text-slate-700 hover:bg-slate-100'}`}>
            <Icon size={18} /> {item.label}
          </button>;
        })}
      </nav>
      <button onClick={onLogout} className="absolute bottom-6 left-5 right-5 flex items-center gap-3 rounded-md border border-line px-3 py-2 text-left text-sm text-slate-700 hover:bg-slate-100">
        <LogOut size={18} /> Logout
      </button>
    </aside>
    <main className="lg:pl-72">
      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">{children}</div>
    </main>
    <nav className="fixed inset-x-0 bottom-0 flex border-t border-line bg-white lg:hidden">
      {nav.map(item => <button key={item.key} onClick={() => setPage(item.key)} className={`flex flex-1 flex-col items-center py-2 text-xs ${page === item.key ? 'text-azure' : 'text-slate-500'}`}><item.icon size={18}/>{item.label}</button>)}
      <button onClick={onLogout} className="flex flex-1 flex-col items-center py-2 text-xs text-slate-500"><LogOut size={18}/>Logout</button>
    </nav>
  </div>;
}
