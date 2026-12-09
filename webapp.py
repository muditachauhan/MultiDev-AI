"""FastAPI application serving the MultiDev AI workspace and workflow API."""

import json
import uuid
from io import BytesIO
from pathlib import Path, PurePosixPath
import zipfile

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, field_validator

from database import RunStore
from orchestrator import ProjectOrchestrator


PROJECT_ROOT = Path(__file__).resolve().parent
MODEL_OPTIONS = {
    "gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite",
    "gemini-3.8-flash": "Gemini 3.8 Flash",
}
STAGE_NAMES = {
    "planner": "Planner Agent",
    "architect": "Architecture Agent",
    "developer": "Developer Agent",
    "qa": "QA Agent",
}

load_dotenv()
store = RunStore()
orchestrator = ProjectOrchestrator(store)
app = FastAPI(
    title="MultiDev AI",
    version="0.1.0",
    description="A four-agent software planning and generation prototype.",
)
app.mount("/static", StaticFiles(directory=PROJECT_ROOT / "static"), name="static")
templates = Jinja2Templates(directory=PROJECT_ROOT / "templates")


class CreateRunRequest(BaseModel):
    requirement: str = Field(min_length=1, max_length=20_000)
    model: str = "gemini-3.5-flash-lite"

    @field_validator("requirement")
    @classmethod
    def requirement_must_have_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Enter a software requirement before starting a workflow.")
        return value

    @field_validator("model")
    @classmethod
    def model_must_be_supported(cls, value: str) -> str:
        if value not in MODEL_OPTIONS:
            raise ValueError("Select one of the supported Gemini models.")
        return value


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {"model_options": MODEL_OPTIONS})


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "MultiDev AI", "agents": 4}


@app.get("/api/agents")
def agents():
    return {
        "agents": [
            {"id": key, "name": label, "status": "available"}
            for key, label in STAGE_NAMES.items()
        ]
    }


@app.post("/api/runs", status_code=202)
def create_run(payload: CreateRunRequest, background_tasks: BackgroundTasks):
    run_id = str(uuid.uuid4())
    run = store.create(run_id, payload.requirement, payload.model)
    background_tasks.add_task(
        orchestrator.run,
        run_id,
        payload.requirement,
        payload.model,
    )
    return run


@app.get("/api/runs")
def recent_runs(limit: int = Query(default=20, ge=1, le=100)):
    return {"runs": store.list_recent(limit)}


@app.get("/api/runs/{run_id}")
def get_run(run_id: str):
    run = store.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Workflow run not found.")
    return run


@app.get("/api/runs/{run_id}/download")
def download_project(run_id: str):
    run = store.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Workflow run not found.")
    if run["status"] != "completed":
        raise HTTPException(status_code=409, detail="The workflow has not completed yet.")

    results = run["results"]
    generated_files = results.get("developer", {}).get("files", [])
    generated_tests = results.get("qa", {}).get("test_files", [])
    files = {}
    for artifact in [*generated_files, *generated_tests]:
        safe_path = _safe_zip_path(artifact.get("path", ""))
        files[safe_path] = artifact.get("content", "")

    plan = results.get("planner", {})
    qa = results.get("qa", {})
    files.setdefault("docs/project-plan.json", _json_text(plan))
    files.setdefault("docs/qa-review.json", _json_text(qa))

    archive = BytesIO()
    with zipfile.ZipFile(archive, mode="w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for relative_path, content in files.items():
            bundle.writestr(relative_path, content)
    archive.seek(0)

    filename = f"multidev-project-{run_id[:8]}.zip"
    return StreamingResponse(
        archive,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _safe_zip_path(path_text: str) -> str:
    normalized = path_text.replace("\\", "/")
    path = PurePosixPath(normalized)
    if (
        not normalized
        or normalized == "."
        or path.is_absolute()
        or ":" in path.parts[0]
        or any(part in ("", ".", "..") for part in path.parts)
        or "\x00" in normalized
    ):
        raise HTTPException(status_code=422, detail="Generated output contains an unsafe file path.")
    return str(path)


def _json_text(value: dict) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False)
