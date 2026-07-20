from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from .assessment import run_assessment
from .repositories import RunRepository


async def execute_run(session_factory: async_sessionmaker[AsyncSession], run_id: UUID) -> None:
    async with session_factory() as session:
        repo = RunRepository(session)
        run = await repo.get(run_id)
        if run is None:
            return
        try:
            await repo.update_status(run, "running", "Discovering resources with Azure Resource Graph")
            result = await run_assessment(
                run.subscription_id,
                run.selected_resource_groups,
                run.selected_regions,
                run.selected_scenarios,
                recommend_best_region=bool(run.report_metadata.get("recommend_best_region")),
                candidate_regions=list(run.report_metadata.get("candidate_regions") or []),
            )
            await repo.save_results(run, result["inventory"], result["findings"], result["region_summary"], result["warnings"], result["errors"], result["report_metadata"])
        except Exception as exc:
            run.errors = [*run.errors, str(exc)]
            await repo.update_status(run, "failed", str(exc))
