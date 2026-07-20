from collections import defaultdict
from .azure_clients import SUPPORTED_RESOURCE_TYPES, discover_resources, get_compute_sku_signals, get_quota_signal
from .fleet_advisory import apply_fleet_advisory_to_findings, build_compute_fleet_advisory

VM_TYPES = {"microsoft.compute/virtualmachines", "microsoft.compute/virtualmachinescalesets"}
SCENARIOS = {"Full migration", "DR scenario", "HA scenario"}
SUCCESS_STATUSES = {"Good candidate", "Alternative SKU available"}
STATUS_WEIGHTS = {
    "Good candidate": 100,
    "Alternative SKU available": 90,
    "Manual validation needed": 40,
    "Needs quota increase": 20,
    "Zones unavailable": 10,
    "SKU restricted": -100,
    "Unsupported resource type": -100,
    "Not suitable": -100,
}


def infer_family(sku: str | None) -> str | None:
    if not sku:
        return None
    normalized = sku.replace("Standard_", "").split("_")[0]
    letters = "".join(ch for ch in normalized if ch.isalpha())
    return f"standard{letters}family" if letters else None


def effective_vm_signal(sku_signal: dict | None) -> dict | None:
    if not sku_signal:
        return None
    if sku_signal.get("available") and not sku_signal.get("restricted"):
        return {**sku_signal, "match_type": "exact", "effective_sku": None}
    alternative = sku_signal.get("best_alternative")
    if alternative:
        return {
            **sku_signal,
            "available": True,
            "restricted": False,
            "zones": alternative.get("zones", []),
            "family": alternative.get("family"),
            "effective_sku": alternative.get("name"),
            "match_type": alternative.get("match_type", "equivalent alternative"),
            "effective_vcpus": alternative.get("vcpus"),
            "effective_memory_gb": alternative.get("memory_gb"),
            "selection_reasons": alternative.get("selection_reasons", []),
        }
    return sku_signal


def resource_status(resource_type: str, scenario: str, sku_signal: dict | None, quota_signal: dict | None) -> tuple[str, str]:
    if resource_type not in SUPPORTED_RESOURCE_TYPES:
        return "Unsupported resource type", "This resource type requires manual validation because quota or migration support is not exposed by public APIs."
    if resource_type in VM_TYPES:
        alternative_sku = sku_signal.get("effective_sku") if sku_signal else None
        if sku_signal and sku_signal.get("restricted"):
            return "SKU restricted", "The VM SKU has regional restrictions in the selected target region."
        if sku_signal and sku_signal.get("available") is False:
            return "SKU restricted", "The exact VM SKU does not appear available in the selected target region."
        if quota_signal and quota_signal.get("status") == "no":
            return "Needs quota increase", "Request quota increase for the relevant VM family in this target region."
        if quota_signal and quota_signal.get("status") == "manual":
            return "Manual validation needed", quota_signal.get("message", "Quota API does not expose this limit.")
        if scenario == "HA scenario" and not (sku_signal or {}).get("zones"):
            return "Zones unavailable", "Availability Zones are not available for this SKU in the selected region."
        if alternative_sku:
            return "Alternative SKU available", f"The exact VM SKU is not available, but equivalent SKU {alternative_sku} matches the required vCPU/memory profile."
        return "Good candidate", "Target region supports the VM SKU and the available quota signals are acceptable."
    if scenario == "HA scenario":
        return "Manual validation needed", "Validate zone redundancy support for this service tier and configuration."
    if scenario == "DR scenario":
        return "Manual validation needed", "Consider Azure Site Recovery, backup, replication, or service-specific DR validation for this workload."
    return "Good candidate", "The provider/resource type is recognized; validate service-specific configuration before migration."


def suitability(status: str, scenario: str) -> tuple[str, str, str]:
    if status in SUCCESS_STATUSES:
        return "Good candidate", "Good candidate", "Good candidate"
    if status == "Needs quota increase":
        return "Needs quota increase", "Needs quota increase", "Needs quota increase"
    if status == "Zones unavailable":
        return "Manual validation needed", "Manual validation needed", "Zones unavailable"
    if status in {"SKU restricted", "Unsupported resource type", "Not suitable"}:
        return "Not suitable", "Not suitable", "Not suitable"
    return "Manual validation needed", "Manual validation needed", "Manual validation needed"


def scenario_weight(status: str) -> int:
    return STATUS_WEIGHTS.get(status, 0)


