from app.assessment import best_region_outcome, build_region_summary, build_scenario_recommendations, effective_vm_signal, infer_family, rank_regions, resource_status
from app.fleet_advisory import apply_fleet_advisory_to_findings, build_compute_fleet_advisory


def test_infer_family():
    assert infer_family("Standard_D2s_v5") == "standardDsfamily"
    assert infer_family(None) is None


def test_resource_status_quota_blocker():
    status, recommendation = resource_status("microsoft.compute/virtualmachines", "DR scenario", {"available": True, "zones": ["1"]}, {"status": "no"})
    assert status == "Needs quota increase"
    assert "quota" in recommendation.lower()


def test_resource_status_accepts_equivalent_vm_alternative():
    signal = effective_vm_signal({
        "available": False,
        "restricted": True,
        "zones": [],
        "best_alternative": {
            "name": "Standard_D4s_v4",
            "family": "standardDsfamily",
            "vcpus": 4,
            "memory_gb": 16,
            "match_type": "generation -1 equivalent",
            "zones": ["1", "2", "3"],
        },
    })
    status, recommendation = resource_status("microsoft.compute/virtualmachines", "HA scenario", signal, {"status": "yes"})
    assert status == "Alternative SKU available"
    assert "Standard_D4s_v4" in recommendation


def test_region_summary_matches_required_columns():
    summary = build_region_summary([
        {"region": "westeurope", "status": "Good candidate", "quota_available": "yes", "sku_available": "yes", "az_support": "yes"}
    ], ["westeurope"])
    assert summary == [{"Region": "westeurope", "VM SKU available": "Yes", "Quota available": "Yes", "AZ support": "Yes", "DR suitability": "Good candidate"}]


def test_region_summary_marks_alternative_sku_available():
    summary = build_region_summary([
        {"region": "westeurope", "status": "Alternative SKU available", "quota_available": "yes", "sku_available": "Alternative", "az_support": "yes"}
    ], ["westeurope"])
    assert summary[0]["VM SKU available"] == "Alternative available"
    assert summary[0]["DR suitability"] == "Good candidate"


def test_best_region_outcome_treats_selected_scenarios_as_or():
    findings = [
        {"region": "westeurope", "scenario": "DR scenario", "resource_group": "rg", "resource_name": "vm1", "status": "Zones unavailable"},
        {"region": "westeurope", "scenario": "HA scenario", "resource_group": "rg", "resource_name": "vm1", "status": "Good candidate"},
        {"region": "westeurope", "scenario": "DR scenario", "resource_group": "rg", "resource_name": "vm2", "status": "Good candidate"},
        {"region": "westeurope", "scenario": "HA scenario", "resource_group": "rg", "resource_name": "vm2", "status": "SKU restricted"},
    ]
    outcome = best_region_outcome(findings, ["DR scenario", "HA scenario"])
    assert outcome["strong_fit"] is True
    assert outcome["good_candidates"] == 2
    assert outcome["matched_scenarios"] == ["DR scenario", "HA scenario"]


def test_rank_regions_prefers_best_or_match():
    findings = [
        {"region": "region-a", "scenario": "DR scenario", "resource_group": "rg", "resource_name": "vm1", "status": "SKU restricted"},
        {"region": "region-a", "scenario": "HA scenario", "resource_group": "rg", "resource_name": "vm1", "status": "Manual validation needed"},
        {"region": "region-b", "scenario": "DR scenario", "resource_group": "rg", "resource_name": "vm1", "status": "Good candidate"},
        {"region": "region-b", "scenario": "HA scenario", "resource_group": "rg", "resource_name": "vm1", "status": "Zones unavailable"},
    ]
    rankings = rank_regions(findings, ["region-a", "region-b"], ["DR scenario", "HA scenario"])
    assert rankings[0]["region"] == "region-b"
    assert rankings[0]["strong_fit"] is True


def test_build_scenario_recommendations_returns_one_table_per_scenario():
    findings = [
        {"region": "region-a", "scenario": "DR scenario", "resource_group": "rg", "resource_name": "vm1", "status": "Good candidate"},
        {"region": "region-a", "scenario": "HA scenario", "resource_group": "rg", "resource_name": "vm1", "status": "Zones unavailable"},
        {"region": "region-b", "scenario": "DR scenario", "resource_group": "rg", "resource_name": "vm1", "status": "Manual validation needed"},
        {"region": "region-b", "scenario": "HA scenario", "resource_group": "rg", "resource_name": "vm1", "status": "Good candidate"},
    ]
    recommendations = build_scenario_recommendations(findings, ["region-a", "region-b"], ["DR scenario", "HA scenario"])
    assert [item["scenario"] for item in recommendations] == ["DR scenario", "HA scenario"]
    assert recommendations[0]["recommended_region"] == "region-a"
    assert recommendations[1]["recommended_region"] == "region-b"


