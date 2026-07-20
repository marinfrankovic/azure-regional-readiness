import { Shield, Server, TriangleAlert } from 'lucide-react';

export function Settings() {
  return <div className="space-y-6 pb-16">
    <header><h1 className="text-2xl font-semibold text-ink">Settings / diagnostics</h1><p className="mt-1 text-sm text-slate-600">Deployment and access notes for the readiness assessor.</p></header>
    <section className="rounded-lg border border-line bg-white p-5">
      <div className="mb-3 flex items-center gap-2 text-lg font-semibold"><Shield size={20}/> Security posture</div>
      <ul className="space-y-2 text-sm text-slate-700">
        <li>No Azure credentials or refresh tokens are stored by the app.</li>
        <li>Azure access uses DefaultAzureCredential locally and the Container App managed identity after deployment.</li>
        <li>No Entra app registration is required for the app.</li>
        <li>In Azure, the app runs on Container Apps with managed identity for platform resources.</li>
        <li>PostgreSQL and Blob Storage are deployed behind private endpoints.</li>
      </ul>
    </section>
    <section className="rounded-lg border border-line bg-white p-5">
      <div className="mb-3 flex items-center gap-2 text-lg font-semibold"><Server size={20}/> Required permissions</div>
      <p className="text-sm text-slate-700">Grant the Container App managed identity Reader on selected subscriptions or resource groups. Quota checks may need additional quota permissions depending on provider and operation.</p>
    </section>
    <section className="rounded-lg border border-line bg-white p-5">
      <div className="mb-3 flex items-center gap-2 text-lg font-semibold"><TriangleAlert size={20}/> Capacity disclaimer</div>
      <p className="text-sm text-slate-700">This assessment checks subscription quota, SKU availability, regional support, and Availability Zone support. It does not guarantee physical capacity. For large or business-critical deployments, validate with quota requests, capacity reservations where supported, and Microsoft account/support channels.</p>
    </section>
  </div>;
}
