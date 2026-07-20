import { Shield, Database, Network } from 'lucide-react';

export function SettingsPage() {
  return <div className="space-y-5 pb-20">
    <div><h1 className="text-2xl font-semibold text-ink">Settings / diagnostics</h1><p className="mt-1 text-sm text-slate-600">Deployment posture and operational notes.</p></div>
    <div className="grid gap-4 lg:grid-cols-3">
      <Info icon={<Shield/>} title="Authentication" text="App login gates access. Azure access uses interactive Entra sign-in and short-lived delegated ARM tokens. No Azure credentials are stored." />
      <Info icon={<Database/>} title="Persistence" text="Runs, inventory snapshots, findings, summaries, warnings, errors, and report metadata are stored in PostgreSQL." />
      <Info icon={<Network/>} title="Private Link" text="PostgreSQL and Blob Storage are deployed behind private endpoints in Sweden Central. The web endpoint remains public for browser access unless private ingress is enabled later." />
    </div>
    <div className="rounded-lg border border-line bg-white p-5 text-sm text-slate-700">This assessment checks subscription quota, SKU availability, regional support, and Availability Zone support. It does not guarantee physical capacity. For large or business-critical deployments, validate with quota requests, capacity reservations where supported, and Microsoft account/support channels.</div>
  </div>;
}

function Info({ icon, title, text }: { icon: React.ReactNode; title: string; text: string }) {
  return <div className="rounded-lg border border-line bg-white p-5 shadow-sm"><div className="mb-4 text-azure">{icon}</div><h2 className="font-semibold">{title}</h2><p className="mt-2 text-sm text-slate-600">{text}</p></div>;
}
