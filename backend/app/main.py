from pathlib import Path
from uuid import UUID
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncSession
from .auth import authenticate_local_user, require_app_user, verify_session_token
from .azure_clients import list_regions, list_resource_groups, list_subscriptions
from .config import get_settings
from .database import AsyncSessionLocal, get_session
from .jobs import execute_run
from .repositories import RunRepository
from .reporting import run_to_csv, run_to_json, run_to_markdown
from .schemas import JobStatus, LoginRequest, LoginResponse, RunCreate, RunDetail, RunListResponse, RunSummary

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest) -> LoginResponse:
    token = authenticate_local_user(request.username, request.password)
    return LoginResponse(token=token, username=request.username)


@app.get("/api/azure/subscriptions")
async def subscriptions(_: str = Depends(require_app_user)):
    try:
        return {"subscriptions": await list_subscriptions()}
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/azure/subscriptions/{subscription_id}/resource-groups")
async def resource_groups(subscription_id: str, _: str = Depends(require_app_user)):
    try:
        return {"resourceGroups": await list_resource_groups(subscription_id)}
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/azure/subscriptions/{subscription_id}/regions")
async def regions(subscription_id: str, _: str = Depends(require_app_user)):
    try:
        return {"regions": await list_regions(subscription_id)}
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/runs", response_model=RunDetail, status_code=status.HTTP_202_ACCEPTED)
async def create_run(
    request: RunCreate,
    background_tasks: BackgroundTasks,
    _: str = Depends(require_app_user),
    session: AsyncSession = Depends(get_session),
):
    if not request.resource_groups:
        raise HTTPException(status_code=400, detail="Select at least one resource group")
    if not request.target_regions:
        raise HTTPException(status_code=400, detail="Select at least one target region")
    if not request.scenarios:
        raise HTTPException(status_code=400, detail="Select at least one scenario")
    repo = RunRepository(session)
    run = await repo.create(request)
    background_tasks.add_task(execute_run, AsyncSessionLocal, run.id)
    return RunDetail.model_validate(run)


@app.get("/api/runs", response_model=RunListResponse)
async def runs(_: str = Depends(require_app_user), session: AsyncSession = Depends(get_session)) -> RunListResponse:
    repo = RunRepository(session)
    return RunListResponse(runs=[RunSummary.model_validate(run) for run in await repo.list()])


@app.get("/api/runs/{run_id}", response_model=RunDetail)
async def run_detail(run_id: UUID, _: str = Depends(require_app_user), session: AsyncSession = Depends(get_session)) -> RunDetail:
    run = await RunRepository(session).get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunDetail.model_validate(run)


@app.get("/api/runs/{run_id}/status", response_model=JobStatus)
async def run_status(run_id: UUID, _: str = Depends(require_app_user), session: AsyncSession = Depends(get_session)) -> JobStatus:
    run = await RunRepository(session).get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return JobStatus(id=run.id, status=run.status, progress_message=run.progress_message, blockers_count=run.blockers_count, warnings_count=run.warnings_count, manual_validation_count=run.manual_validation_count)


@app.delete("/api/runs/{run_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_run(run_id: UUID, _: str = Depends(require_app_user), session: AsyncSession = Depends(get_session)) -> Response:
    deleted = await RunRepository(session).delete(run_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Run not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/api/runs/{run_id}/export/{format_name}")
async def export_run(run_id: UUID, format_name: str, app_token: str = Query(default=""), session: AsyncSession = Depends(get_session)):
    if not app_token:
        raise HTTPException(status_code=401, detail="App session token is required for export")
    verify_session_token(app_token)
    run = await RunRepository(session).get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    if format_name == "json":
        return Response(run_to_json(run), media_type="application/json", headers={"Content-Disposition": f"attachment; filename={run.id}.json"})
    if format_name == "csv":
        return Response(run_to_csv(run), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={run.id}.csv"})
    if format_name == "markdown":
        return Response(run_to_markdown(run), media_type="text/markdown", headers={"Content-Disposition": f"attachment; filename={run.id}.md"})
    raise HTTPException(status_code=400, detail="Supported export formats are csv, json, and markdown")


frontend_dist = Path(settings.frontend_dist).resolve()
if frontend_dist.exists():
    app.mount("/assets", StaticFiles(directory=frontend_dist / "assets"), name="assets")

    @app.get("/{path:path}")
    async def spa(path: str):
        target = frontend_dist / path
        if target.is_file():
            return FileResponse(target)
        return FileResponse(frontend_dist / "index.html")
else:
    @app.get("/", response_class=PlainTextResponse)
    async def no_frontend() -> str:
        return "Frontend has not been built yet. Run npm --prefix frontend run build."
