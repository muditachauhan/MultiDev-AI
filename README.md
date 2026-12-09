# MultiDev AI

MultiDev AI is a multi-agent software engineering platform prototype. Its
Streamlit workspace presents the end-to-end workflow and specialist agent
capabilities. The current available feature is the Gemini-powered Planner
Agent, which converts software requirements into a structured engineering plan
covering assumptions, open questions, architecture, delivery phases, testing,
and risks.

The Planner Agent uses Gemini for language understanding and reasoning. Python
controls the prompt, validates the response structure, and formats the plan.
It does not yet create files, run code, or coordinate other agents.
The overview distinguishes available capabilities from roadmap items. Pages
marked **Planned** describe intended responsibilities and data flow; those
agents are not implemented in the current build.

## Requirements

- Python 3.10 or newer
- A Gemini API key with access to the configured model

## Setup on Windows

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and replace the placeholder value with your Gemini API key. Keep
`.env` private; it is excluded by `.gitignore`. You can change the model using
the `GEMINI_MODEL` setting in `.env`.

## Use the UI

```powershell
streamlit run app.py
```

Streamlit opens the project workspace in your browser. Use **Project Overview**
to see the full agent pipeline, then open **Planner Agent** to generate and
review a plan. The plan is grouped into tabs and can be downloaded as Markdown.

## Use the Planner Agent from the command line

Interactive mode:

```powershell
python main.py
```

Or pass a requirement directly and optionally save the plan as Markdown:

```powershell
python main.py "Build a library system where members can borrow and return books"
python main.py "Build a library system" --output plan.md
```

Requirements are sent to the Gemini API for processing. Do not include secrets
or private data in a requirement unless you are comfortable sending it to that
service.
