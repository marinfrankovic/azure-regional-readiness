import { useEffect, useMemo, useState } from 'react';
import { Download, Search, Trash2 } from 'lucide-react';
import { ApiSession, deleteRun, exportUrl, getRun, listRuns } from '../api/client';
import type { RunDetail, RunSummary } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { AssessmentReport } from '../components/AssessmentReport';

export function RunsPage({ appToken }: { appToken: string }) {
  const session: ApiSession = { appToken };
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [selected, setSelected] = useState<RunDetail | null>(null);
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [scenario, setScenario] = useState('all');
  const [sort, setSort] = useState('created');

  async function refresh() { setRuns((await listRuns(session)).runs); }
  useEffect(() => { refresh(); }, []);

  const filtered = useMemo(() => runs.filter(run => {
    const haystack = [run.run_name, run.tenant_id, run.subscription_id, ...run.selected_resource_groups, ...run.selected_regions, ...run.selected_scenarios].join(' ').toLowerCase();
    return haystack.includes(query.toLowerCase()) && (status === 'all' || run.status === status) && (scenario === 'all' || run.selected_scenarios.includes(scenario));
  }).sort((a, b) => sort === 'created' ? b.created_at.localeCompare(a.created_at) : a.run_name.localeCompare(b.run_name)), [runs, query, status, scenario, sort]);

  async function open(id: string) { setSelected(await getRun(session, id)); }
  async function remove(id: string) {
    if (!confirm('Delete this run and all saved inventory, findings, summaries, and report metadata?')) return;
    await deleteRun(session, id);
    setSelected(null);
    await refresh();
  }

  return <div className="grid gap-5 pb-20 xl:grid-cols-[440px_1fr]">
    <section className="space-y-4">
      <div><h1 className="text-2xl font-semibold text-ink">Runs</h1><p className="mt-1 text-sm text-slate-600">Search, filter, open, export, and delete persisted assessment runs.</p></div>
      <div className="rounded-lg border border-line bg-white p-4 shadow-sm">
        <div className="mb-3 flex items-center gap-2 rounded-md border border-line px-3 py-2"><Search size={17}/><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search runs" className="w-full outline-none" /></div>
        <div className="grid grid-cols-3 gap-2 text-sm">
          <select value={status} onChange={e => setStatus(e.target.value)} className="rounded-md border border-line px-2 py-2"><option value="all">All status</option><option>queued</option><option>running</option><option>completed</option><option>failed</option></select>
          <select value={scenario} onChange={e => setScenario(e.target.value)} className="rounded-md border border-line px-2 py-2"><option value="all">All scenarios</option><option>Full migration</option><option>DR scenario</option><option>HA scenario</option></select>
          <select value={sort} onChange={e => setSort(e.target.value)} className="rounded-md border border-line px-2 py-2"><option value="created">Newest</option><option value="name">Name</option></select>
        </div>
      </div>
      <div className="space-y-2">{filtered.map(run => <button key={run.id} onClick={() => open(run.id)} className="w-full rounded-lg border border-line bg-white p-4 text-left shadow-sm hover:border-azure">
        <div className="flex items-center justify-between gap-3"><div className="font-medium">{run.run_name}</div><StatusBadge status={run.status}/></div>
        <div className="mt-2 text-xs text-slate-500">{new Date(run.created_at).toLocaleString()}</div>
        <div className="mt-2 text-sm text-slate-600">{run.selected_resource_groups.join(', ')} to {run.selected_regions.join(', ')}</div>
        <div className="mt-3 grid grid-cols-3 gap-2 text-xs"><span>Blockers {run.blockers_count}</span><span>Warnings {run.warnings_count}</span><span>Manual {run.manual_validation_count}</span></div>
      </button>)}</div>
    </section>
    <section>{selected ? <RunDetails run={selected} onDelete={() => remove(selected.id)} /> : <div className="rounded-lg border border-dashed border-line bg-white p-8 text-center text-slate-500">Select a run to view its saved assessment.</div>}</section>
  </div>;
}

function RunDetails({ run, onDelete }: { run: RunDetail; onDelete: () => void }) {
  return <div className="space-y-5">
    <div className="rounded-lg border border-line bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-4"><div><h2 className="text-xl font-semibold">{run.run_name}</h2><p className="mt-1 text-sm text-slate-500">{run.subscription_id}</p></div><StatusBadge status={run.status}/></div>
      <div className="mt-5 flex flex-wrap gap-2"><a className="inline-flex items-center gap-2 rounded-md border border-line px-3 py-2 text-sm" href={exportUrl(run.id, 'csv', sessionStorage.getItem('appToken') || '')}><Download size={16}/> CSV</a><a className="inline-flex items-center gap-2 rounded-md border border-line px-3 py-2 text-sm" href={exportUrl(run.id, 'json', sessionStorage.getItem('appToken') || '')}><Download size={16}/> JSON</a><a className="inline-flex items-center gap-2 rounded-md border border-line px-3 py-2 text-sm" href={exportUrl(run.id, 'markdown', sessionStorage.getItem('appToken') || '')}><Download size={16}/> Markdown</a><button onClick={onDelete} className="inline-flex items-center gap-2 rounded-md border border-rose-200 px-3 py-2 text-sm text-rose-700"><Trash2 size={16}/> Delete</button></div>
    </div>
    <AssessmentReport run={run} />
  </div>;
}
