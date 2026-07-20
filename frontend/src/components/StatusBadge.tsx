export function StatusBadge({ status }: { status: string }) {
  const cls = status === 'completed' || status === 'Good candidate' || status === 'Alternative SKU available'
    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
    : status === 'failed' || status === 'Not suitable' || status === 'SKU restricted'
      ? 'bg-rose-50 text-rose-700 border-rose-200'
      : status === 'running' || status === 'queued'
        ? 'bg-blue-50 text-blue-700 border-blue-200'
        : 'bg-amber-50 text-amber-700 border-amber-200';
  return <span className={`inline-flex rounded-md border px-2 py-1 text-xs font-medium ${cls}`}>{status}</span>;
}
