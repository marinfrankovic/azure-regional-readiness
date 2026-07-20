from __future__ import annotations

VM_TYPES = {"microsoft.compute/virtualmachines", "microsoft.compute/virtualmachinescalesets"}
SUCCESS_STATUSES = {"Good candidate", "Alternative SKU available"}
BLOCKER_STATUSES = {"Not suitable", "SKU restricted", "Unsupported resource type"}


def compact(values: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for value in values:
        normalized = str(value or "").strip()
        if normalized and normalized not in seen:
            seen.add(normalized)
            output.append(normalized)
    return output


def split_alternatives(value: object) -> list[str]:
    return compact([item.strip() for item in str(value or "").split(",")])


def candidate_vm_sizes(finding: dict) -> list[str]:
    return compact([
        str(finding.get("sku") or ""),
        str(finding.get("recommended_sku") or ""),
        *split_alternatives(finding.get("vm_alternatives")),
    ])


def strategy_for_scenario(scenario: str) -> str:
    if scenario in {"Full migration", "DR scenario", "HA scenario"}:
        return "Regular + Prioritized"
    return "Regular + Prioritized"


def zone_policy_for_finding(finding: dict) -> str:
    if finding.get("scenario") == "HA scenario":
        if str(finding.get("az_support", "")).lower() == "yes":
            return "Prioritized zones with preferred zone order from selected region design"
        return "Manual zone validation needed before using zone preferences"
    return "BestEffortSingleZone or no explicit zone preference"


def risk_label(value: object, blocked_values: set[str], manual_values: set[str] | None = None) -> str:
    normalized = str(value or "").strip().lower()
    if normalized in blocked_values:
        return "High"
    if manual_values and normalized in manual_values:
        return "Manual validation needed"
    return "Low"


def readiness_for_finding(finding: dict) -> str:
    status = str(finding.get("status") or "")
    if status == "Good candidate":
        return "Ready"
    if status == "Alternative SKU available":
        return "Best effort"
    if status in {"Needs quota increase", "Zones unavailable", "Manual validation needed"}:
        return "Manual validation needed"
    return "Blocked"


def blockers_for_finding(finding: dict) -> list[str]:
    blockers: list[str] = []
    status = str(finding.get("status") or "")
    if status in BLOCKER_STATUSES:
        blockers.append(status)
    if status == "Needs quota increase":
        blockers.append("quota increase likely needed")
    if status == "Zones unavailable":
        blockers.append("zone support missing for HA")
    if status == "Manual validation needed":
        blockers.append("manual validation required")
    return blockers


def advisory_notes(finding: dict) -> str:
    status = str(finding.get("status") or "")
    if status == "Good candidate":
        return "Exact VM size appears suitable for an advisory Compute Fleet candidate profile. This does not prove deploy-time capacity."
    if status == "Alternative SKU available":
        return "Use candidate VM sizes as a prioritized list; review performance, licensing, and pricing before changing SKU."
    if status == "Needs quota increase":
        return "Quota risk should be resolved before treating this as a practical Compute Fleet target."
    if status == "Zones unavailable":
        return "HA fleet guidance needs zone validation or a different target region/SKU."
    if status == "SKU restricted":
        return "The target region is restricted for the discovered SKU unless an acceptable alternative is approved."
    if status == "Unsupported resource type":
        return "Compute Fleet applies only to VM and VM scale set capacity; validate this resource separately."
    return "Manual review is required before using this as a Compute Fleet planning input."


def build_finding_fleet_advisory(finding: dict) -> dict:
    resource_type = str(finding.get("resource_type") or "").lower()
    if resource_type not in VM_TYPES:
        return {
            "fleet_readiness": "Not applicable",
            "fleet_strategy": "Not applicable",
            "fleet_candidate_sizes": "",
            "fleet_zone_policy": "Not applicable",
            "fleet_quota_risk": "Not applicable",
            "fleet_zone_risk": "Not applicable",
            "fleet_target_region": str(finding.get("region") or ""),
            "fleet_notes": "Compute Fleet guidance applies only to VM and VM scale set findings.",
        }

    candidates = candidate_vm_sizes(finding)
    quota_risk = risk_label(finding.get("quota_available"), {"no"}, {"manual", "manual validation needed"})
    zone_risk = "High" if finding.get("status") == "Zones unavailable" else risk_label(finding.get("az_support"), {"no"}, {"partial", "manual validation needed"})
    return {
        "fleet_readiness": readiness_for_finding(finding),
        "fleet_strategy": strategy_for_scenario(str(finding.get("scenario") or "")),
        "fleet_candidate_sizes": ", ".join(candidates),
        "fleet_zone_policy": zone_policy_for_finding(finding),
        "fleet_quota_risk": quota_risk,
        "fleet_zone_risk": zone_risk,
        "fleet_target_region": str(finding.get("region") or ""),
        "fleet_notes": advisory_notes(finding),
    }


def apply_fleet_advisory_to_findings(findings: list[dict]) -> list[dict]:
    return [{**finding, **build_finding_fleet_advisory(finding)} for finding in findings]


def suggested_secondary_strategies() -> list[str]:
    return [
        "Spot + PriceCapacityOptimized for cost-sensitive or interruptible workloads",
        "Spot + CapacityOptimized for capacity-first interruptible workloads",
    ]


def build_example_bicep(profile: dict) -> str:
    sizes = compact(list(profile.get("candidate_vm_sizes") or []))[:5]
    region = profile.get("target_region") or "<target-region>"
    size_lines = "\n".join([f"      {{ name: '{size}', rank: {index} }}" for index, size in enumerate(sizes)]) or "      { name: '<vm-size>', rank: 0 }"
    return f"""// ADVISORY EXAMPLE ONLY. Do not deploy without human review.
// This app does not execute this template, create Compute Fleet resources, allocate VMs, or reserve capacity.
resource advisoryFleet 'Microsoft.AzureFleet/fleets@2026-04-01-preview' = {{
  name: 'example-advisory-fleet'
  location: '{region}'
  properties: {{
    mode: 'Launch'
    capacityType: 'VM'
    vmSizesProfile: [
{size_lines}
    ]
    regularPriorityProfile: {{
      allocationStrategy: 'Prioritized'
      capacity: 0
      minCapacity: 0
    }}
  }}
}}
"""


def build_compute_fleet_advisory(findings: list[dict], alternate_recommendation: dict | None = None) -> dict:
    vm_findings = [finding for finding in findings if str(finding.get("resource_type") or "").lower() in VM_TYPES]
    profiles = []
    for finding in vm_findings:
        advisory = build_finding_fleet_advisory(finding)
        profiles.append({
            "resource_name": finding.get("resource_name"),
            "resource_group": finding.get("resource_group"),
            "scenario": finding.get("scenario"),
            "target_region": advisory["fleet_target_region"],
            "readiness": advisory["fleet_readiness"],
            "recommended_strategy": advisory["fleet_strategy"],
            "candidate_vm_sizes": split_alternatives(advisory["fleet_candidate_sizes"]),
            "zone_policy": advisory["fleet_zone_policy"],
            "quota_risk": advisory["fleet_quota_risk"],
            "zone_risk": advisory["fleet_zone_risk"],
            "blockers": blockers_for_finding(finding),
            "notes": advisory["fleet_notes"],
        })
    ready_count = sum(1 for profile in profiles if profile["readiness"] == "Ready")
    best_effort_count = sum(1 for profile in profiles if profile["readiness"] == "Best effort")
    manual_count = sum(1 for profile in profiles if profile["readiness"] == "Manual validation needed")
    blocked_count = sum(1 for profile in profiles if profile["readiness"] == "Blocked")
    sample_profile = next((profile for profile in profiles if profile["readiness"] in {"Ready", "Best effort"}), profiles[0] if profiles else {})
    return {
        "advisory_only": True,
        "does_not_deploy_or_reserve_capacity": True,
        "does_not_call_azure_write_apis": True,
        "scope": "VM and VM scale set findings only",
        "recommended_primary_strategy": "Regular + Prioritized for production migration, DR, and HA planning",
        "secondary_strategies": suggested_secondary_strategies(),
        "alternate_region": (alternate_recommendation or {}).get("recommended_region"),
        "summary": {
            "vm_findings": len(vm_findings),
            "ready": ready_count,
            "best_effort": best_effort_count,
            "manual_validation_needed": manual_count,
            "blocked": blocked_count,
        },
        "profiles": profiles,
        "example_bicep_label": "Advisory example only - not executed by this app",
        "example_bicep": build_example_bicep(sample_profile) if sample_profile else "",
    }