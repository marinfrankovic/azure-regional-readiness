from typing import Any
from azure.mgmt.compute import ComputeManagementClient
from .azure_clients import StaticBearerCredential


class SkuAvailabilityClient:
    def __init__(self, bearer_token: str, subscription_id: str):
        self.client = ComputeManagementClient(StaticBearerCredential(bearer_token), subscription_id)

    async def vm_sku_signal(self, vm_size: str | None, region: str) -> dict[str, Any]:
        if not vm_size:
            return {"available": "Manual validation needed", "zones": "Partial", "restrictions": ["VM size missing from inventory"]}
        try:
            for sku in self.client.resource_skus.list(filter=f"location eq '{region}'"):
                if sku.resource_type.lower() == "virtualmachines" and sku.name.lower() == vm_size.lower():
                    restrictions = [r.reason_code for r in (sku.restrictions or [])]
                    has_zones = bool(getattr(sku, "location_info", None) and any(li.zones for li in sku.location_info or []))
                    return {
                        "available": "Restricted" if restrictions else "Yes",
                        "zones": "Yes" if has_zones else "No",
                        "restrictions": restrictions,
                    }
            return {"available": "No", "zones": "No", "restrictions": ["SKU not returned for target region"]}
        except Exception as exc:
            return {"available": "Manual validation needed", "zones": "Partial", "restrictions": [f"Compute SKU API failed: {exc}"]}
