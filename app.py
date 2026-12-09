"""Streamlit interface for exploring and using MultiDev AI."""

import os

import streamlit as st
from dotenv import load_dotenv

from agents.planner import PlannerAgent, PlannerError


st.set_page_config(
    page_title="MultiDev AI",
    page_icon="M",
    layout="wide",
    initial_sidebar_state="expanded",
)
load_dotenv()

st.markdown(
    """
    <style>
      .block-container { padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1440px; }
      .stApp { background: #f5f7fa; }
      [data-testid="stSidebar"] { background: #101a2b; }
      [data-testid="stSidebar"] * { color: #e8edf5; }
      [data-testid="stSidebar"] [data-testid="stRadio"] label { color: #c7d0df; }
      [data-testid="stSidebar"] hr { border-color: #2b3749; }
      .hero { padding: 2rem 2.2rem; border: 1px solid #e1e7ef; border-radius: 18px;
              background: linear-gradient(125deg, #ffffff 0%, #edf3f9 100%);
              color: #152238; margin-bottom: 1.25rem; box-shadow: 0 8px 30px #1d2e4510; }
      .hero h1 { margin: .2rem 0 0; font-size: 2.55rem; letter-spacing: -.04em; }
      .hero p { margin: .55rem 0 0; color: #5b6c82; font-size: 1.03rem; }
      .small-label { text-transform: uppercase; letter-spacing: .12em;
                     color: #687b93; font-size: .72rem; font-weight: 700; }
      .stage-title { font-size: 1.04rem; font-weight: 700; margin: .35rem 0 .2rem; color: #1c2b40; }
      [data-testid="stMetric"] { background: #fff; border: 1px solid #e4e9f0;
                                  padding: 1rem 1.1rem; border-radius: 14px; }
      [data-testid="stMetricLabel"] { color: #617187; }
      [data-testid="stBaseButton-primary"] { background: #233e5c; border-color: #233e5c; }
      .status-chip { display: inline-block; padding: .22rem .62rem; border-radius: 999px;
                     font-size: .76rem; font-weight: 700; letter-spacing: .02em; }
      .status-available { color: #176447; background: #e5f4ed; }
      .status-roadmap { color: #59677b; background: #edf1f5; }
    </style>
    """,
    unsafe_allow_html=True,
)


AGENTS = [
    {
        "name": "Planner Agent",
        "status": "Working",
        "icon": "01",
        "purpose": "Turns a natural-language requirement into a structured project plan.",
        "input": "A software idea or requirement",
        "output": "Requirements, architecture, phases, tests, assumptions, and risks",
        "route": "Planner Agent",
    },
    {
        "name": "Architecture Agent",
        "status": "Planned",
        "icon": "02",
        "purpose": "Turns an approved plan into system design and component boundaries.",
        "input": "Approved plan and constraints",
        "output": "Architecture, interfaces, data model, and design decisions",
        "route": "Architecture Agent",
    },
    {
        "name": "Developer Agent",
        "status": "Planned",
        "icon": "03",
        "purpose": "Implements approved tasks using controlled project tools.",
        "input": "Architecture and implementation tasks",
        "output": "Code changes and a summary of files changed",
        "route": "Developer Agent",
    },
    {
        "name": "Testing & Debugging Agents",
        "status": "Planned",
        "icon": "04",
        "purpose": "Run checks, diagnose failures, and suggest or apply fixes.",
        "input": "Code, expected behavior, and test strategy",
        "output": "Test results, bug findings, and proposed fixes",
        "route": "Testing & Debugging",
    },
    {
        "name": "Security Agent",
        "status": "Planned",
        "icon": "05",
        "purpose": "Reviews code and configuration for common security risks.",
        "input": "Project files and dependency information",
        "output": "Prioritized findings and remediation advice",
        "route": "Security Review",
    },
    {
        "name": "Code Review Agent",
        "status": "Planned",
        "icon": "06",
        "purpose": "Checks changes for correctness, maintainability, and completeness.",
        "input": "A proposed code change and project requirements",
        "output": "Review comments and a readiness summary",
        "route": "Code Review",
    },
]

PAGES = [
    "Project Overview",
    "Planner Agent",
    "Architecture Agent",
    "Developer Agent",
    "Testing & Debugging",
    "Security Review",
    "Code Review",
    "Model & Orchestration",
]


def show_bullets(items: list[str]) -> None:
    if items:
        for item in items:
            st.markdown(f"- {item}")
    else:
        st.caption("Nothing identified for this section.")


