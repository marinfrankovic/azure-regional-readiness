from azure.core.exceptions import AzureError, HttpResponseError
from azure.identity import DefaultAzureCredential
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.quota import QuotaMgmtClient
from azure.mgmt.resource import ResourceManagementClient, SubscriptionClient
from azure.mgmt.resourcegraph import ResourceGraphClient
from azure.mgmt.resourcegraph.models import QueryRequest
from .auth import StaticBearerCredential
from .schemas import ResourceGroupInfo, RegionInfo, SubscriptionInfo


SUPPORTED_RESOURCE_TYPES = {
    "microsoft.compute/virtualmachines": "Virtual machines",
    "microsoft.compute/virtualmachinescalesets": "VM scale sets",
    "microsoft.compute/disks": "Disks",
    "microsoft.network/virtualnetworks": "VNets/subnets",
    "microsoft.network/publicipaddresses": "Public IPs",
    "microsoft.network/loadbalancers": "Load balancers",
    "microsoft.network/applicationgateways": "Application gateways",
    "microsoft.network/natgateways": "NAT gateways",
    "microsoft.storage/storageaccounts": "Storage accounts",
    "microsoft.sql/servers": "Azure SQL",
    "microsoft.keyvault/vaults": "Key Vault",
    "microsoft.app/containerapps": "Container Apps",
    "microsoft.containerservice/managedclusters": "AKS",
    "microsoft.web/sites": "App Service / Functions",
    "microsoft.network/privateendpoints": "Private endpoints",
    "microsoft.recoveryservices/vaults": "Recovery Services vaults",
}


def normalize_region_name(region: str | None) -> str:
    return (region or "").replace(" ", "").lower()


def parse_float(value: object) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None


def parse_bool(value: object) -> bool | None:
    if value is None:
        return None
    normalized = str(value).strip().lower()
    if normalized in {"true", "yes", "1"}:
        return True
    if normalized in {"false", "no", "0"}:
        return False
    return None


def infer_vm_family(sku_name: str | None) -> str | None:
    if not sku_name:
        return None
    normalized = sku_name.replace("Standard_", "").split("_")[0]
    letters = "".join(ch for ch in normalized if ch.isalpha())
    return f"standard{letters}family" if letters else None


def sku_series_key(sku_name: str | None) -> str:
    if not sku_name:
        return ""
    normalized = sku_name.replace("Standard_", "").split("_")[0].lower()
    return "".join(ch for ch in normalized if ch.isalpha())


def sku_generation(sku_name: str | None) -> int | None:
    if not sku_name:
        return None
    suffix = sku_name.lower().split("_v")[-1]
    digits = "".join(ch for ch in suffix if ch.isdigit())
    return int(digits) if digits else None


def region_zones(sku, region: str) -> list[str]:
    target = normalize_region_name(region)
    for info in sku.location_info or []:
        location = normalize_region_name(getattr(info, "location", None))
        if location == target:
            return list(getattr(info, "zones", None) or [])
    return []


def region_restrictions(sku, region: str) -> list[dict]:
    target = normalize_region_name(region)
    restrictions = []
    for restriction in sku.restrictions or []:
        data = restriction.as_dict()
        if target in str(data).replace(" ", "").lower():
            restrictions.append(data)
    return restrictions


def sku_profile(sku) -> dict:
    capabilities = {cap.name: cap.value for cap in (sku.capabilities or [])}
    return {
        "name": sku.name,
        "family": infer_vm_family(sku.name),
        "series_key": sku_series_key(sku.name),
        "generation": sku_generation(sku.name),
        "vcpus": parse_float(capabilities.get("vCPUs") or capabilities.get("vCPUsAvailable")),
        "memory_gb": parse_float(capabilities.get("MemoryGB")),
        "premium_io": parse_bool(capabilities.get("PremiumIO")),
        "architecture": capabilities.get("CpuArchitectureType") or capabilities.get("Architecture"),
        "capabilities": capabilities,
    }


def location_signal(sku, region: str) -> dict:
    normalized_region = normalize_region_name(region)
    location_match = normalized_region in {normalize_region_name(loc) for loc in (sku.locations or [])}
    restrictions = region_restrictions(sku, region)
    return {
        "available": location_match and not restrictions,
        "restricted": bool(restrictions),
        "zones": region_zones(sku, region),
    }


