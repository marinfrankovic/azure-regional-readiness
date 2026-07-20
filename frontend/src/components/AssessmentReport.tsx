import { useMemo, useState } from 'react';
import { ArrowDown, ArrowUp, ArrowUpDown, ChevronLeft, ChevronRight, Filter, Info, Lightbulb, Search, ServerCog, X } from 'lucide-react';
import type { RunDetail } from '../types';
import { StatusBadge } from './StatusBadge';

type SortDirection = 'asc' | 'desc';

interface SortState {
  key: string;
  direction: SortDirection;
}

const regionColumns = ['Region', 'VM SKU available', 'Quota available', 'AZ support', 'DR suitability'];
const findingColumns = [
  { key: 'resource_name', label: 'Resource' },
  { key: 'resource_type', label: 'Type' },
  { key: 'resource_group', label: 'Group' },
  { key: 'region', label: 'Region' },
  { key: 'scenario', label: 'Scenario' },
  { key: 'status', label: 'Status' },
  { key: 'recommendation', label: 'Recommendation' },
  { key: 'sku', label: 'SKU' },
  { key: 'recommended_sku', label: 'Recommended SKU' },
  { key: 'vm_match_type', label: 'VM match' },
  { key: 'vm_vcpus', label: 'vCPU' },
  { key: 'vm_memory_gb', label: 'Memory GB' },
  { key: 'vm_alternative_reasons', label: 'Alternative rationale' },
  { key: 'fleet_readiness', label: 'Fleet readiness' },
  { key: 'fleet_strategy', label: 'Fleet strategy' },
  { key: 'fleet_candidate_sizes', label: 'Fleet VM sizes' },
  { key: 'fleet_quota_risk', label: 'Fleet quota risk' },
  { key: 'fleet_zone_risk', label: 'Fleet zone risk' },
  { key: 'region_support', label: 'Region support' },
  { key: 'sku_available', label: 'SKU' },
  { key: 'quota_available', label: 'Quota' },
  { key: 'az_support', label: 'AZ' }
];

function value(row: Record<string, string>, key: string) {
  return row[key] || '';
}

function compareRows(left: Record<string, string>, right: Record<string, string>, sort: SortState) {
  const leftValue = value(left, sort.key).toLowerCase();
  const rightValue = value(right, sort.key).toLowerCase();
  const leftNumber = Number(leftValue);
  const rightNumber = Number(rightValue);
  const result = Number.isFinite(leftNumber) && Number.isFinite(rightNumber)
    ? leftNumber - rightNumber
    : leftValue.localeCompare(rightValue);
  return sort.direction === 'asc' ? result : -result;
}

function nextSort(current: SortState, key: string): SortState {
  if (current.key !== key) return { key, direction: 'asc' };
  return { key, direction: current.direction === 'asc' ? 'desc' : 'asc' };
}

function SortIcon({ sort, column }: { sort: SortState; column: string }) {
  if (sort.key !== column) return <ArrowUpDown size={14} className="text-slate-400" />;
  return sort.direction === 'asc' ? <ArrowUp size={14} /> : <ArrowDown size={14} />;
}

function uniqueValues(rows: Record<string, string>[], key: string) {
  return Array.from(new Set(rows.map(row => value(row, key)).filter(Boolean))).sort((a, b) => a.localeCompare(b));
}

function statusTone(status: string) {
  const normalized = status.toLowerCase();
  if (normalized.includes('good')) return 'border-emerald-200 bg-emerald-50 text-emerald-700';
  if (normalized.includes('not') || normalized.includes('block') || normalized.includes('restricted')) return 'border-rose-200 bg-rose-50 text-rose-700';
  if (normalized.includes('manual') || normalized.includes('partial') || normalized.includes('quota')) return 'border-amber-200 bg-amber-50 text-amber-800';
  return 'border-slate-200 bg-slate-50 text-slate-700';
}