def navigate_to(page: str) -> None:
    """Select a workspace page from a dashboard card."""
    st.session_state["selected_page"] = page


def show_agent_card(agent: dict) -> None:
    with st.container(border=True):
        st.markdown(f"<span class='small-label'>AGENT {agent['icon']}</span>", unsafe_allow_html=True)
        st.markdown(f"### {agent['name']}")
        if agent["status"] == "Working":
            st.markdown("<span class='status-chip status-available'>Available</span>", unsafe_allow_html=True)
        else:
            st.markdown("<span class='status-chip status-roadmap'>Roadmap</span>", unsafe_allow_html=True)
        st.write(agent["purpose"])
        with st.expander("What this agent receives and returns"):
            st.markdown(f"**Input**  \n{agent['input']}")
            st.markdown(f"**Expected output**  \n{agent['output']}")
        if agent["route"] != "Project Overview":
            st.button(
                "Open agent page",
                key=f"open_{agent['route']}",
                on_click=navigate_to,
                args=(agent["route"],),
            )


def show_project_overview() -> None:
    st.markdown(
        """
        <div class="hero">
          <div class="small-label">AI SOFTWARE ENGINEERING PLATFORM</div>
          <h1>MultiDev AI</h1>
          <p>Translate product requirements into structured engineering plans and coordinated delivery workflows.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    working_count = sum(agent["status"] == "Working" for agent in AGENTS)
    planned_count = len(AGENTS) - working_count
    key_ready = bool(os.getenv("GEMINI_API_KEY"))
    metric_columns = st.columns(4)
    metric_columns[0].metric("Available agents", f"{working_count} / {len(AGENTS)}")
    metric_columns[1].metric("On roadmap", planned_count)
    metric_columns[2].metric("Workflow stages", "8")
    metric_columns[3].metric("Gemini API", "Ready" if key_ready else "Missing")

    st.subheader("Delivery workflow")
    st.caption("A proposed end-to-end workflow. Only the Planner Agent is available in the current build.")
    flow = [
        ("1", "Requirements", "Capture scope and constraints"),
        ("2", "Planning", "Generate an actionable project plan"),
        ("3", "Architecture", "Define components and interfaces"),
        ("4", "Development", "Implement approved tasks"),
        ("5", "Testing", "Validate expected behavior"),
        ("6", "Debugging", "Diagnose and resolve failures"),
        ("7", "Security & review", "Assess risks and code quality"),
        ("8", "Delivery", "Present changes for review"),
    ]
    for row_start in range(0, len(flow), 4):
        flow_columns = st.columns(4)
        for column, (number, title, description) in zip(flow_columns, flow[row_start:row_start + 4]):
            with column:
                with st.container(border=True):
                    st.markdown(f"<span class='small-label'>STAGE {number}</span>", unsafe_allow_html=True)
                    st.markdown(f"<div class='stage-title'>{title}</div>", unsafe_allow_html=True)
                    st.caption(description)

    st.subheader("Agent registry")
    for start in range(0, len(AGENTS), 3):
        columns = st.columns(3)
        for column, agent in zip(columns, AGENTS[start:start + 3]):
            with column:
                show_agent_card(agent)

    with st.expander("Model management and orchestration"):
        st.markdown(
            "- **Model Manager:** route tasks to Gemini or local Qwen/Gemma models based on capability and availability.\n"
            "- **Orchestrator:** coordinate specialist agents, manage workflow state, and pass reviewed outputs.\n"
            "- **Hybrid fallback:** select a configured alternate model when the primary model is unavailable."
        )


def show_plan(plan) -> None:
    tabs = st.tabs(["Summary", "Requirements", "Architecture", "Roadmap", "Quality"])

    with tabs[0]:
        st.subheader(plan.title)
        st.write(plan.overview)
        left, right = st.columns(2)
        with left:
            st.markdown("#### Assumptions")
            show_bullets(plan.assumptions)
        with right:
            st.markdown("#### Questions to clarify")
            show_bullets(plan.clarifying_questions)

    with tabs[1]:
        left, right = st.columns(2)
        with left:
            st.markdown("#### Functional")
            show_bullets(plan.functional_requirements)
        with right:
            st.markdown("#### Quality and constraints")
            show_bullets(plan.non_functional_requirements)

    with tabs[2]:
        for component in plan.components:
            with st.container(border=True):
                st.markdown(f"**{component.name}**")
                st.write(component.responsibility)
                st.caption("Depends on: " + (", ".join(component.depends_on) or "Nothing listed"))

    with tabs[3]:
        for index, phase in enumerate(plan.implementation_phases, start=1):
            with st.expander(f"Phase {index}: {phase.name}", expanded=index == 1):
                show_bullets(phase.tasks)

    with tabs[4]:
        left, right = st.columns(2)
        with left:
            st.markdown("#### Testing strategy")
            show_bullets(plan.testing_strategy)
        with right:
            st.markdown("#### Risks")
            show_bullets(plan.risks)

    st.download_button(
        "Download plan as Markdown",
        data=plan.to_markdown(),
        file_name="multidev_project_plan.md",
        mime="text/markdown",
        type="primary",
    )


def show_planner() -> None:
    st.title("Planner Agent")
    st.write("Convert product requirements into an actionable engineering plan.")
    st.info("Requirements are sent to Gemini for processing. Do not submit credentials or confidential data.")

    model_options = {
        "Gemini 3.5 Flash-Lite": "gemini-3.5-flash-lite",
        "Gemini 3.8 Flash": "gemini-3.8-flash",
    }
    with st.form("planner_form"):
        requirement = st.text_area(
            "Software requirement",
            value="Build a library management system where users can add books, search for books, borrow books, and return books.",
            height=150,
            max_chars=20_000,
        help="Include user needs, expected capabilities, and relevant technical or operational constraints.",
        )
        selected_label = st.selectbox("Reasoning model", list(model_options))
        submitted = st.form_submit_button("Create project plan", type="primary", use_container_width=True)

    if submitted:
        try:
            with st.spinner("Analyzing requirements and preparing the project plan…"):
                agent = PlannerAgent(model=model_options[selected_label])
                st.session_state["latest_plan"] = agent.create_plan(requirement)
                st.session_state["latest_requirement"] = requirement
                st.session_state["latest_model"] = selected_label
        except (PlannerError, ValueError) as exc:
            cause = exc.__cause__
            if getattr(cause, "code", None) == 503:
                st.error("Gemini is temporarily busy. Select Flash-Lite or try again shortly.")
            else:
                st.error(str(exc))

    plan = st.session_state.get("latest_plan")
    if plan is not None:
        st.divider()
        st.caption(f"Model: {st.session_state.get('latest_model', 'Gemini')} · Review assumptions and open questions before implementation.")
        show_plan(plan)


def show_future_agent(page: str) -> None:
    agent = next((item for item in AGENTS if item["route"] == page), None)
    if agent is None:
        show_model_and_orchestration()
        return

    st.title(agent["name"])
    st.info("Roadmap capability · Not available in the current build.")
    st.write(agent["purpose"])
    left, right = st.columns(2)
    with left:
        st.markdown("#### What it will receive")
        st.write(agent["input"])
    with right:
        st.markdown("#### What it should produce")
        st.write(agent["output"])
    st.markdown("#### Integration point")
    st.write("This capability is designed to consume reviewed outputs from upstream agents and return structured results to the workflow orchestrator.")


def show_model_and_orchestration() -> None:
    st.title("Model Manager & Orchestrator")
    st.info("Roadmap capabilities · Not available in the current build.")
    left, right = st.columns(2)
    with left:
        st.subheader("Model Manager")
        st.write("Select which model powers each agent based on capability, speed, cost, and availability.")
        st.markdown("- Current: Gemini powers the Planner Agent.\n- Later: add local Qwen/Gemma inference.\n- Later: add model selection and fallback rules.")
    with right:
        st.subheader("Orchestrator")
        st.write("Coordinate the workflow, keep track of state, and pass approved results between agents.")
        st.markdown("- Start with a sequential workflow.\n- Keep human review between high-impact steps.\n- Record each agent's input, output, and status.")


with st.sidebar:
    st.markdown("## MULTIDEV AI")
    st.caption("SOFTWARE ENGINEERING WORKSPACE")
    selected_page = st.radio(
        "Workspace",
        PAGES,
        key="selected_page",
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("**System status**")
    st.caption("Planner Agent · Available")
    st.caption("Specialist agents · Roadmap")
    st.caption("Gemini API key · " + ("Configured" if os.getenv("GEMINI_API_KEY") else "Not configured"))
    st.divider()
    st.caption("Requirement planning and agent workflow workspace")


if selected_page == "Project Overview":
    show_project_overview()
elif selected_page == "Planner Agent":
    show_planner()
elif selected_page == "Model & Orchestration":
    show_model_and_orchestration()
else:
    show_future_agent(selected_page)
