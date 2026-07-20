# Azure Regional Readiness Assessment

Azure Regional Readiness Assessment is a self-hosted tool that checks whether resources in selected Azure resource groups are likely to support migration, disaster recovery (DR), or high availability (HA) in other Azure regions.

It reads Azure metadata for signals such as VM SKU availability, regional quota, Availability Zone support, and equivalent VM SKU alternatives. It does not deploy resources, create capacity reservations, modify quota, or guarantee physical capacity. Use it for planning, then validate critical workloads with workload-specific testing and Microsoft support channels.

## What You Deploy

- React, TypeScript, Vite, and Tailwind CSS frontend.
- FastAPI backend with a local application sign-in.
- Azure Container Apps, Azure Container Registry, Azure Database for PostgreSQL Flexible Server, Blob Storage, VNet integration, private endpoints, private DNS, and Log Analytics.
- A system-assigned managed identity. The app does not store Azure user credentials or require an Entra app registration.

Every deployment has its own application username, password, session secret, resource group, Azure region, and optional custom domain. None are supplied by this repository.

## Prerequisites

- An Azure subscription where you can create resource groups and the listed services.
- [Azure Developer CLI](https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd).
- Docker, Azure CLI, Node.js 24, and Python 3.13 for local development.
- Azure permissions to grant the deployed managed identity `Reader` access to the subscription or resource groups it will assess.

## Deploy To Azure

1. Clone the repository and sign in:

   ```powershell
   git clone https://github.com/<your-account>/azure-regional-readiness.git
   cd azure-regional-readiness
   azd auth login
   azd env new production
   ```

2. Choose your own names and credentials. Use a unique resource group name, an Azure region supported by the required services, and a random session secret of at least 32 characters:

   ```powershell
   azd env set AZURE_LOCATION <azure-region>
   azd env set AZURE_RESOURCE_GROUP <unique-resource-group-name>
   azd env set APP_USERNAME <your-app-login-name>
   azd env set APP_PASSWORD <strong-unique-password>
   azd env set SESSION_SECRET <random-secret-at-least-32-characters>
   ```

   Optional: configure a custom domain after deployment. Omit this setting to use the generated Container Apps URL.

   ```powershell
   azd env set CUSTOM_DOMAIN_NAME <your-domain.example>
   ```

3. Preview the Azure changes, then deploy:

   ```powershell
   azd provision --preview
   azd up
   ```

4. Open the `SERVICE_WEB_URI` printed by `azd up`, then sign in with the username and password you chose. Keep those values and the generated `.azure` environment files private.

## Grant Assessment Access

The app can only assess Azure scopes where its managed identity has access. Grant the deployed Container App identity `Reader` on each target subscription or resource group. Quota checks can require additional provider-specific permissions.

The app's service URL is public, so use a strong app password and limit Azure role assignments to only the scopes you intend to assess.

## Local Development

1. Copy `.env.example` to `.env.local` and set a local username, password, and session secret. The file is ignored by Git.
2. Install dependencies:

   ```powershell
   py -3.13 -m venv backend\.venv
   .\backend\.venv\Scripts\Activate.ps1
   pip install -r backend\requirements.txt
   npm --prefix frontend ci
   ```

3. Start the API with local SQLite storage:

   ```powershell
   $env:DATABASE_URL='sqlite+aiosqlite:///./az_readiness_local.db'
   Push-Location backend
   alembic upgrade head
   uvicorn app.main:app --reload
   Pop-Location
   ```

4. In a separate terminal, start the frontend:

   ```powershell
   npm --prefix frontend run dev
   ```

For Azure metadata calls from local development, sign in with `az login`. The app uses `DefaultAzureCredential`; it does not save your Azure credentials.

## Optional Custom Domain