function Metric({ label, value, tone = 'default' }: { label: string; value: number | string; tone?: 'default' | 'risk' | 'warn' }) {
  const classes = tone === 'risk'
    ? 'border-rose-200 bg-rose-50 text-rose-900'
    : tone === 'warn'
      ? 'border-amber-200 bg-amber-50 text-amber-900'
      : 'border-line bg-white text-ink';
  return <div className={`rounded-md border p-4 ${classes}`}>
    <div className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</div>
    <div className="mt-1 text-2xl font-semibold">{value}</div>
  </div>;
}

export function AssessmentReport({ run, dense = false }: { run: RunDetail; dense?: boolean }) {
  const alternate = run.report_metadata.alternate_region_recommendation;
  const [selectedRegions, setSelectedRegions] = useState<string[]>([]);

  function toggleRegionFilter(region: string) {
    setSelectedRegions(current => current.includes(region) ? current.filter(item => item !== region) : [...current, region]);
  }

  return <div className="space-y-4">
    <div className="grid gap-3 md:grid-cols-4">
      <Metric label="Resources" value={run.source_inventory.count ?? 0} />
      <Metric label="Blockers" value={run.blockers_count} tone={run.blockers_count > 0 ? 'risk' : 'default'} />
      <Metric label="Warnings" value={run.warnings_count} tone={run.warnings_count > 0 ? 'warn' : 'default'} />
      <Metric label="Manual validations" value={run.manual_validation_count} tone={run.manual_validation_count > 0 ? 'warn' : 'default'} />
    </div>
    <ReportLegend />
    {alternate && <AlternateRegionPanel recommendation={alternate} />}
    {run.report_metadata.compute_fleet_advisory && <ComputeFleetAdvisoryPanel advisory={run.report_metadata.compute_fleet_advisory} />}
    <RegionSummaryTable rows={run.region_summary} selectedRegions={selectedRegions} onToggleRegion={toggleRegionFilter} onClearRegions={() => setSelectedRegions([])} />
    <FindingsExplorer rows={run.findings} dense={dense} selectedRegions={selectedRegions} setSelectedRegions={setSelectedRegions} />
    {(run.errors.length > 0 || run.warnings.length > 0) && <div className="rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
      {[...run.errors, ...run.warnings].map((item, index) => <div key={index}>{item}</div>)}
    </div>}
  </div>;
}

function ReportLegend() {
  return <section className="rounded-lg border border-blue-100 bg-blue-50 p-4 text-sm text-slate-700">
    <div className="mb-2 flex items-center gap-2 font-semibold text-ink"><Info size={16} className="text-azure" /> How to read these values</div>
    <div className="grid gap-3 md:grid-cols-3">
      <div><b>Quota</b><p className="mt-1 text-slate-600">Whether the subscription appears to have enough regional quota for the needed VM family. `0` quota issues means no quota blockers were found in that candidate region.</p></div>
      <div><b>Zones</b><p className="mt-1 text-slate-600">Availability Zone support for HA. `0` zone issues means no zone-related blocker was found for the best scenario match in that region.</p></div>
      <div><b>Manual</b><p className="mt-1 text-slate-600">Checks that Azure APIs cannot fully prove. `0` manual validations means the assessment did not find any inconclusive items for that region.</p></div>
    </div>
  </section>;
}

