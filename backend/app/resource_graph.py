from typing import Any
from azure.mgmt.resource import ResourceManagementClient, SubscriptionClient
from azure.mgmt.resourcegraph import ResourceGraphClient
from azure.mgmt.resourcegraph.models import QueryRequest
from .azure_clients import StaticBearerCredential


class AzureScanner:
    def __init__(self, bearer_token: str, subscription_id: str | None = None):
        credential = StaticBearerCredential(bearer_token)
        self.credential = credential
        self.subscription_id = subscription_id
        self.subscription_client = SubscriptionClient(credential)
        self.resource_client = ResourceManagementClient(credential, subscription_id) if subscription_id else None
        self.graph_client = ResourceGraphClient(credential)

    async def list_subscriptions(self) -> list[dict[str, Any]]:
        return [
            {
                "subscription_id": item.subscription_id,
                "display_name": item.display_name or item.subscription_id,
                "state": str(item.state) if item.state else None,
            }
            for item in self.subscription_client.subscriptions.list()
        ]

    async def list_resource_groups(self) -> list[dict[str, Any]]:
        if self.resource_client is None:
            return []
        return [{"name": item.name, "location": item.location} for item in self.resource_client.resource_groups.list()]

    async def list_regions(self) -> list[dict[str, str]]:
        if self.subscription_id is None:
            return []
        locations = self.subscription_client.subscriptions.list_locations(self.subscription_id)
        return [{"name": item.name, "display_name": item.display_name or item.name} for item in locations]

    async def inventory(self, resource_groups: list[str]) -> dict[str, Any]:
        clauses = [f"resourceGroup =~ '{name}'" for name in resource_groups]
        rg_filter = " or ".join(clauses) or "true"
        query = f"""
        Resources
        | where subscriptionId == '{self.subscription_id}'
        | where {rg_filter}
        | project id, name, type, location, resourceGroup, sku=tostring(sku.name), kind, properties
        """
        request = QueryRequest(subscriptions=[self.subscription_id], query=query)
        response = self.graph_client.resources(request)
        data = response.data if isinstance(response.data, list) else []
        return {"resources": data, "count": len(data), "resourceGroups": resource_groups}
