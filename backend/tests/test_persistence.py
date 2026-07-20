import pytest
from app.repositories import RunRepository
from app.reporting import run_to_csv, run_to_json, run_to_markdown
from app.schemas import RunCreate

pytestmark = pytest.mark.asyncio


async def create_run(repo: RunRepository):
    return await repo.create(RunCreate(
        run_name="Unit test run",
        tenant_id="tenant-1",
        subscription_id="sub-1",
        resource_groups=["rg-a"],
        target_regions=["westeurope"],
        scenarios=["Full migration", "DR scenario"],
    ))


async def test_run_persistence_listing_detail_report_and_delete(session_factory):
    async with session_factory() as session:
        repo = RunRepository(session)
        run = await create_run(repo)
        await repo.save_results(
            run,
            {"resources": [{"name": "vm1"}], "count": 1},
            [{"region": "westeurope", "scenario": "DR scenario", "resource_group": "rg-a", "resource_type": "Virtual machines", "resource_name": "vm1", "sku": "Standard_D2s_v5", "status": "Good candidate", "recommendation": "Target region supports the VM SKU and Availability Zones."}],
            [{"Region": "westeurope", "VM SKU available": "Yes", "Quota available": "Yes", "AZ support": "Yes", "DR suitability": "Good candidate"}],
            ["warning sample"],
            [],
            {"formatVersion": "1.0", "compute_fleet_advisory": {"advisory_only": True, "summary": {"vm_findings": 1}, "profiles": [], "recommended_primary_strategy": "Regular + Prioritized"}},
        )
        runs = await repo.list()
        assert len(runs) == 1
        detail = await repo.get(run.id)
        assert detail is not None
        assert detail.source_inventory["count"] == 1
        assert "Good candidate" in run_to_json(detail)
        assert "resource_type" in run_to_csv(detail)
        assert "Region Summary" in run_to_markdown(detail)
        assert "Compute Fleet Advisory" in run_to_markdown(detail)
        assert await repo.delete(run.id) is True
        assert await repo.get(run.id) is None
