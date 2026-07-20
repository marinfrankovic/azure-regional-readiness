import csv
import io
import json
from .models import AssessmentRun

MATRIX_FIELDS = [
    "region", "scenario", "resource_group", "resource_type", "resource_name", "sku", "region_support",
    "recommended_sku", "vm_match_type", "vm_vcpus", "vm_memory_gb", "vm_alternatives",
    "vm_alternative_reasons", "fleet_readiness", "fleet_strategy", "fleet_candidate_sizes", "fleet_zone_policy",
    "fleet_quota_risk", "fleet_zone_risk", "fleet_target_region", "fleet_notes",
    "sku_available", "quota_available", "az_support", "dr_suitability", "ha_suitability",
    "full_migration_suitability", "status", "recommendation",
]


def run_to_json(run: AssessmentRun) -> str:
    return json.dumps({
        "id": str(run.id),
        "run_name": run.run_name,
        "created_at": run.created_at.isoformat(),
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "status": run.status,
        "tenant_id": run.tenant_id,
        "subscription_id": run.subscription_id,
        "resource_groups": run.selected_resource_groups,
        "target_regions": run.selected_regions,
        "scenarios": run.selected_scenarios,
        "source_inventory": run.source_inventory,
        "findings": run.findings,
        "region_summary": run.region_summary,
        "errors": run.errors,
        "warnings": run.warnings,
        "report_metadata": run.report_metadata,
    }, indent=2, default=str)


def run_to_csv(run: AssessmentRun) -> str:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=MATRIX_FIELDS, extrasaction="ignore")
    writer.writeheader()
    for finding in run.findings:
        writer.writerow(finding)
    return output.getvalue()


def append_recommendation_table(lines: list[str], recommendation: dict, title: str) -> None:
    lines.extend([
        "",
        title,
        "",
        f"- Region: {recommendation.get('recommended_region')}",
        f"- Reason: {recommendation.get('recommended_region_reason')}",
        f"- Matched scenarios: {', '.join(recommendation.get('recommended_region_scenarios') or []) or 'Best effort'}",
        "",
        "| Region | Score | Good candidates | Blockers | Quota issues | Zone issues | Manual validations | Fit |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ])
    for item in (recommendation.get("rankings") or [])[:5]:
        fit = "Strong fit" if item.get("strong_fit") else "Best effort"
        lines.append(f"| {item.get('region')} | {item.get('score')} | {item.get('good_candidates')} | {item.get('blockers')} | {item.get('quota_issues')} | {item.get('zone_issues')} | {item.get('manual_validations')} | {fit} |")


def run_to_markdown(run: AssessmentRun) -> str:
    lines = [
        f"# {run.run_name}",
        "",
        f"- Status: {run.status}",
        f"- Tenant ID: {run.tenant_id}",
        f"- Subscription ID: {run.subscription_id}",
        f"- Resource groups: {', '.join(run.selected_resource_groups)}",
        f"- Target regions: {', '.join(run.selected_regions)}",
        f"- Scenarios: {', '.join(run.selected_scenarios)}",
        f"- Blockers: {run.blockers_count}",
        f"- Warnings: {run.warnings_count}",
        f"- Manual validations: {run.manual_validation_count}",
        "",
        "This assessment checks subscription quota, SKU availability, regional support, and Availability Zone support. It does not guarantee physical capacity.",
        "",
        "## Region Summary",
        "",
        "| Region | VM SKU available | Quota available | AZ support | DR suitability |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in run.region_summary:
        lines.append(f"| {row.get('Region')} | {row.get('VM SKU available')} | {row.get('Quota available')} | {row.get('AZ support')} | {row.get('DR suitability')} |")
    alternate = (run.report_metadata or {}).get("alternate_region_recommendation")
    if alternate:
        append_recommendation_table(lines, alternate, "## Recommended Alternate Region")
        for scenario_recommendation in alternate.get("scenario_recommendations") or []:
            scenario = scenario_recommendation.get("scenario") or "Scenario"
            append_recommendation_table(lines, scenario_recommendation, f"### Recommended alternate region - {scenario}")
    fleet = (run.report_metadata or {}).get("compute_fleet_advisory") or {}
    if fleet:
        summary = fleet.get("summary") or {}
        lines.extend([
            "",
            "## Compute Fleet Advisory",
            "",
            "This section is advisory only. The app does not create Compute Fleet resources, deploy VMs, reserve capacity, modify quota, or call Azure write APIs.",
            "",
            f"- Primary strategy: {fleet.get('recommended_primary_strategy')}",
            f"- Secondary strategies: {', '.join(fleet.get('secondary_strategies') or [])}",
            f"- VM findings: {summary.get('vm_findings', 0)}",
            f"- Ready: {summary.get('ready', 0)}",
            f"- Best effort: {summary.get('best_effort', 0)}",
            f"- Manual validation needed: {summary.get('manual_validation_needed', 0)}",
            f"- Blocked: {summary.get('blocked', 0)}",
            "",
            "| Resource | Scenario | Region | Readiness | Strategy | Candidate VM sizes | Quota risk | Zone risk |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ])
        for profile in (fleet.get("profiles") or [])[:20]:
            sizes = ", ".join(profile.get("candidate_vm_sizes") or [])
            lines.append(f"| {profile.get('resource_name')} | {profile.get('scenario')} | {profile.get('target_region')} | {profile.get('readiness')} | {profile.get('recommended_strategy')} | {sizes} | {profile.get('quota_risk')} | {profile.get('zone_risk')} |")
        if fleet.get("example_bicep"):
            lines.extend(["", "### Advisory Example Bicep", "", "```bicep", fleet.get("example_bicep", "").rstrip(), "```"])
    lines.extend(["", "## Findings", "", "| Region | Scenario | Resource group | Resource type | Resource name | SKU | Recommended SKU | Status | Recommendation |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"])
    for item in run.findings:
        lines.append(f"| {item.get('region')} | {item.get('scenario')} | {item.get('resource_group')} | {item.get('resource_type')} | {item.get('resource_name')} | {item.get('sku')} | {item.get('recommended_sku')} | {item.get('status')} | {item.get('recommendation')} |")
    if run.warnings:
        lines.extend(["", "## Warnings", ""] + [f"- {warning}" for warning in run.warnings])
    if run.errors:
        lines.extend(["", "## Errors", ""] + [f"- {error}" for error in run.errors])
    return "\n".join(lines) + "\n"
