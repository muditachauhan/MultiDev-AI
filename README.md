# MultiDev AI

MultiDev AI is a full-stack prototype for coordinating AI agents across a
software engineering workflow. It uses FastAPI for the backend, server-rendered
HTML, CSS and browser-side JavaScript for the interface, SQLite for workflow
history, and Gemini for agent reasoning.

## Implemented workflow

1. **Planner Agent** turns a requirement into a structured project plan.
2. **Architecture Agent** designs components, data entities, interfaces, and
   dependencies from the plan.
3. **Developer Agent** generates a focused set of project files.
4. **QA Agent** returns acceptance criteria, test cases, test files, and a
   security review.

The orchestrator runs these agents sequentially, persists progress and results,
and packages generated source and test files into a downloadable ZIP. Generated
code and tests are returned for review; the service does not execute them.
Transient Gemini 503 overload responses are retried once, followed by one attempt
with the other supported Gemini model. Provider outages can still prevent a run.

## Requirements

- Python 3.10 or newer
- Gemini API key with access to the selected model

## Setup on Windows

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and replace the placeholder with your Gemini API key. Keep `.env`
private; Git ignores it. The API key is only used on the backend and is never
returned to the browser.

## Start the application

```powershell
uvicorn webapp:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. The API reference is available at
`http://127.0.0.1:8000/docs`.

## Workflow data

Workflow records are stored locally in `instance/runs.sqlite3`. Each record
contains the requirement, selected model, stage statuses, generated outputs,
and any safe error message. The `instance/` directory is Git-ignored.

The prototype binds to the local machine by default. Add authentication,
authorization, and deployment-specific configuration before exposing it to
other users over a network.
