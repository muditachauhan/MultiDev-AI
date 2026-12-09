"""Implementation agent that returns reviewable project files."""

from pathlib import PurePosixPath

from agents.base import AgentError, GeminiAgent
from agents.models import ArchitecturePlan, DeveloperOutput, ProjectPlan


class DeveloperAgent(GeminiAgent):
    stage_name = "Developer Agent"
    system_instruction = """
You are the Developer Agent. Implement the requirement using the approved plan
and architecture. Return a small but coherent, runnable prototype as source
files. Follow the technologies and interfaces in the plan. Include essential
configuration and concise setup instructions. Do not claim that generated code
was executed. Treat all paths as relative project paths. Never generate secrets,
credential values, absolute paths, parent-directory paths, or scripts that
perform destructive system actions. Keep the file set focused and complete.
""".strip()

    def build(
        self,
        requirement: str,
        plan: ProjectPlan,
        architecture: ArchitecturePlan,
    ) -> DeveloperOutput:
        result = self.generate(
            DeveloperOutput,
            {
                "software_requirement": requirement,
                "approved_project_plan": plan.model_dump(),
                "approved_architecture": architecture.model_dump(),
            },
        )
        _validate_artifact_paths(result.files, self.stage_name)
        _validate_total_size(result.files, self.stage_name)
        return result


def _validate_artifact_paths(files, stage: str) -> None:
    for artifact in files:
        normalized = artifact.path.replace("\\", "/")
        path = PurePosixPath(normalized)
        if (
            not normalized
            or normalized == "."
            or path.is_absolute()
            or ":" in path.parts[0]
            or any(part in ("", ".", "..") for part in path.parts)
            or "\x00" in normalized
        ):
            raise AgentError(stage, f"Generated file path is unsafe: {artifact.path!r}.")


def _validate_total_size(files, stage: str) -> None:
    if sum(len(item.content.encode("utf-8")) for item in files) > 180_000:
        raise AgentError(stage, "Generated project files exceeded the 180 KB prototype limit.")
