"""Validated input and output contracts shared by the software agents."""

from pydantic import BaseModel, Field


class PlanComponent(BaseModel):
    name: str
    responsibility: str
    depends_on: list[str]


class PlanPhase(BaseModel):
    name: str
    tasks: list[str]


class ProjectPlan(BaseModel):
    title: str
    overview: str
    assumptions: list[str]
    clarifying_questions: list[str]
    functional_requirements: list[str]
    non_functional_requirements: list[str]
    components: list[PlanComponent]
    implementation_phases: list[PlanPhase]
    testing_strategy: list[str]
    risks: list[str]

    def to_markdown(self) -> str:
        sections = [f"# {self.title}", "", self.overview]
        for title, items in (
            ("Assumptions", self.assumptions),
            ("Questions to clarify", self.clarifying_questions),
            ("Functional requirements", self.functional_requirements),
            ("Non-functional requirements", self.non_functional_requirements),
        ):
            sections.extend(["", f"## {title}"])
            sections.extend(f"- {item}" for item in items or ["None identified."])

        sections.extend(["", "## Proposed components"])
        for component in self.components:
            dependencies = ", ".join(component.depends_on) or "None"
            sections.append(
                f"- **{component.name}:** {component.responsibility} "
                f"(depends on: {dependencies})"
            )

        sections.extend(["", "## Implementation phases"])
        for number, phase in enumerate(self.implementation_phases, start=1):
            sections.append(f"{number}. **{phase.name}**")
            sections.extend(f"   - {task}" for task in phase.tasks)

        for title, items in (
            ("Testing strategy", self.testing_strategy),
            ("Risks", self.risks),
        ):
            sections.extend(["", f"## {title}"])
            sections.extend(f"- {item}" for item in items or ["None identified."])
        return "\n".join(sections).strip()


class ArchitectureComponent(BaseModel):
    name: str
    responsibility: str
    depends_on: list[str]
    interfaces: list[str]


class DataEntity(BaseModel):
    name: str
    fields: list[str]
    relationships: list[str]


class ArchitecturePlan(BaseModel):
    system_overview: str
    architecture_style: str
    components: list[ArchitectureComponent]
    data_entities: list[DataEntity]
    interfaces: list[str]
    design_decisions: list[str]
    technical_risks: list[str]


class CodeFile(BaseModel):
    path: str = Field(description="Safe relative path inside the generated project")
    purpose: str
    content: str = Field(max_length=30_000)


class DeveloperOutput(BaseModel):
    implementation_summary: str
    files: list[CodeFile] = Field(min_length=1, max_length=8)
    setup_instructions: list[str]
    known_limitations: list[str]


class TestCase(BaseModel):
    name: str
    scenario: str
    expected_result: str
    priority: str


class SecurityFinding(BaseModel):
    severity: str
    finding: str
    recommendation: str


class QAOutput(BaseModel):
    quality_summary: str
    acceptance_criteria: list[str]
    test_cases: list[TestCase]
    test_files: list[CodeFile] = Field(max_length=5)
    security_review: list[SecurityFinding]
    unresolved_issues: list[str]