def alternative_score(source: dict, candidate: dict, candidate_signal: dict) -> tuple[int, str, list[str]] | None:
    source_vcpus = source.get("vcpus")
    source_memory = source.get("memory_gb")
    candidate_vcpus = candidate.get("vcpus")
    candidate_memory = candidate.get("memory_gb")
    if not candidate_signal.get("available") or not source_vcpus or not source_memory or not candidate_vcpus or not candidate_memory:
        return None
    if candidate_vcpus < source_vcpus or candidate_memory < source_memory:
        return None
    if candidate_vcpus > max(source_vcpus * 2, source_vcpus + 4):
        return None
    if candidate_memory > max(source_memory * 2, source_memory + 8):
        return None
    if source.get("premium_io") is True and candidate.get("premium_io") is not True:
        return None
    if source.get("architecture") and candidate.get("architecture") and source.get("architecture") != candidate.get("architecture"):
        return None

    same_family = source.get("series_key") == candidate.get("series_key")
    source_generation = source.get("generation") or 0
    candidate_generation = candidate.get("generation") or 0
    generation_delta = candidate_generation - source_generation if source_generation and candidate_generation else 99
    vcpu_delta = candidate_vcpus - source_vcpus
    memory_delta = candidate_memory - source_memory
    base = 1000 if same_family else 700
    if generation_delta == 0:
        generation_score = 120
        match_type = "same generation equivalent"
    elif generation_delta in {-1, -2}:
        generation_score = 110 - abs(generation_delta) * 5
        match_type = f"generation {generation_delta} equivalent"
    elif generation_delta > 0:
        generation_score = 85 - min(generation_delta, 4) * 5
        match_type = f"newer generation +{generation_delta}"
    else:
        generation_score = 70 - min(abs(generation_delta), 6) * 5
        match_type = f"older generation {generation_delta}"
    fit_penalty = int(vcpu_delta * 20 + memory_delta * 4)
    zone_bonus = 20 if candidate_signal.get("zones") else 0
    reasons = [
        "same VM family" if same_family else "different compatible VM family",
        match_type,
        f"vCPU fit {source_vcpus:g}->{candidate_vcpus:g}",
        f"memory fit {source_memory:g}->{candidate_memory:g} GiB",
    ]
    if candidate_signal.get("zones"):
        reasons.append("zone support available")
    if source.get("premium_io") is True:
        reasons.append("Premium IO compatible")
    if source.get("architecture") and candidate.get("architecture"):
        reasons.append(f"architecture match {candidate.get('architecture')}")
    return base + generation_score + zone_bonus - fit_penalty, match_type, reasons


def build_alternatives(source: dict, candidates: list[dict], region: str, sku_objects: dict[str, object]) -> list[dict]:
    alternatives = []
    for candidate in candidates:
        if candidate.get("name") == source.get("name"):
            continue
        candidate_sku = sku_objects.get(str(candidate.get("name", "")).lower())
        if not candidate_sku:
            continue
        signal = location_signal(candidate_sku, region)
        scored = alternative_score(source, candidate, signal)
        if not scored:
            continue
        score, match_type, reasons = scored
        alternatives.append({
            "name": candidate.get("name"),
            "family": candidate.get("family"),
            "vcpus": candidate.get("vcpus"),
            "memory_gb": candidate.get("memory_gb"),
            "generation": candidate.get("generation"),
            "match_type": match_type,
            "score": score,
            "zones": signal.get("zones", []),
            "selection_reasons": reasons,
        })
    return sorted(alternatives, key=lambda item: item["score"], reverse=True)[:5]


def credential_from_token(token: str | None = None):
    if token:
        return StaticBearerCredential(token)
    return DefaultAzureCredential(exclude_interactive_browser_credential=True)


async def list_subscriptions(token: str | None = None) -> list[SubscriptionInfo]:
    credential = credential_from_token(token)
    client = SubscriptionClient(credential)
    subscriptions = []
    try:
        for sub in client.subscriptions.list():
            subscriptions.append(SubscriptionInfo(subscription_id=sub.subscription_id, display_name=sub.display_name or sub.subscription_id, state=str(sub.state)))
    except AzureError as exc:
        raise RuntimeError(f"Unable to list subscriptions. Check tenant access and Reader permissions. {exc}") from exc
    return subscriptions


async def list_resource_groups(subscription_id: str, token: str | None = None) -> list[ResourceGroupInfo]:
    credential = credential_from_token(token)
    client = ResourceManagementClient(credential, subscription_id)
    try:
        return [ResourceGroupInfo(name=rg.name, location=rg.location) for rg in client.resource_groups.list()]
    except AzureError as exc:
        raise RuntimeError(f"Unable to list resource groups for subscription {subscription_id}. {exc}") from exc