export function RegionSummaryTable({ rows, selectedRegions, onToggleRegion, onClearRegions }: { rows: Record<string, string>[]; selectedRegions: string[]; onToggleRegion: (region: string) => void; onClearRegions: () => void }) {
  const [sort, setSort] = useState<SortState>({ key: 'Region', direction: 'asc' });
  const sortedRows = useMemo(() => [...rows].sort((left, right) => compareRows(left, right, sort)), [rows, sort]);

  return <section className="rounded-lg border border-line bg-white shadow-sm">
    <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-3">
      <div>
        <h3 className="font-semibold text-ink">Region summary</h3>
        <p className="text-xs text-slate-500">Sortable readiness view for each target region. Select regions here to filter findings.</p>
      </div>
      {selectedRegions.length > 0 && <button onClick={onClearRegions} className="inline-flex items-center gap-1 rounded-md border border-line px-3 py-2 text-sm hover:bg-slate-50"><X size={15} /> Clear region selection</button>}
    </div>
    <div className="table-scroll">
      <table className="w-full min-w-[760px] text-left text-sm">
        <thead className="sticky top-0 bg-slate-50 text-slate-600">
          <tr>{regionColumns.map(column => <th key={column} className="border-b border-line px-3 py-2 font-medium">
            <button className="inline-flex items-center gap-1" onClick={() => setSort(nextSort(sort, column))}>{column}<SortIcon sort={sort} column={column} /></button>
          </th>)}</tr>
        </thead>
        <tbody>{sortedRows.map((row, index) => {
          const region = value(row, 'Region');
          const isSelected = selectedRegions.includes(region);
          return <tr key={index} className={`border-t border-line hover:bg-slate-50 ${isSelected ? 'bg-blue-50' : ''}`}>
            {regionColumns.map(column => <td key={column} className="px-3 py-2 align-top">
              {column === 'Region' ? <button onClick={() => onToggleRegion(region)} className={`rounded-md px-2 py-1 text-left font-medium ${isSelected ? 'bg-azure text-white' : 'text-azure hover:bg-blue-50'}`}>{region}</button> : column === 'DR suitability' ? <span className={`inline-flex rounded-md border px-2 py-1 text-xs font-medium ${statusTone(value(row, column))}`}>{value(row, column)}</span> : value(row, column)}
            </td>)}
          </tr>;
        })}</tbody>
      </table>
    </div>
  </section>;
}

