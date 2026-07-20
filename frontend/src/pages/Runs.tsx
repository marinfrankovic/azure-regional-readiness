import { useEffect, useMemo, useState } from 'react';
import { Download, Play, Search, Trash2 } from 'lucide-react';
import { ApiSession, deleteRun, exportUrl, getRun, listRuns } from '../api/client';
import type { AssessmentDraft, RunDetail, RunSummary } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { AssessmentReport } from '../components/AssessmentReport';

export function Runs({ appToken, onEditRun }: { appToken: string; onEditRun: (draft: AssessmentDraft) => void }) {
  const session: ApiSession = { appToken };
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [selected, setSelected] = useState<RunDetail | null>(null);
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [scenario, setScenario] = useState('all');
  const [region, setRegion] = useState('');
  const [error, setError] = useState('');

  async function load() {
    try { setRuns((await listRuns(session)).runs); } catch (err) { setError(err instanceof Error ? err.message : 'Failed to load runs'); }
  }
  useEffect(() => { void load(); }, []);

  const filtered = useMemo(() => runs.filter(run => {
    const haystack = [run.run_name, run.tenant_id, run.subscription_id, ...run.selected_resource_groups, ...run.selected_regions, ...run.selected_scenarios].join(' ').toLowerCase();
    return haystack.includes(query.toLowerCase()) && (status === 'all' || run.status === status) && (scenario === 'all' || run.selected_scenarios.includes(scenario)) && (!region || run.selected_regions.includes(region));
  }).sort((a, b) => b.created_at.localeCompare(a.created_at)), [runs, query, status, scenario, region]);

  async function remove(run: RunSummary) {
    if (!window.confirm(`Delete run ${run.run_name}? This removes saved inventory, findings, summaries, and report metadata.`)) return;
    await deleteRun(session, run.id);
    setSelected(null);
    await load();
  }

  async function open(run: RunSummary) { setSelected(await getRun(session, run.id)); }

  return <div className="grid gap-6 pb-16 xl:grid-cols-[420px_minmax(0,1fr)]">
    <section className="space-y-4">
      <header><h1 className="text-2xl font-semibold text-ink">Runs</h1><p className="mt-1 text-sm text-slate-600">Search, filter, sort, reopen, export, and delete persisted assessments.</p></header>
      {error && <div className="rounded-md border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}
      <div className="rounded-lg border border-line bg-white p-4">
        <div className="grid gap-3 md:grid-cols-4">
          <label className="relative md:col-span-2"><Search className="absolute left-3 top-3 text-slate-400" size={17}/><input className="w-full rounded-md border border-line py-2 pl-9 pr-3" value={query} onChange={e => setQuery(e.target.value)} placeholder="Search runs" /></label>
          <select className="rounded-md border border-line px-3 py-2" value={status} onChange={e => setStatus(e.target.value)}><option value="all">All statuses</option><option>queued</option><option>running</option><option>completed</option><option>failed</option><option>cancelled</option></select>
          <select className="rounded-md border border-line px-3 py-2" value={scenario} onChange={e => setScenario(e.target.value)}><option value="all">All scenarios</option><option>Full migration</option><option>DR scenario</option><option>HA scenario</option></select>
          <input className="rounded-md border border-line px-3 py-2 md:col-span-4" value={region} onChange={e => setRegion(e.target.value)} placeholder="Filter by region, for example swedencentral" />
        </div>
      </div>
      <div className="space-y-2">
        {filtered.map(run => <article key={run.id} className={`rounded-lg border bg-white p-4 shadow-sm ${selected?.id === run.id ? 'border-azure ring-1 ring-azure' : 'border-line'}`}>
          <div className="flex items-start justify-between gap-3">
            <button className="min-w-0 text-left" onClick={() => open(run)}>
              <div className="truncate font-medium text-azure">{run.run_name}</div>
              <div className="mt-1 text-xs text-slate-500">{new Date(run.created_at).toLocaleString()}</div>
            </button>
            <div className="flex shrink-0 items-center gap-2"><StatusBadge status={run.status}/><button title="Delete run" onClick={() => remove(run)} className="rounded-md p-2 text-rose-600 hover:bg-rose-50"><Trash2 size={17}/></button></div>
          </div>
          <button className="mt-3 w-full text-left text-sm text-slate-700" onClick={() => open(run)}>
            <div className="truncate">{run.selected_resource_groups.join(', ')}</div>
            <div className="mt-1 truncate text-xs text-slate-500">{run.selected_regions.join(', ')}</div>
          </button>
          <div className="mt-3 grid grid-cols-3 gap-2 text-center text-xs text-slate-600">
            <div className="rounded-md bg-rose-50 px-2 py-2"><b className="text-rose-700">{run.blockers_count}</b><br/>Blockers</div>
            <div className="rounded-md bg-slate-50 px-2 py-2"><b>{run.warnings_count}</b><br/>Warnings</div>
            <div className="rounded-md bg-amber-50 px-2 py-2"><b className="text-amber-800">{run.manual_validation_count}</b><br/>Manual</div>
          </div>
        </article>)}
      </div>
    </section>
    <RunDetails run={selected} onEditRun={onEditRun} />
  </div>;
}

function RunDetails({ run, onEditRun }: { run: RunDetail | null; onEditRun: (draft: AssessmentDraft) => void }) {
  if (!run) return <section className="rounded-lg border border-dashed border-line bg-white p-8 text-center text-sm text-slate-600">Open a run to view the saved assessment in this workspace.</section>;
  const recommendationEnabled = Boolean(run.report_metadata.recommend_best_region);
  return <section className="space-y-4">
    <div className="rounded-lg border border-line bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-4"><div><h2 className="text-xl font-semibold text-ink">{run.run_name}</h2><p className="mt-1 text-sm text-slate-500">{run.subscription_id}</p></div><StatusBadge status={run.status}/></div>
      <div className="mt-4 flex flex-wrap gap-2"><button className="inline-flex items-center gap-1 rounded-md bg-azure px-3 py-2 text-sm font-medium text-white" onClick={() => onEditRun({ sourceRunId: run.id, tenant_id: run.tenant_id, subscription_id: run.subscription_id, resource_groups: run.selected_resource_groups, target_regions: run.selected_regions, scenarios: run.selected_scenarios, recommend_best_region: recommendationEnabled })}><Play size={16}/>Edit and rerun</button><a className="inline-flex items-center gap-1 rounded-md border border-line px-3 py-2 text-sm" href={exportUrl(run.id, 'csv', sessionStorage.getItem('appToken') || '')}><Download size={16}/>CSV</a><a className="inline-flex items-center gap-1 rounded-md border border-line px-3 py-2 text-sm" href={exportUrl(run.id, 'json', sessionStorage.getItem('appToken') || '')}><Download size={16}/>JSON</a><a className="inline-flex items-center gap-1 rounded-md border border-line px-3 py-2 text-sm" href={exportUrl(run.id, 'markdown', sessionStorage.getItem('appToken') || '')}><Download size={16}/>Markdown</a></div>
    </div>
    <AssessmentReport run={run} />
  </section>;
}
