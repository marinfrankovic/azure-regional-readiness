# Azure Regional Readiness Assessment Tool Instructions

This tool helps assess whether resources in one or more Azure resource groups are ready to run in selected target Azure regions for migration, DR, or HA scenarios.

It checks signals that Azure APIs expose, including VM SKU availability, equivalent VM SKU alternatives, quota, regional support, Availability Zone support, and advisory Compute Fleet suitability. It does not deploy resources, create Compute Fleet resources, create VMs, reserve capacity, modify quota, or replace final workload validation.

## Sign In

1. Open the service URL produced by your deployment.
2. Sign in with the local app username and password.
3. The app uses its managed identity to read Azure metadata. No Entra app registration is required.

## Create A New Assessment

1. Open **New assessment**.
2. Enter the tenant ID and subscription ID.
3. Select **Connect**.
4. Choose the subscription.
5. Select one or more resource groups.
6. Select one or more target Azure regions.
7. Select one or more scenarios.
8. Choose whether to recommend a best alternate region.
9. Start the assessment.

## Resource Group Selection

You can select multiple resource groups. The selected resource groups are treated as one combined assessment scope.

For example, if you select `rg-a`, `rg-b`, and `rg-c`, the tool inventories resources from all three groups and evaluates every discovered resource against the selected target regions and scenarios.

This is not an OR between resource groups. A target region is only a strong fit if the combined selected scope has no blocking issues.

## Region Selection

Target regions are grouped into tiles such as Europe, Americas, Asia Pacific, Middle East & Africa, and Other.

Region groups are collapsed by default. Open a group to select individual regions or use the multi-select dropdown.

Regions are sorted by estimated latency from the selected resource group locations. If selected resource groups are in multiple Azure regions, the tool uses an average estimate. Each group shows markers such as:

- **Fastest in group**: lowest estimated latency in that tile group.
- **#2**, **#3**, and so on: relative order inside that group.
- **Slowest in group**: highest estimated latency in that tile group.

Latency values are approximate planning estimates based on Azure region coordinates. They are not live network measurements and are not the same as browser-to-Azure latency tests.

## Scenario Selection

Available scenarios are:

- **Full migration**: checks whether the selected resources can plausibly run in the target region.
- **DR scenario**: highlights disaster recovery and replication-related readiness signals.
- **HA scenario**: emphasizes Availability Zone and high-availability signals.

When you select multiple scenarios, the assessment uses OR logic for scoring. For example, selecting DR and HA means a region can qualify through DR or HA, rather than requiring both to pass for every resource.

## Best Alternate Region Recommendation

When enabled, the tool scores other Azure regions if none of the selected target regions is a strong fit.

The report shows:

- An overall recommended alternate region.
- A ranked shortlist of candidate regions.
- Separate recommendation tables for each selected scenario when multiple scenarios were assessed.

Recommendation scores consider good candidates, blockers, quota issues, zone issues, and manual validations.

## VM SKU Alternatives

For virtual machines and VM scale sets, the tool first checks the exact discovered VM SKU.

If the exact SKU is unavailable or restricted in a target region, the tool looks for equivalent VM alternatives from Azure Resource SKUs. Alternatives are matched using:

- vCPU count.
- Memory size.
- CPU architecture.
- Premium SSD support.
- VM generation.
- Availability Zone support.
- Quota family.

The tool prefers exact SKU matches first, then same-family equivalent sizes, then practical older or newer generation alternatives. This helps avoid rejecting a region only because the latest exact SKU is not available when an operationally suitable previous-generation SKU exists.

If an alternative is used, the finding status becomes **Alternative SKU available** and the recommended SKU appears in the report.

## Run History

Open **Runs** to view saved assessments.

From a saved run you can:

- Reopen the report in the main workspace.
- Export CSV, JSON, or Markdown.
- Delete the saved run.
- Select **Edit and rerun** to load the old settings as a new editable assessment draft.

Edit and rerun preserves the tenant, subscription, resource groups, target regions, scenarios, and recommendation setting from the old run. You can then adjust anything and start a new assessment.

## Report Overview

Completed reports include summary metrics, optional alternate-region recommendations, a region summary table, and a findings table. Completed reports can also include a Compute Fleet advisory section for VM and VM scale set findings. This section is generated from read-only assessment signals only.

### Compute Fleet Advisory

The Compute Fleet advisory section shows how VM and VM scale set findings could be reviewed for a future Azure Compute Fleet design. It includes:

- **Readiness**: `Ready`, `Best effort`, `Manual validation needed`, `Blocked`, or `Not applicable`.
- **Recommended strategy**: `Regular + Prioritized` for production migration, DR, and HA planning.
- **Other planning options**: `Spot + PriceCapacityOptimized` for cost-sensitive interruptible workloads, and `Spot + CapacityOptimized` for capacity-first interruptible workloads.
- **Candidate VM sizes**: exact discovered SKU plus suitable equivalent alternatives when available.
- **Quota risk**: whether quota blocks or needs manual validation.
- **Zone risk**: whether HA zone requirements appear blocked or need manual validation.
- **Example Bicep**: advisory-only text for human review. The app does not execute it.

