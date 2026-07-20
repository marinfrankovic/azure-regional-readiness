import { useEffect, useState } from 'react';
import { Check, ChevronDown, Loader2, MapPin, Play, RefreshCw, X } from 'lucide-react';
import { ApiSession, createRun, getRun, listRegions, listResourceGroups, listSubscriptions } from '../api/client';
import type { AssessmentDraft, RegionInfo, ResourceGroupInfo, RunDetail, SubscriptionInfo } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { AssessmentReport } from '../components/AssessmentReport';
import { latencyRankings, selectedSourceRegions, sortRegionsByLatency, sourceRegionLabel } from '../regionLatency';

const scenarios = ['Full migration', 'DR scenario', 'HA scenario'];
const regionGroupOrder = ['Europe', 'Americas', 'Asia Pacific', 'Middle East & Africa', 'Other'];

function regionGroup(region: RegionInfo) {
  const text = `${region.name} ${region.display_name}`.toLowerCase();
  if (/(europe|sweden|france|germany|norway|switzerland|uk|italy|poland|spain)/.test(text)) return 'Europe';
  if (/(\bus\b|united states|canada|brazil|mexico|america)/.test(text)) return 'Americas';
  if (/(asia|australia|india|japan|korea|singapore|china|indonesia|malaysia)/.test(text)) return 'Asia Pacific';
  if (/(uae|qatar|israel|africa|south africa|jio)/.test(text)) return 'Middle East & Africa';
  return 'Other';
}