async def list_regions(subscription_id: str, token: str | None = None) -> list[RegionInfo]:
    credential = credential_from_token(token)
    client = SubscriptionClient(credential)
    try:
        regions = client.subscriptions.list_locations(subscription_id)
        return [RegionInfo(name=item.name, display_name=item.display_name or item.name) for item in regions if item.name]
    except AzureError as exc:
        raise RuntimeError(f"Unable to list Azure regions. {exc}") from exc


async def discover_resources(subscription_id: str, resource_groups: list[str], token: str | None = None) -> dict:
    credential = credential_from_token(token)
    client = ResourceGraphClient(credential)
    groups = ",".join([f"'{rg.lower()}'" for rg in resource_groups])
    query = f"""
    Resources
    | where subscriptionId =~ '{subscription_id}'
    | where tolower(resourceGroup) in ({groups})
    | project id, name, type=tolower(type), location, resourceGroup, sku=coalesce(tostring(sku.name), tostring(properties.hardwareProfile.vmSize), ''), properties
    """
    request = QueryRequest(subscriptions=[subscription_id], query=query)
    try:
        result = client.resources(request)
        rows = result.data or []
    except AzureError as exc:
        raise RuntimeError(f"Azure Resource Graph query failed. {exc}") from exc

    resources = list(rows)
    by_type: dict[str, int] = {}
    for resource in resources:
        by_type[resource.get("type", "unknown")] = by_type.get(resource.get("type", "unknown"), 0) + 1
    return {"resources": resources, "count": len(resources), "by_type": by_type}


async def get_compute_sku_signals(subscription_id: str, regions: list[str], skus: list[str], token: str | None = None) -> dict[str, dict]:
    credential = credential_from_token(token)
    client = ComputeManagementClient(credential, subscription_id)
    wanted = {sku.lower() for sku in skus if sku}
    signals: dict[str, dict] = {region: {} for region in regions}
    if not wanted:
        return signals
    try:
        sku_objects: dict[str, object] = {}
        profiles: list[dict] = []
        requested_profiles: dict[str, dict] = {}
        for sku in client.resource_skus.list(filter="resourceType eq 'virtualMachines'"):
            sku_name = (sku.name or "").lower()
            if not sku_name:
                continue
            profile = sku_profile(sku)
            sku_objects[sku_name] = sku
            profiles.append(profile)
            if sku_name in wanted:
                requested_profiles[sku_name] = profile

        for sku_name, source_profile in requested_profiles.items():
            sku = sku_objects[sku_name]
            for region in regions:
                signal = location_signal(sku, region)
                alternatives = build_alternatives(source_profile, profiles, region, sku_objects)
                signals.setdefault(region, {})[source_profile["name"]] = {
                    **signal,
                    "family": source_profile.get("family"),
                    "vcpus": source_profile.get("vcpus"),
                    "memory_gb": source_profile.get("memory_gb"),
                    "generation": source_profile.get("generation"),
                    "capabilities": source_profile.get("capabilities", {}),
                    "best_alternative": alternatives[0] if alternatives else None,
                    "alternatives": alternatives,
                }
    except AzureError as exc:
        for region in regions:
            signals.setdefault(region, {})["_error"] = f"Compute Resource SKUs API failed: {exc}"
    return signals


async def get_quota_signal(subscription_id: str, region: str, sku_family: str | None, token: str | None = None) -> dict:
    if not sku_family:
        return {"status": "manual", "message": "VM family could not be inferred for quota check."}
    credential = credential_from_token(token)
    client = QuotaMgmtClient(credential)
    scope = f"subscriptions/{subscription_id}/providers/Microsoft.Compute/locations/{region}"
    try:
        quotas = client.quota.list(scope, filter=f"resourceName eq '{sku_family}'")
        for quota in quotas:
            properties = quota.properties
            limit = getattr(getattr(properties, "limit", None), "value", None)
            usage = getattr(getattr(properties, "current_value", None), "value", None)
            if limit is not None and usage is not None:
                return {"status": "yes" if usage < limit else "no", "limit": limit, "usage": usage}
        return {"status": "manual", "message": "Quota API returned no matching VM family quota."}
    except HttpResponseError as exc:
        return {"status": "manual", "message": f"Quota API did not expose data for {region}: {exc.message}"}
    except AzureError as exc:
        return {"status": "manual", "message": f"Quota API failed for {region}: {exc}"}
