"""Architecture design agent."""

from agents.base import GeminiAgent
from agents.models import ArchitecturePlan, ProjectPlan


class ArchitectAgent(GeminiAgent):
    stage_name = "Architecture Agent"
    system_instruction = """
You are the Architecture Agent. Translate the requirement and approved project
plan into a coherent, practical system architecture. Define components,
responsibilities, dependencies, interfaces, data entities, design decisions, and
technical risks. Keep the design proportionate to the project and avoid adding
unrequested technologies. Do not write application code.
""".strip()

    def design(self, requirement: str, plan: ProjectPlan) -> ArchitecturePlan:
        return self.generate(
            ArchitecturePlan,
            {"software_requirement": requirement, "approved_project_plan": plan.model_dump()},
        )