export function NewAssessment({ appToken, draft, onDraftLoaded }: { appToken: string; draft?: AssessmentDraft | null; onDraftLoaded?: () => void }) {
  const [step, setStep] = useState(1);
  const [tenantId, setTenantId] = useState('');
  const [subscriptionId, setSubscriptionId] = useState('');
  const [subscriptions, setSubscriptions] = useState<SubscriptionInfo[]>([]);
  const [resourceGroups, setResourceGroups] = useState<ResourceGroupInfo[]>([]);
  const [regions, setRegions] = useState<RegionInfo[]>([]);
  const [selectedGroups, setSelectedGroups] = useState<string[]>([]);
  const [selectedRegions, setSelectedRegions] = useState<string[]>(['westeurope', 'northeurope', 'francecentral']);
  const [selectedScenarios, setSelectedScenarios] = useState<string[]>(['Full migration']);
  const [recommendBestRegion, setRecommendBestRegion] = useState(true);
  const [run, setRun] = useState<RunDetail | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [draftMessage, setDraftMessage] = useState('');

  const session: ApiSession = { appToken };

  async function connect() {
    setBusy(true); setError('');
    try {
      const subs = await listSubscriptions({ appToken });
      setSubscriptions(subs.subscriptions);
      if (subscriptionId) {
        await loadSubscription(subscriptionId);
      }
      setStep(2);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Azure sign-in failed');
    } finally { setBusy(false); }
  }

  async function loadSubscription(id: string) {
    setSubscriptionId(id);
    const [groups, regionResponse] = await Promise.all([
      listResourceGroups({ appToken }, id),
      listRegions({ appToken }, id)
    ]);
    setResourceGroups(groups.resourceGroups);
    setRegions(regionResponse.regions);
  }

  function toggle(value: string, current: string[], setter: (values: string[]) => void) {
    setter(current.includes(value) ? current.filter(item => item !== value) : [...current, value]);
  }

  async function startRun() {
    setBusy(true); setError('');
    try {
      const created = await createRun(session, {
        run_name: `Readiness ${new Date().toLocaleString()}`,
        tenant_id: tenantId,
        subscription_id: subscriptionId,
        resource_groups: selectedGroups,
        target_regions: selectedRegions,
        scenarios: selectedScenarios,
        recommend_best_region: recommendBestRegion,
        candidate_regions: regions.map(region => region.name)
      });
      setRun(created);
      setStep(6);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not start run');
    } finally { setBusy(false); }
  }

  useEffect(() => {
    if (!draft) return;
    setTenantId(draft.tenant_id);
    setSubscriptionId(draft.subscription_id);
    setSelectedGroups(draft.resource_groups);
    setSelectedRegions(draft.target_regions);
    setSelectedScenarios(draft.scenarios.length ? draft.scenarios : ['Full migration']);
    setRecommendBestRegion(draft.recommend_best_region ?? true);
    setRun(null);
    setStep(1);
    setError('');
    setDraftMessage('Loaded settings from the saved assessment. Connect to refresh resource groups and regions, then adjust the scope and run again.');
    onDraftLoaded?.();
  }, [draft?.sourceRunId]);

  useEffect(() => {
    if (!run || ['completed', 'failed', 'cancelled'].includes(run.status)) return;
    const timer = window.setInterval(async () => {
      const updated = await getRun(session, run.id);
      setRun(updated);
    }, 2500);
    return () => window.clearInterval(timer);
  }, [run?.id, run?.status]);

  return <div className="space-y-5 pb-20">
    <div>
      <h1 className="text-2xl font-semibold text-ink">New assessment</h1>
      <p className="mt-1 max-w-3xl text-sm text-slate-600">Connect with the app managed identity, choose scope and target regions, then run a persisted readiness assessment.</p>
    </div>
    {error && <div className="rounded-md border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}
    {draftMessage && <div className="rounded-md border border-blue-100 bg-blue-50 px-4 py-3 text-sm text-slate-700">{draftMessage}</div>}
    <div className="rounded-lg border border-line bg-white p-5 shadow-sm">
      <div className="mb-5 grid gap-2 sm:grid-cols-6">{[1,2,3,4,5,6].map(item => <div key={item} className={`h-2 rounded ${item <= step ? 'bg-azure' : 'bg-slate-200'}`} />)}</div>
      {step === 1 && <section className="space-y-4">
        <h2 className="text-lg font-semibold">Tenant and subscription</h2>
        <input placeholder="Tenant ID" value={tenantId} onChange={e => setTenantId(e.target.value)} className="w-full rounded-md border border-line px-3 py-2" />
        <input placeholder="Subscription ID" value={subscriptionId} onChange={e => setSubscriptionId(e.target.value)} className="w-full rounded-md border border-line px-3 py-2" />
        <button onClick={connect} disabled={!tenantId || busy} className="inline-flex items-center gap-2 rounded-md bg-azure px-4 py-2 font-medium text-white disabled:opacity-60">{busy ? <Loader2 className="animate-spin" size={18}/> : <RefreshCw size={18}/>} Connect</button>
      </section>}
      {step === 2 && <section className="space-y-4">
        <h2 className="text-lg font-semibold">Subscription selector</h2>
        <select value={subscriptionId} onChange={e => loadSubscription(e.target.value)} className="w-full rounded-md border border-line px-3 py-2">
          <option value="">Choose subscription</option>
          {subscriptions.map(sub => <option key={sub.subscription_id} value={sub.subscription_id}>{sub.display_name} ({sub.subscription_id})</option>)}
        </select>
        <button onClick={() => setStep(3)} disabled={!subscriptionId} className="rounded-md bg-azure px-4 py-2 font-medium text-white disabled:opacity-60">Continue</button>
      </section>}
      {step === 3 && <section className="space-y-4">
        <h2 className="text-lg font-semibold">Resource groups</h2>
        <div className="grid gap-2 md:grid-cols-2 xl:grid-cols-3">{resourceGroups.map(group => <label key={group.name} className="flex items-center gap-2 rounded-md border border-line p-3"><input type="checkbox" checked={selectedGroups.includes(group.name)} onChange={() => toggle(group.name, selectedGroups, setSelectedGroups)} /> <span>{group.name}</span><span className="ml-auto text-xs text-slate-500">{group.location}</span></label>)}</div>
        <button onClick={() => setStep(4)} disabled={!selectedGroups.length} className="rounded-md bg-azure px-4 py-2 font-medium text-white disabled:opacity-60">Continue</button>
      </section>}
      {step === 4 && <section className="space-y-5">
        <h2 className="text-lg font-semibold">Target regions</h2>
        <RegionPicker regions={regions} resourceGroups={resourceGroups} selectedGroups={selectedGroups} selectedRegions={selectedRegions} setSelectedRegions={setSelectedRegions} />
        <button onClick={() => setStep(5)} disabled={!selectedRegions.length} className="rounded-md bg-azure px-4 py-2 font-medium text-white disabled:opacity-60">Continue</button>
      </section>}
      {step === 5 && <section className="space-y-5">
        <h2 className="text-lg font-semibold">Scenarios and recommendation</h2>
        <div className="flex flex-wrap gap-3">{scenarios.map(item => <label key={item} className="flex items-center gap-2 rounded-md border border-line px-3 py-2"><input type="checkbox" checked={selectedScenarios.includes(item)} onChange={() => toggle(item, selectedScenarios, setSelectedScenarios)} /> {item}</label>)}</div>
        <label className="flex items-start gap-3 rounded-lg border border-line bg-slate-50 p-4 text-sm text-slate-700">
          <input className="mt-1" type="checkbox" checked={recommendBestRegion} onChange={event => setRecommendBestRegion(event.target.checked)} />
          <span><span className="block font-medium text-ink">Recommend best alternate region</span><span className="mt-1 block text-slate-600">If none of the selected regions are a strong fit, score other Azure regions and suggest the best match. Multiple scenarios are treated as OR, so a region can qualify through any selected scenario.</span></span>
        </label>
        <div className="flex flex-wrap gap-2">
          <button onClick={() => setStep(4)} className="rounded-md border border-line px-4 py-2 font-medium text-slate-700 hover:bg-slate-50">Back to regions</button>
          <button onClick={startRun} disabled={!selectedRegions.length || !selectedScenarios.length || busy} className="inline-flex items-center gap-2 rounded-md bg-azure px-4 py-2 font-medium text-white disabled:opacity-60"><Play size={18}/> Start assessment</button>
        </div>
      </section>}
      {step === 6 && run && <section className="space-y-5">
        <div className="flex flex-wrap items-center gap-3"><h2 className="text-lg font-semibold">Run progress</h2><StatusBadge status={run.status}/></div>
        <div className="rounded-md border border-line bg-cloud p-4 text-sm">{run.progress_message}</div>
        {run.status === 'completed' && <div className="space-y-4">
          <AssessmentReport run={run}/>
        </div>}
      </section>}
    </div>
  </div>;
}

function RegionPicker({ regions, resourceGroups, selectedGroups, selectedRegions, setSelectedRegions }: { regions: RegionInfo[]; resourceGroups: ResourceGroupInfo[]; selectedGroups: string[]; selectedRegions: string[]; setSelectedRegions: (regions: string[]) => void }) {
  const selected = new Set(selectedRegions);
  const sourceRegions = selectedSourceRegions(resourceGroups, selectedGroups);
  const grouped = regionGroupOrder
    .map(group => {
      const groupRegions = sortRegionsByLatency(regions.filter(region => regionGroup(region) === group), sourceRegions);
      return { group, regions: groupRegions, latency: latencyRankings(groupRegions, sourceRegions) };
    })
    .filter(item => item.regions.length > 0);

  function toggleRegion(regionName: string) {
    setSelectedRegions(selected.has(regionName) ? selectedRegions.filter(item => item !== regionName) : [...selectedRegions, regionName]);
  }

  function selectGroup(regionNames: string[]) {
    setSelectedRegions(Array.from(new Set([...selectedRegions, ...regionNames])));
  }

  function clearGroup(regionNames: string[]) {
    const groupSet = new Set(regionNames);
    setSelectedRegions(selectedRegions.filter(regionName => !groupSet.has(regionName)));
  }

  return <div className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-line bg-slate-50 p-3">
      <div className="text-sm text-slate-700"><b>{selectedRegions.length}</b> target regions selected <span className="ml-2 text-xs text-slate-500">Sorted by estimated latency from {sourceRegionLabel(sourceRegions)}.</span></div>
      <details className="relative">
        <summary className="flex cursor-pointer list-none items-center gap-2 rounded-md border border-line bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
          Multi-select regions <ChevronDown size={16} />
        </summary>
        <div className="absolute right-0 z-20 mt-2 w-[min(520px,calc(100vw-2rem))] rounded-lg border border-line bg-white p-3 shadow-lg">
          <div className="mb-3 flex items-center justify-between gap-3 text-sm">
            <span className="font-medium text-ink">Choose target regions</span>
            <button onClick={() => setSelectedRegions([])} className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-slate-600 hover:bg-slate-100"><X size={14} /> Clear all</button>
          </div>
          <div className="max-h-80 space-y-3 overflow-auto pr-1">
            {grouped.map(item => <div key={item.group}>
              <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">{item.group}</div>
              <div className="grid gap-1 sm:grid-cols-2">
                {item.regions.map(region => {
                  const latency = item.latency.get(region.name);
                  return <label key={region.name} className="flex items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-slate-50">
                  <input type="checkbox" checked={selected.has(region.name)} onChange={() => toggleRegion(region.name)} />
                  <span>{region.display_name}</span>
                  {latency?.estimatedMs && <span className="ml-auto text-xs text-slate-500">~{latency.estimatedMs} ms</span>}
                </label>;
                })}
              </div>
            </div>)}
          </div>
        </div>
      </details>
    </div>
    <div className="grid gap-3 lg:grid-cols-2">
      {grouped.map(item => {
        const regionNames = item.regions.map(region => region.name);
        const selectedCount = regionNames.filter(regionName => selected.has(regionName)).length;
        return <details key={item.group} className="rounded-lg border border-line bg-white">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-3 p-4">
            <div>
              <h3 className="font-semibold text-ink">{item.group}</h3>
              <p className="text-xs text-slate-500">{selectedCount} of {item.regions.length} selected</p>
            </div>
            <ChevronDown size={18} className="text-slate-500" />
          </summary>
          <div className="border-t border-line p-4 pt-3">
            <div className="mb-3 flex gap-2 text-xs">
              <button onClick={() => selectGroup(regionNames)} className="rounded-md border border-line px-2 py-1 hover:bg-slate-50">Select all</button>
              <button onClick={() => clearGroup(regionNames)} className="rounded-md border border-line px-2 py-1 hover:bg-slate-50">Clear</button>
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
            {item.regions.map(region => {
              const isSelected = selected.has(region.name);
              const latency = item.latency.get(region.name);
              return <button key={region.name} onClick={() => toggleRegion(region.name)} className={`flex min-h-16 items-start gap-2 rounded-md border p-3 text-left text-sm transition ${isSelected ? 'border-azure bg-blue-50 text-ink ring-1 ring-azure' : 'border-line hover:border-azure hover:bg-slate-50'}`}>
                <MapPin size={16} className={isSelected ? 'mt-0.5 text-azure' : 'mt-0.5 text-slate-400'} />
                <span className="min-w-0 flex-1"><span className="block font-medium">{region.display_name}</span><span className="block truncate text-xs text-slate-500">{region.name}</span>{latency?.estimatedMs && <span className="mt-1 flex flex-wrap items-center gap-1 text-xs"><span className={`rounded px-1.5 py-0.5 ${latency.rank === 1 ? 'bg-emerald-50 text-emerald-700' : latency.rankLabel === 'Slowest in group' ? 'bg-rose-50 text-rose-700' : 'bg-slate-100 text-slate-600'}`}>{latency.rankLabel}</span><span className="text-slate-500">~{latency.estimatedMs} ms</span></span>}</span>
                {isSelected && <Check size={16} className="text-azure" />}
              </button>;
            })}
            </div>
          </div>
        </details>;
      })}
    </div>
  </div>;
}