def test_compute_fleet_advisory_exact_sku_available():
    findings = apply_fleet_advisory_to_findings([{"region": "westeurope", "scenario": "Full migration", "resource_type": "microsoft.compute/virtualmachines", "resource_name": "vm1", "sku": "Standard_D2s_v5", "recommended_sku": "Standard_D2s_v5", "quota_available": "yes", "az_support": "Yes", "status": "Good candidate"}])
    assert findings[0]["fleet_readiness"] == "Ready"
    assert findings[0]["fleet_strategy"] == "Regular + Prioritized"
    assert findings[0]["fleet_candidate_sizes"] == "Standard_D2s_v5"


def test_compute_fleet_advisory_alternative_sku_available():
    findings = apply_fleet_advisory_to_findings([{"region": "westeurope", "scenario": "DR scenario", "resource_type": "microsoft.compute/virtualmachines", "resource_name": "vm1", "sku": "Standard_D2s_v5", "recommended_sku": "Standard_D2s_v4", "vm_alternatives": "Standard_D2s_v4, Standard_D4s_v4", "quota_available": "yes", "az_support": "Yes", "status": "Alternative SKU available"}])
    assert findings[0]["fleet_readiness"] == "Best effort"
    assert findings[0]["fleet_candidate_sizes"] == "Standard_D2s_v5, Standard_D2s_v4, Standard_D4s_v4"


def test_compute_fleet_advisory_quota_issue():
    findings = apply_fleet_advisory_to_findings([{"region": "westeurope", "scenario": "DR scenario", "resource_type": "microsoft.compute/virtualmachines", "resource_name": "vm1", "sku": "Standard_D2s_v5", "quota_available": "no", "az_support": "Yes", "status": "Needs quota increase"}])
    assert findings[0]["fleet_readiness"] == "Manual validation needed"
    assert findings[0]["fleet_quota_risk"] == "High"


def test_compute_fleet_advisory_zone_issue_for_ha():
    findings = apply_fleet_advisory_to_findings([{"region": "westeurope", "scenario": "HA scenario", "resource_type": "microsoft.compute/virtualmachines", "resource_name": "vm1", "sku": "Standard_D2s_v5", "quota_available": "yes", "az_support": "Partial", "status": "Zones unavailable"}])
    assert findings[0]["fleet_readiness"] == "Manual validation needed"
    assert findings[0]["fleet_zone_risk"] == "High"
    assert "Manual zone validation" in findings[0]["fleet_zone_policy"]


def test_compute_fleet_advisory_restricted_sku():
    findings = apply_fleet_advisory_to_findings([{"region": "westeurope", "scenario": "Full migration", "resource_type": "microsoft.compute/virtualmachines", "resource_name": "vm1", "sku": "Standard_D2s_v5", "quota_available": "yes", "az_support": "Yes", "status": "SKU restricted"}])
    assert findings[0]["fleet_readiness"] == "Blocked"
    assert "restricted" in findings[0]["fleet_notes"].lower()


def test_compute_fleet_advisory_unsupported_resource_type():
    findings = apply_fleet_advisory_to_findings([{"region": "westeurope", "scenario": "Full migration", "resource_type": "microsoft.storage/storageaccounts", "resource_name": "st1", "status": "Good candidate"}])
    assert findings[0]["fleet_readiness"] == "Not applicable"
    assert findings[0]["fleet_strategy"] == "Not applicable"


def test_compute_fleet_profile_is_advisory_only():
    advisory = build_compute_fleet_advisory([{"region": "westeurope", "scenario": "Full migration", "resource_type": "microsoft.compute/virtualmachines", "resource_name": "vm1", "sku": "Standard_D2s_v5", "recommended_sku": "Standard_D2s_v5", "quota_available": "yes", "az_support": "Yes", "status": "Good candidate"}])
    assert advisory["advisory_only"] is True
    assert advisory["does_not_deploy_or_reserve_capacity"] is True
    assert advisory["does_not_call_azure_write_apis"] is True
    assert "az deployment" not in advisory["example_bicep"].lower()