The advisory does not prove physical capacity. It does not call Azure write APIs, create `Microsoft.AzureFleet/fleets` resources, deploy VMs, reserve capacity, or request quota changes.

### Summary Metrics

- **Resources**: number of discovered resources in the selected resource groups.
- **Blockers**: findings that make a region unsuitable without a change.
- **Warnings**: non-blocking issues such as quota or zone concerns.
- **Manual validations**: checks that Azure APIs cannot fully prove.

### Region Summary Fields

- **Region**: target Azure region being assessed. Click a region to filter findings. Click again to unselect it. Multiple regions can be selected.
- **VM SKU available**: whether VM size requirements can be satisfied in that region.
  - `Yes`: exact SKU is available.
  - `Alternative available`: exact SKU may not be available, but an equivalent VM SKU was found.
  - `Restricted`: SKU is restricted or unavailable and no suitable alternative was found.
  - `Manual validation needed`: the API did not provide enough information.
- **Quota available**: whether regional subscription quota appears sufficient for the relevant VM family.
  - `Yes`: quota signal appears acceptable.
  - `No`: quota increase is likely needed.
  - `Manual validation needed`: quota data was not exposed or could not be matched.
- **AZ support**: Availability Zone support signal.
  - `Yes`: zone support appears available.
  - `Partial`: some resources or SKUs need zone validation.
  - `Manual validation needed`: the tool cannot prove zone support from API data.
- **DR suitability**: overall readiness signal for the region summary.
  - `Good candidate`: no blocking signal was found.
  - `Needs quota increase`: quota is the main issue.
  - `Not ideal`: blocking SKU, support, or suitability issues were found.
  - `Manual validation needed`: the tool cannot fully prove readiness.

### Findings Table Fields

- **Resource**: resource name.
- **Type**: Azure resource type.
- **Group**: source resource group.
- **Region**: target region being evaluated.
- **Scenario**: scenario for this finding.
- **Status**: readiness outcome for this resource, region, and scenario.
- **Recommendation**: suggested action or explanation.
- **SKU**: discovered source SKU, where applicable.
- **Recommended SKU**: exact SKU or equivalent VM SKU recommended for the target region.
- **VM match**: how the VM recommendation was selected.
  - `exact`: the discovered SKU is usable.
  - `same generation equivalent`: another SKU in the same generation matches the required profile.
  - `generation -1 equivalent` or `generation -2 equivalent`: previous-generation equivalent was found.
  - `newer generation +1`, etc.: newer-generation equivalent was found.
- **vCPU**: vCPU count for the exact or recommended VM SKU.
- **Memory GB**: memory size for the exact or recommended VM SKU.
- **Region support**: whether the resource type is recognized for automated assessment.
- **SKU**: target-region SKU availability signal.
- **Quota**: quota signal for the relevant VM family.
- **AZ**: Availability Zone support signal.

### Finding Status Values

- **Good candidate**: no blocking signal was found.
- **Alternative SKU available**: exact VM SKU is unavailable or restricted, but an equivalent SKU was found.
- **Needs quota increase**: quota appears insufficient for the VM family.
- **Zones unavailable**: Availability Zones are required for the scenario but not available for the SKU or signal.
- **SKU restricted**: exact SKU is restricted or unavailable and no equivalent alternative was found.
- **Unsupported resource type**: the resource type requires manual review.
- **Manual validation needed**: Azure APIs cannot fully prove the condition.
- **Not suitable**: the tool found a blocking suitability signal.

## Recommendation Ranking Fields

The alternate-region recommendation tables include:

- **Region**: candidate alternate region.
- **Score**: internal ranking score. Higher is better.
- **Good candidates**: count of resources that passed for the selected scenario logic.
- **Blockers**: count of blocking issues.
- **Quota issues**: count of quota-related issues.
- **Zone issues**: count of Availability Zone issues.
- **Manual validations**: count of inconclusive checks.
- **Fit**: `Strong fit` if all assessed resources are good candidates; otherwise `Best effort`.

A value of `0` means no issues of that type were found. For example, `Quota issues = 0` means the tool did not find quota blockers for that candidate region.

## Filters And Sorting

The report supports:

- Sorting the region summary columns.
- Selecting one or more regions in the region summary to filter findings.
- Searching findings by resource, group, recommendation, and other text.
- Filtering findings by region, scenario, status, and resource type.
- Sorting findings columns.
- Clearing all active filters.

## Exports

Each saved run can be exported as:

- **CSV**: findings table data for spreadsheet analysis.
- **JSON**: full saved run data, including inventory, findings, summaries, warnings, errors, and report metadata.
- **Markdown**: readable report format with summary, recommendations, Compute Fleet advisory details when applicable, and findings.

## Limitations

- The tool reads Azure API signals; it does not guarantee actual deploy-time capacity.
- SKU availability and quota checks do not reserve capacity.
- Compute Fleet advisory output does not deploy or validate actual capacity. Treat generated profile and Bicep examples as planning artifacts only.
- Equivalent VM alternatives require workload review before changing generation or family.
- Public APIs do not expose every service-specific DR, HA, or capacity signal.
- Latency sorting is estimated, not measured.
- Unsupported or ambiguous checks are intentionally marked for manual validation.