def best_region_outcome(findings: list[dict], selected_scenarios: list[str]) -> dict:
    valid_scenarios = {scenario for scenario in selected_scenarios if scenario in SCENARIOS}
    by_resource: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for finding in findings:
        if finding.get("scenario") in valid_scenarios:
            by_resource[(str(finding.get("resource_group", "")), str(finding.get("resource_name", "")))].append(finding)

    best_findings = [max(items, key=lambda item: scenario_weight(str(item.get("status", "")))) for items in by_resource.values()]
    statuses = [str(item.get("status", "")) for item in best_findings]
    blockers = sum(1 for status in statuses if status in {"Not suitable", "SKU restricted", "Unsupported resource type"})
    quota_issues = sum(1 for status in statuses if status == "Needs quota increase")
    zone_issues = sum(1 for status in statuses if status == "Zones unavailable")
    manual_validations = sum(1 for status in statuses if status == "Manual validation needed")
    good_candidates = sum(1 for status in statuses if status in SUCCESS_STATUSES)
    score = sum(scenario_weight(status) for status in statuses)
    strong_fit = bool(best_findings) and blockers == 0 and quota_issues == 0 and zone_issues == 0 and manual_validations == 0 and good_candidates == len(best_findings)
    matched_scenarios = sorted({str(item.get("scenario")) for item in best_findings if item.get("status") in SUCCESS_STATUSES})
    return {
        "resource_count": len(best_findings),
        "score": score,
        "strong_fit": strong_fit,
        "blockers": blockers,
        "quota_issues": quota_issues,
        "zone_issues": zone_issues,
        "manual_validations": manual_validations,
        "good_candidates": good_candidates,
        "matched_scenarios": matched_scenarios,
    }


def rank_regions(findings: list[dict], regions: list[str], selected_scenarios: list[str]) -> list[dict]:
    rankings = []
    for region in regions:
        outcome = best_region_outcome([finding for finding in findings if finding.get("region") == region], selected_scenarios)
        rankings.append({"region": region, **outcome})
    return sorted(rankings, key=lambda item: (item["strong_fit"], item["score"], -item["blockers"], -item["manual_validations"]), reverse=True)


def build_alternate_recommendation(rankings: list[dict], selected_scenarios: list[str], selected_regions_fit: bool = False) -> dict | None:
    if not rankings:
        return None
    best = rankings[0]
    return {
        "recommended_region": best["region"],
        "recommended_region_reason": recommendation_reason(best, selected_scenarios),
        "recommended_region_scenarios": best.get("matched_scenarios", []),
        "selected_regions_fit": selected_regions_fit,
        "rankings": rankings[:10],
    }


def build_scenario_recommendations(findings: list[dict], regions: list[str], selected_scenarios: list[str]) -> list[dict]:
    recommendations = []
    for scenario in [item for item in selected_scenarios if item in SCENARIOS]:
        rankings = rank_regions(findings, regions, [scenario])
        recommendation = build_alternate_recommendation(rankings, [scenario])
        if recommendation:
            recommendations.append({"scenario": scenario, **recommendation})
    return recommendations


def recommendation_reason(ranking: dict, selected_scenarios: list[str]) -> str:
    scenario_text = " or ".join([scenario for scenario in selected_scenarios if scenario in SCENARIOS]) or "the selected scenario"
    if ranking.get("strong_fit"):
        return f"Best available match for {scenario_text}: all assessed resources are good candidates with no blockers."
    return f"Best available match for {scenario_text}: {ranking.get('good_candidates', 0)} good candidates, {ranking.get('blockers', 0)} blockers, {ranking.get('quota_issues', 0)} quota issues, and {ranking.get('manual_validations', 0)} manual validations."


async def evaluate_regions(subscription_id: str, resources: list[dict], regions: list[str], scenarios: list[str], token: str | None = None) -> tuple[list[dict], list[str]]:
    vm_skus = sorted({resource.get("sku") for resource in resources if resource.get("type") in VM_TYPES and resource.get("sku")})
    sku_signals = await get_compute_sku_signals(subscription_id, regions, vm_skus, token)
    findings: list[dict] = []
    warnings: list[str] = []

    for region in regions:
        if "_error" in sku_signals.get(region, {}):
            warnings.append(sku_signals[region]["_error"])
        quota_cache: dict[str, dict] = {}
        for resource in resources:
            resource_type = resource.get("type", "unknown")
            sku = resource.get("sku") or ""
            raw_sku_signal = sku_signals.get(region, {}).get(sku)
            sku_signal = effective_vm_signal(raw_sku_signal)
            family = (sku_signal or {}).get("family") or infer_family(sku)
            if resource_type in VM_TYPES and family not in quota_cache:
                quota_cache[family or "unknown"] = await get_quota_signal(subscription_id, region, family, token)
            quota_signal = quota_cache.get(family or "unknown")
            for scenario in [item for item in scenarios if item in SCENARIOS]:
                status, recommendation = resource_status(resource_type, scenario, sku_signal, quota_signal)
                dr, ha, migration = suitability(status, scenario)
                findings.append({
                    "region": region,
                    "scenario": scenario,
                    "resource_group": resource.get("resourceGroup"),
                    "resource_type": resource_type,
                    "resource_name": resource.get("name"),
                    "sku": sku,
                    "recommended_sku": (sku_signal or {}).get("effective_sku") or sku,
                    "vm_match_type": (sku_signal or {}).get("match_type", "exact") if resource_type in VM_TYPES else "",
                    "vm_vcpus": str((sku_signal or {}).get("effective_vcpus") or (sku_signal or {}).get("vcpus") or ""),
                    "vm_memory_gb": str((sku_signal or {}).get("effective_memory_gb") or (sku_signal or {}).get("memory_gb") or ""),
                    "vm_alternatives": ", ".join([str(item.get("name")) for item in (raw_sku_signal or {}).get("alternatives", [])[:3]]),
                    "vm_alternative_reasons": "; ".join([str(item) for item in (sku_signal or {}).get("selection_reasons", [])]),
                    "region_support": "Yes" if resource_type in SUPPORTED_RESOURCE_TYPES else "Manual validation needed",
                    "sku_available": "Yes" if (sku_signal or {}).get("available") and not (sku_signal or {}).get("effective_sku") else ("Alternative" if (sku_signal or {}).get("effective_sku") else "Restricted" if (sku_signal or {}).get("restricted") else "Manual validation needed"),
                    "quota_available": (quota_signal or {}).get("status", "Manual validation needed"),
                    "az_support": "Yes" if (sku_signal or {}).get("zones") else "Partial" if resource_type in SUPPORTED_RESOURCE_TYPES else "Manual validation needed",
                    "dr_suitability": dr,
                    "ha_suitability": ha,
                    "full_migration_suitability": migration,
                    "status": status,
                    "recommendation": recommendation,
                })
    return findings, warnings


