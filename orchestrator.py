"""Sequential four-agent project workflow."""

from agents.architect import ArchitectAgent
from agents.base import AgentError, create_gemini_client
from agents.developer import DeveloperAgent
from agents.planner import PlannerAgent
from agents.qa import QAAgent
from database import RunStore


class ProjectOrchestrator:
    def __init__(self, store: RunStore | None = None):
        self.store = store or RunStore()

    def run(self, run_id: str, requirement: str, model: str) -> None:
        current_key = None
        results = {}
        stages = {
            "planner": {"label": "Planner Agent", "status": "pending"},
            "architect": {"label": "Architecture Agent", "status": "pending"},
            "developer": {"label": "Developer Agent", "status": "pending"},
            "qa": {"label": "QA Agent", "status": "pending"},
        }

        try:
            client = create_gemini_client()
            agents = {
                "planner": PlannerAgent(client=client, model=model),
                "architect": ArchitectAgent(client=client, model=model),
                "developer": DeveloperAgent(client=client, model=model),
                "qa": QAAgent(client=client, model=model),
            }
            self.store.update(run_id, status="running", stages=stages)

            current_key = "planner"
            stages[current_key]["status"] = "running"
            self.store.update(run_id, current_stage=current_key, stages=stages)
            plan = agents["planner"].create_plan(requirement)
            results["planner"] = plan.model_dump(mode="json")
            stages[current_key]["status"] = "completed"
            self.store.update(run_id, stages=stages, results=results)

            current_key = "architect"
            stages[current_key]["status"] = "running"
            self.store.update(run_id, current_stage=current_key, stages=stages)
            architecture = agents["architect"].design(requirement, plan)
            results["architect"] = architecture.model_dump(mode="json")
            stages[current_key]["status"] = "completed"
            self.store.update(run_id, stages=stages, results=results)

            current_key = "developer"
            stages[current_key]["status"] = "running"
            self.store.update(run_id, current_stage=current_key, stages=stages)
            implementation = agents["developer"].build(requirement, plan, architecture)
            results["developer"] = implementation.model_dump(mode="json")
            stages[current_key]["status"] = "completed"
            self.store.update(run_id, stages=stages, results=results)

            current_key = "qa"
            stages[current_key]["status"] = "running"
            self.store.update(run_id, current_stage=current_key, stages=stages)
            qa_review = agents["qa"].review(requirement, plan, architecture, implementation)
            results["qa"] = qa_review.model_dump(mode="json")
            stages[current_key]["status"] = "completed"
            self.store.update(
                run_id,
                status="completed",
                current_stage=None,
                stages=stages,
                results=results,
                error=None,
            )
        except AgentError as exc:
            if current_key:
                stages[current_key]["status"] = "failed"
            if exc.stage == "configuration":
                error = str(exc)
            elif exc.status_code == 503:
                error = f"{exc.stage}: {exc}"
            else:
                error = f"{exc.stage}: {exc}"
            self.store.update(
                run_id,
                status="failed",
                current_stage=None,
                stages=stages,
                results=results,
                error=error,
            )
        except Exception:
            if current_key:
                stages[current_key]["status"] = "failed"
            self.store.update(
                run_id,
                status="failed",
                current_stage=None,
                stages=stages,
                results=results,
                error="The workflow stopped unexpectedly. Review the latest stage and retry.",
            )
