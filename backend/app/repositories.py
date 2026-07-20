from __future__ import annotations

from uuid import UUID
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from .models import AssessmentRun, now_utc
from .schemas import RunCreate


class RunRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, request: RunCreate) -> AssessmentRun:
        run = AssessmentRun(
            run_name=request.run_name,
            tenant_id=request.tenant_id,
            subscription_id=request.subscription_id,
            selected_resource_groups=request.resource_groups,
            selected_regions=request.target_regions,
            selected_scenarios=request.scenarios,
            report_metadata={
                "recommend_best_region": request.recommend_best_region,
                "candidate_regions": request.candidate_regions,
            },
        )
        self.session.add(run)
        await self.session.commit()
        await self.session.refresh(run)
        return run

    async def list(self) -> list[AssessmentRun]:
        result = await self.session.execute(select(AssessmentRun).order_by(AssessmentRun.created_at.desc()))
        return list(result.scalars().all())

    async def get(self, run_id: UUID) -> AssessmentRun | None:
        return await self.session.get(AssessmentRun, run_id)

    async def delete(self, run_id: UUID) -> bool:
        result = await self.session.execute(delete(AssessmentRun).where(AssessmentRun.id == run_id))
        await self.session.commit()
        return bool(result.rowcount)

    async def update_status(self, run: AssessmentRun, status: str, message: str) -> AssessmentRun:
        if status == "running" and run.started_at is None:
            run.started_at = now_utc()
        if status in {"completed", "failed", "cancelled"}:
            run.completed_at = now_utc()
        run.status = status
        run.progress_message = message
        await self.session.commit()
        await self.session.refresh(run)
        return run

    async def save_results(
        self,
        run: AssessmentRun,
        inventory: dict,
        findings: list[dict],
        region_summary: list[dict],
        warnings: list[str],
        errors: list[str],
        report_metadata: dict,
    ) -> AssessmentRun:
        run.source_inventory = inventory
        run.findings = findings
        run.region_summary = region_summary
        run.warnings = warnings
        run.errors = errors
        run.report_metadata = report_metadata
        run.blockers_count = sum(1 for item in findings if item.get("status") in {"Not suitable", "SKU restricted", "Unsupported resource type"})
        run.manual_validation_count = sum(1 for item in findings if item.get("status") == "Manual validation needed")
        run.warnings_count = len(warnings) + sum(1 for item in findings if item.get("status") in {"Needs quota increase", "Zones unavailable"})
        run.status = "completed"
        run.completed_at = now_utc()
        run.progress_message = "Assessment completed"
        await self.session.commit()
        await self.session.refresh(run)
        return run
