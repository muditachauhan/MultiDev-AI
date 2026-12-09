"""Quality assurance, test planning, and security review agent."""

from agents.base import AgentError, GeminiAgent
from agents.developer import _validate_artifact_paths, _validate_total_size
from agents.models import ArchitecturePlan, DeveloperOutput, ProjectPlan, QAOutput


class QAAgent(GeminiAgent):
    stage_name = "QA Agent"
    system_instruction = """
You are the Quality Assurance Agent. Review the requirement, plan, architecture,
and generated source files. Produce prioritized acceptance criteria, concrete
test cases, useful runnable test files where practical, security findings, and
unresolved issues. Do not say tests were run: this service only generates and
reviews files. Never modify application files. Clearly flag assumptions,
coverage gaps, or issues caused by missing implementation details.
""".strip()

    def review(
        self,
        requirement: str,
        plan: ProjectPlan,
        architecture: ArchitecturePlan,
        implementation: DeveloperOutput,
    ) -> QAOutput:
        result = self.generate(
            QAOutput,
            {
                "software_requirement": requirement,
                "approved_project_plan": plan.model_dump(),
                "approved_architecture": architecture.model_dump(),
                "generated_files": [file.model_dump() for file in implementation.files],
            },
        )
        _validate_artifact_paths(result.test_files, self.stage_name)
        _validate_total_size(result.test_files, self.stage_name)
        return result