export function FindingsExplorer({ rows, dense = false, selectedRegions, setSelectedRegions }: { rows: Record<string, string>[]; dense?: boolean; selectedRegions: string[]; setSelectedRegions: (regions: string[]) => void }) {
  const [query, setQuery] = useState('');
  const [scenario, setScenario] = useState('all');
  const [status, setStatus] = useState('all');
  const [resourceType, setResourceType] = useState('all');
  const [sort, setSort] = useState<SortState>({ key: 'status', direction: 'asc' });
  const [page, setPage] = useState(1);
  const pageSize = dense ? 8 : 15;

  const regions = useMemo(() => uniqueValues(rows, 'region'), [rows]);
  const scenarios = useMemo(() => uniqueValues(rows, 'scenario'), [rows]);
  const statuses = useMemo(() => uniqueValues(rows, 'status'), [rows]);
  const resourceTypes = useMemo(() => uniqueValues(rows, 'resource_type'), [rows]);

  const filteredRows = useMemo(() => {
    const normalizedQuery = query.trim().toLowerCase();
    return rows
      .filter(row => !normalizedQuery || Object.values(row).join(' ').toLowerCase().includes(normalizedQuery))
      .filter(row => selectedRegions.length === 0 || selectedRegions.includes(value(row, 'region')))
      .filter(row => scenario === 'all' || value(row, 'scenario') === scenario)
      .filter(row => status === 'all' || value(row, 'status') === status)
      .filter(row => resourceType === 'all' || value(row, 'resource_type') === resourceType)
      .sort((left, right) => compareRows(left, right, sort));
  }, [rows, query, selectedRegions, scenario, status, resourceType, sort]);

  const pageCount = Math.max(1, Math.ceil(filteredRows.length / pageSize));
  const currentPage = Math.min(page, pageCount);
  const visibleRows = filteredRows.slice((currentPage - 1) * pageSize, currentPage * pageSize);
  const filtersActive = Boolean(query || selectedRegions.length > 0 || scenario !== 'all' || status !== 'all' || resourceType !== 'all');

  function clearFilters() {
    setQuery('');
    setSelectedRegions([]);
    setScenario('all');
    setStatus('all');
    setResourceType('all');
    setPage(1);
  }

  function updateFilter(setter: (value: string) => void, next: string) {
    setter(next);
    setPage(1);
  }

  return <section className="rounded-lg border border-line bg-white shadow-sm">
    <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line px-4 py-3">
      <div>
        <h3 className="font-semibold text-ink">Findings</h3>
        <p className="text-xs text-slate-500">{filteredRows.length} of {rows.length} findings shown</p>
      </div>
      {filtersActive && <button onClick={clearFilters} className="inline-flex items-center gap-1 rounded-md border border-line px-3 py-2 text-sm hover:bg-slate-50"><X size={15} /> Clear filters</button>}
    </div>
    <div className="grid gap-3 border-b border-line p-4 lg:grid-cols-[minmax(220px,2fr)_repeat(4,minmax(150px,1fr))]">
      <label className="relative">
        <Search className="absolute left-3 top-3 text-slate-400" size={16} />
        <input className="w-full rounded-md border border-line py-2 pl-9 pr-3 text-sm" value={query} onChange={event => updateFilter(setQuery, event.target.value)} placeholder="Search resources, groups, recommendations" />
      </label>
      <RegionFilterSelect selectedRegions={selectedRegions} options={regions} onToggle={(next) => { setSelectedRegions(selectedRegions.includes(next) ? selectedRegions.filter(item => item !== next) : [...selectedRegions, next]); setPage(1); }} onClear={() => { setSelectedRegions([]); setPage(1); }} />
      <FilterSelect label="Scenario" value={scenario} options={scenarios} onChange={next => updateFilter(setScenario, next)} />
      <FilterSelect label="Status" value={status} options={statuses} onChange={next => updateFilter(setStatus, next)} />
      <FilterSelect label="Type" value={resourceType} options={resourceTypes} onChange={next => updateFilter(setResourceType, next)} />
    </div>
    <div className="table-scroll max-h-[620px]">
      <table className="w-full min-w-[1180px] text-left text-sm">
        <thead className="sticky top-0 z-10 bg-slate-50 text-slate-600 shadow-sm">
          <tr>{findingColumns.map(column => <th key={column.key} className="border-b border-line px-3 py-2 font-medium">
            <button className="inline-flex items-center gap-1" onClick={() => setSort(nextSort(sort, column.key))}>{column.label}<SortIcon sort={sort} column={column.key} /></button>
          </th>)}</tr>
        </thead>
        <tbody>{visibleRows.map((row, index) => <tr key={`${value(row, 'resource_name')}-${value(row, 'region')}-${value(row, 'scenario')}-${index}`} className="border-t border-line hover:bg-slate-50">
          {findingColumns.map(column => <td key={column.key} className={`px-3 py-2 align-top ${column.key === 'recommendation' ? 'max-w-[360px]' : ''}`}>
            {column.key === 'status' ? <StatusBadge status={value(row, column.key)} /> : <span className={column.key === 'recommendation' ? 'leading-5 text-slate-700' : ''}>{value(row, column.key) || '—'}</span>}
          </td>)}
        </tr>)}</tbody>
      </table>
      {visibleRows.length === 0 && <div className="p-8 text-center text-sm text-slate-500">No findings match the current filters.</div>}
    </div>
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line px-4 py-3 text-sm text-slate-600">
      <span>Page {currentPage} of {pageCount}</span>
      <div className="flex items-center gap-2">
        <button className="inline-flex items-center gap-1 rounded-md border border-line px-3 py-2 disabled:opacity-50" disabled={currentPage === 1} onClick={() => setPage(currentPage - 1)}><ChevronLeft size={15} /> Previous</button>
        <button className="inline-flex items-center gap-1 rounded-md border border-line px-3 py-2 disabled:opacity-50" disabled={currentPage === pageCount} onClick={() => setPage(currentPage + 1)}>Next <ChevronRight size={15} /></button>
      </div>
    </div>
  </section>;
}