Set `CUSTOM_DOMAIN_NAME` before `azd up` only when you own the domain and can configure its DNS records. After deployment, create the validation records displayed by Azure Container Apps and bind the domain according to [custom domains in Azure Container Apps](https://learn.microsoft.com/azure/container-apps/custom-domains-managed-certificates). Keep the setting empty to use the generated HTTPS service URL.

## Usage And Limitations

See [Instructions.md](Instructions.md) for the assessment workflow, report fields, recommendation logic, and limitations.

Assessment runs include tenant IDs, subscription IDs, resource group names, and resource inventory results. Do not share exported reports or database backups publicly.

## Security

- Do not commit `.env.local`, `.azure/`, `.local/`, deployment logs, database files, or exported assessment reports.
- Rotate `APP_PASSWORD` and `SESSION_SECRET` if they are exposed.
- Use least-privilege Azure role assignments and periodically review them.
- Report security vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## License

This project is licensed under the [MIT License](LICENSE).

## Run History

Every run is persisted with created, started, completed timestamps, status, tenant ID, subscription ID, resource groups, target regions, scenarios, inventory snapshot, findings, region summary, errors, warnings, and report metadata. Runs survive app restarts and redeployments because they are stored in PostgreSQL.

Deleting a run deletes the saved inventory snapshot, findings, summaries, metadata, and generated report references for that run.

Completed reports include sortable region summaries and a findings explorer with search, region/scenario/status/resource-type filters, clear status badges, fixed readable columns, and pagination for large assessments. Selecting a region in the region summary toggles it as a findings filter, and multiple regions can be selected at once. Reopened runs use a compact run list on the left and open the saved report in the main right-side workspace. Saved runs can be opened as editable drafts and rerun with adjusted resource groups, regions, scenarios, or recommendation settings.

Report terminology: quota indicates whether regional subscription quota appears sufficient for required VM families; zones indicate Availability Zone support for HA scenarios; manual validations are checks that public Azure APIs cannot fully prove and should be reviewed with service-specific tooling or guidance. In recommendation ranking tables, a value of `0` means no issues of that type were found for that candidate region.

Compute Fleet advisory sections are planning aids only. They translate existing read-only VM SKU, quota, zone, and alternate-region signals into a human-reviewable Fleet candidate profile. Generated examples are labeled advisory-only and are not deployment commands or proof of capacity.

VM findings include the discovered SKU and, when needed, a recommended equivalent SKU. A status of `Alternative SKU available` means the exact SKU was unavailable or restricted in that region, but the tool found a same-or-better vCPU/memory alternative and checked quota against the alternative SKU family.

Region-picker latency is an estimate based on Azure region coordinates and the selected resource group locations. It is useful for sorting and first-pass planning, but it is not a live network test and does not replace application-specific latency validation.

When the alternate-region option is enabled and the selected target regions do not produce a strong fit, the report includes a recommended alternate region with a ranked shortlist. The scoring uses the best outcome per resource across selected scenarios, so selecting DR and HA evaluates them as DR or HA rather than requiring both to pass.

## Example Region Summary

| Region | VM SKU available | Quota available | AZ support | DR suitability |
| --- | --- | --- | --- | --- |
| North Europe | Yes | No | Yes | Needs quota increase |
| West Europe | Yes | Yes | Yes | Good candidate |
| France Central | Restricted | Yes | Partial | Not ideal |

## Limitations

- Public Azure APIs do not expose every product quota or DR eligibility signal. Unsupported checks are marked as `Manual validation needed`.
- SKU availability and quota checks do not reserve capacity.
- Compute Fleet guidance is advisory only; it does not create `Microsoft.AzureFleet/fleets` resources, deploy VMs, test allocation, reserve capacity, or prove physical capacity.
- Equivalent VM alternatives are SKU-family recommendations, not deployment guarantees. Validate performance, licensing, pricing, and any workload-specific constraints before changing VM size or generation.
- Azure Site Recovery and Resource Mover checks are advisory unless the specific workload exposes validation through public APIs.
- The app does not store Azure credentials.
