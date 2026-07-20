import uuid
from datetime import datetime, timezone
from sqlalchemy import DateTime, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import JSON


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


def json_type():
    return JSON().with_variant(JSONB, "postgresql")


class AssessmentRun(Base):
    __tablename__ = "assessment_runs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_name: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="queued", index=True, nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    subscription_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    selected_resource_groups: Mapped[list[str]] = mapped_column(json_type(), default=list, nullable=False)
    selected_regions: Mapped[list[str]] = mapped_column(json_type(), default=list, nullable=False)
    selected_scenarios: Mapped[list[str]] = mapped_column(json_type(), default=list, nullable=False)
    source_inventory: Mapped[dict] = mapped_column(json_type(), default=dict, nullable=False)
    findings: Mapped[list[dict]] = mapped_column(json_type(), default=list, nullable=False)
    region_summary: Mapped[list[dict]] = mapped_column(json_type(), default=list, nullable=False)
    errors: Mapped[list[str]] = mapped_column(json_type(), default=list, nullable=False)
    warnings: Mapped[list[str]] = mapped_column(json_type(), default=list, nullable=False)
    report_metadata: Mapped[dict] = mapped_column(json_type(), default=dict, nullable=False)
    progress_message: Mapped[str] = mapped_column(Text, default="Queued", nullable=False)
    blockers_count: Mapped[int] = mapped_column(default=0, nullable=False)
    warnings_count: Mapped[int] = mapped_column(default=0, nullable=False)
    manual_validation_count: Mapped[int] = mapped_column(default=0, nullable=False)