function FilterSelect({ label, value: selected, options, onChange }: { label: string; value: string; options: string[]; onChange: (value: string) => void }) {
  return <label className="relative">
    <Filter className="absolute left-3 top-3 text-slate-400" size={15} />
    <select aria-label={label} className="w-full rounded-md border border-line py-2 pl-9 pr-3 text-sm" value={selected} onChange={event => onChange(event.target.value)}>
      <option value="all">All {label.toLowerCase()}</option>
      {options.map(option => <option key={option} value={option}>{option}</option>)}
    </select>
  </label>;
}

function RegionFilterSelect({ selectedRegions, options, onToggle, onClear }: { selectedRegions: string[]; options: string[]; onToggle: (value: string) => void; onClear: () => void }) {
  return <label className="relative">
    <Filter className="absolute left-3 top-3 text-slate-400" size={15} />
    <select aria-label="Region" className="w-full rounded-md border border-line py-2 pl-9 pr-3 text-sm" value="" onChange={event => { if (event.target.value === '__clear') onClear(); else if (event.target.value) onToggle(event.target.value); }}>
      <option value="">{selectedRegions.length ? `${selectedRegions.length} regions selected` : 'All regions'}</option>
      {selectedRegions.length > 0 && <option value="__clear">Clear selected regions</option>}
      {options.map(option => <option key={option} value={option}>{selectedRegions.includes(option) ? 'Selected: ' : ''}{option}</option>)}
    </select>
  </label>;
}

function AlternateRegionPanel({ recommendation }: { recommendation: NonNullable<RunDetail['report_metadata']['alternate_region_recommendation']> }) {
  const scenarioRecommendations = recommendation.scenario_recommendations || [];
  return <section className="rounded-lg border border-amber-200 bg-amber-50 p-4 shadow-sm">
    <div className="flex flex-wrap items-start justify-between gap-4">
      <div className="flex gap-3">
        <div className="mt-1 flex h-9 w-9 items-center justify-center rounded-md bg-white text-amber-700"><Lightbulb size={19} /></div>
        <div>
          <h3 className="font-semibold text-amber-950">Recommended alternate region: {recommendation.recommended_region}</h3>
          <p className="mt-1 text-sm text-amber-900">{recommendation.recommended_region_reason}</p>
          {recommendation.recommended_region_scenarios.length > 0 && <p className="mt-2 text-xs text-amber-800">Matched through {recommendation.recommended_region_scenarios.join(' or ')}.</p>}
        </div>
      </div>
    </div>
    <RecommendationRankingTable recommendation={recommendation} title="Overall recommendation" />
    {scenarioRecommendations.length > 1 && <div className="mt-4 space-y-4">
      {scenarioRecommendations.map(item => <RecommendationRankingTable key={item.scenario || item.recommended_region} recommendation={item} title={`Recommended alternate region - ${item.scenario || 'Scenario'}`} />)}
    </div>}
  </section>;
}

function RecommendationRankingTable({ recommendation, title }: { recommendation: NonNullable<RunDetail['report_metadata']['alternate_region_recommendation']>; title: string }) {
  if (!recommendation.rankings.length) return null;
  return <div className="mt-4 table-scroll rounded-md border border-amber-200 bg-white">
      <div className="border-b border-amber-100 bg-white px-3 py-2 text-sm font-semibold text-amber-950">{title}</div>
      <table className="w-full min-w-[760px] text-left text-sm">
        <thead className="bg-amber-50 text-amber-950"><tr>{['Region','Score','Good candidates','Blockers','Quota issues','Zone issues','Manual validations','Fit'].map(header => <th key={header} className="px-3 py-2 font-medium">{header}</th>)}</tr></thead>
        <tbody>{recommendation.rankings.slice(0, 5).map(item => <tr key={item.region} className="border-t border-amber-100">
          <td className="px-3 py-2 font-medium">{item.region}</td>
          <td className="px-3 py-2">{item.score}</td>
          <td className="px-3 py-2">{item.good_candidates}</td>
          <td className="px-3 py-2">{item.blockers}</td>
          <td className="px-3 py-2">{item.quota_issues}</td>
          <td className="px-3 py-2">{item.zone_issues}</td>
          <td className="px-3 py-2">{item.manual_validations}</td>
          <td className="px-3 py-2">{item.strong_fit ? 'Strong fit' : 'Best effort'}</td>
        </tr>)}</tbody>
      </table>
    </div>;
}

