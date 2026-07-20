from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    username: str


class SubscriptionInfo(BaseModel):
    subscription_id: str
    display_name: str
    state: str | None = None


class ResourceGroupInfo(BaseModel):
    name: str
    location: str | None = None


class RegionInfo(BaseModel):
    name: str
    display_name: str


class RunCreate(BaseModel):
    run_name: str = Field(min_length=1, max_length=200)
    tenant_id: str
    subscription_id: str
    resource_groups: list[str]
    target_regions: list[str]
    scenarios: list[str]
    recommend_best_region: bool = False
    candidate_regions: list[str] = Field(default_factory=list)


class RunSummary(BaseModel):
    id: UUID
    run_name: str
    created_at: datetime
    tenant_id: str
    subscription_id: str
    selected_resource_groups: list[str]
    selected_regions: list[str]
    selected_scenarios: list[str]
    status: str
    blockers_count: int
    warnings_count: int
    manual_validation_count: int

    class Config:
        from_attributes = True


class RunDetail(RunSummary):
    started_at: datetime | None
    completed_at: datetime | None
    source_inventory: dict
    findings: list[dict]
    region_summary: list[dict]
    errors: list[str]
    warnings: list[str]
    report_metadata: dict
    progress_message: str

    class Config:
        from_attributes = True


class RunListResponse(BaseModel):
    runs: list[RunSummary]


class JobStatus(BaseModel):
    id: UUID
    status: str
    progress_message: str
    blockers_count: int
    warnings_count: int
    manual_validation_count: int
