"""create assessment runs

Revision ID: 0001_create_assessment_runs
Revises:
Create Date: 2026-05-22
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_create_assessment_runs"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.create_table(
        "assessment_runs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("run_name", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("tenant_id", sa.String(length=80), nullable=False),
        sa.Column("subscription_id", sa.String(length=80), nullable=False),
        sa.Column("selected_resource_groups", json_type, nullable=False),
        sa.Column("selected_regions", json_type, nullable=False),
        sa.Column("selected_scenarios", json_type, nullable=False),
        sa.Column("source_inventory", json_type, nullable=False),
        sa.Column("findings", json_type, nullable=False),
        sa.Column("region_summary", json_type, nullable=False),
        sa.Column("errors", json_type, nullable=False),
        sa.Column("warnings", json_type, nullable=False),
        sa.Column("report_metadata", json_type, nullable=False),
        sa.Column("progress_message", sa.Text(), nullable=False),
        sa.Column("blockers_count", sa.Integer(), nullable=False),
        sa.Column("warnings_count", sa.Integer(), nullable=False),
        sa.Column("manual_validation_count", sa.Integer(), nullable=False),
    )
    op.create_index("ix_assessment_runs_status", "assessment_runs", ["status"])
    op.create_index("ix_assessment_runs_tenant_id", "assessment_runs", ["tenant_id"])
    op.create_index("ix_assessment_runs_subscription_id", "assessment_runs", ["subscription_id"])


def downgrade() -> None:
    op.drop_index("ix_assessment_runs_subscription_id", table_name="assessment_runs")
    op.drop_index("ix_assessment_runs_tenant_id", table_name="assessment_runs")
    op.drop_index("ix_assessment_runs_status", table_name="assessment_runs")
    op.drop_table("assessment_runs")