async def run_assessment(subscription_id: str, resource_groups: list[str], regions: list[str], scenarios: list[str], token: str | None = None, recommend_best_region: bool = False, candidate_regions: list[str] | None = None) -> dict:
    inventory = await discover_resources(subscription_id, resource_groups, token)
    resources = inventory.get("resources", [])
    findings, warnings = await evaluate_regions(subscription_id, resources, regions, scenarios, token)
    errors: list[str] = []

    region_summary = build_region_summary(findings, regions)
    selected_rankings = rank_regions(findings, regions, scenarios)
    alternate_recommendation = None
    if recommend_best_region and not any(item.get("strong_fit") for item in selected_rankings):
        selected_set = set(regions)
        alternates = [region for region in (candidate_regions or []) if region and region not in selected_set]
        if alternates:
            alternate_findings, alternate_warnings = await evaluate_regions(subscription_id, resources, alternates, scenarios, token)
            warnings.extend(alternate_warnings)
            alternate_rankings = rank_regions(alternate_findings, alternates, scenarios)
            alternate_recommendation = build_alternate_recommendation(alternate_rankings, scenarios)
            if alternate_recommendation:
                alternate_recommendation["scenario_recommendations"] = build_scenario_recommendations(alternate_findings, alternates, scenarios)
    findings = apply_fleet_advisory_to_findings(findings)
    report_metadata = {
        "formats": ["csv", "json", "markdown"],
        "generated_from": "saved-run-data",
        "recommend_best_region": recommend_best_region,
        "alternate_region_recommendation": alternate_recommendation,
        "compute_fleet_advisory": build_compute_fleet_advisory(findings, alternate_recommendation),
    }
    return {"inventory": inventory, "findings": findings, "region_summary": region_summary, "warnings": warnings, "errors": errors, "report_metadata": report_metadata}


def build_region_summary(findings: list[dict], regions: list[str]) -> list[dict]:
    by_region: dict[str, list[dict]] = defaultdict(list)
    for finding in findings:
        by_region[finding["region"]].append(finding)
    summaries = []
    for region in regions:
        items = by_region.get(region, [])
        statuses = {item.get("status") for item in items}
        status_values = {str(item.get("status")).lower() for item in items}
        quota_values = {str(item.get("quota_available")).lower() for item in items}
        sku_values = {str(item.get("sku_available")).lower() for item in items}
        az_values = {str(item.get("az_support")).lower() for item in items}
        if "alternative sku available" in status_values or "alternative" in sku_values:
            vm_sku = "Alternative available"
        elif "sku restricted" in status_values or "restricted" in sku_values:
            vm_sku = "Restricted"
        elif "manual validation needed" in sku_values:
            vm_sku = "Manual validation needed"
        else:
            vm_sku = "Yes"
        quota = "No" if "no" in quota_values else "Manual validation needed" if "manual" in quota_values else "Yes"
        az = "Yes" if az_values == {"yes"} else "Partial" if items else "Manual validation needed"
        dr = "Not ideal" if status_values & {"sku restricted", "not suitable", "unsupported resource type"} else "Needs quota increase" if "needs quota increase" in status_values else "Good candidate" if items else "Manual validation needed"
        summaries.append({"Region": region, "VM SKU available": vm_sku, "Quota available": quota, "AZ support": az, "DR suitability": dr})
    return summaries