function ComputeFleetAdvisoryPanel({ advisory }: { advisory: NonNullable<RunDetail['report_metadata']['compute_fleet_advisory']> }) {
  const summary = advisory.summary || {};
  const profiles = advisory.profiles || [];
  return <section className="rounded-lg border border-line bg-white p-4 shadow-sm">
    <div className="flex flex-wrap items-start justify-between gap-4">
      <div className="flex gap-3">
        <div className="mt-1 flex h-9 w-9 items-center justify-center rounded-md bg-blue-50 text-azure"><ServerCog size={19} /></div>
        <div>
          <h3 className="font-semibold text-ink">Compute Fleet advisory</h3>
          <p className="mt-1 max-w-4xl text-sm text-slate-600">Advisory only: the app does not create Compute Fleet resources, deploy VMs, reserve capacity, modify quota, or call Azure write APIs.</p>
        </div>
      </div>
    </div>
    <div className="mt-4 grid gap-3 md:grid-cols-5">
      <Metric label="VM findings" value={summary.vm_findings ?? 0} />
      <Metric label="Ready" value={summary.ready ?? 0} />
      <Metric label="Best effort" value={summary.best_effort ?? 0} tone={(summary.best_effort ?? 0) > 0 ? 'warn' : 'default'} />
      <Metric label="Manual" value={summary.manual_validation_needed ?? 0} tone={(summary.manual_validation_needed ?? 0) > 0 ? 'warn' : 'default'} />
      <Metric label="Blocked" value={summary.blocked ?? 0} tone={(summary.blocked ?? 0) > 0 ? 'risk' : 'default'} />
    </div>
    <div className="mt-4 rounded-md border border-line bg-slate-50 p-3 text-sm text-slate-700">
      <div><b>Primary strategy:</b> {advisory.recommended_primary_strategy || 'Regular + Prioritized'}</div>
      {(advisory.secondary_strategies || []).length > 0 && <div className="mt-1"><b>Other planning options:</b> {advisory.secondary_strategies?.join('; ')}</div>}
      {advisory.alternate_region && <div className="mt-1"><b>Alternate region signal:</b> {advisory.alternate_region}</div>}
    </div>
    {profiles.length > 0 && <div className="table-scroll mt-4 rounded-md border border-line">
      <table className="w-full min-w-[920px] text-left text-sm">
        <thead className="bg-slate-50 text-slate-600"><tr>{['Resource','Scenario','Region','Readiness','Strategy','Candidate VM sizes','Quota risk','Zone risk'].map(header => <th key={header} className="px-3 py-2 font-medium">{header}</th>)}</tr></thead>
        <tbody>{profiles.slice(0, 8).map((profile, index) => <tr key={`${profile.resource_name}-${profile.target_region}-${profile.scenario}-${index}`} className="border-t border-line">
          <td className="px-3 py-2 font-medium">{profile.resource_name}</td>
          <td className="px-3 py-2">{profile.scenario}</td>
          <td className="px-3 py-2">{profile.target_region}</td>
          <td className="px-3 py-2"><span className={`inline-flex rounded-md border px-2 py-1 text-xs font-medium ${statusTone(profile.readiness || '')}`}>{profile.readiness}</span></td>
          <td className="px-3 py-2">{profile.recommended_strategy}</td>
          <td className="px-3 py-2">{profile.candidate_vm_sizes?.join(', ')}</td>
          <td className="px-3 py-2">{profile.quota_risk}</td>
          <td className="px-3 py-2">{profile.zone_risk}</td>
        </tr>)}</tbody>
      </table>
    </div>}
  </section>;
}