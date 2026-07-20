from typing import Any
from azure.mgmt.quota import QuotaMgmtClient
from .azure_clients import StaticBearerCredential


class QuotaSignalClient:
    def __init__(self, bearer_token: str, subscription_id: str):
        self.client = QuotaMgmtClient(StaticBearerCredential(bearer_token), subscription_id)
        self.subscription_id = subscription_id

    async def compute_quota_signal(self, region: str, family: str | None) -> dict[str, Any]:
        if not family:
            return {"available": "Manual validation needed", "message": "VM family could not be inferred"}
        try:
            scope = f"subscriptions/{self.subscription_id}/providers/Microsoft.Compute/locations/{region}"
            usages = list(self.client.usages.list(scope=scope))
            for usage in usages:
                name = getattr(getattr(usage, "name", None), "value", "") or ""
                if family.lower() in name.lower():
                    limit = getattr(usage, "limit", None)
                    current = getattr(usage, "current_value", None)
                    if limit is None or current is None:
                        return {"available": "Manual validation needed", "message": "Quota API returned incomplete limit data"}
                    return {"available": "Yes" if current < limit else "No", "message": f"{current} of {limit} used for {name}"}
            return {"available": "Manual validation needed", "message": "Quota family not exposed by Quota API"}
        except Exception as exc:
            return {"available": "Manual validation needed", "message": f"Quota API failed: {exc}"}
