"use strict";

const STAGES = [
  ["planner", "Planner Agent"],
  ["architect", "Architecture Agent"],
  ["developer", "Developer Agent"],
  ["qa", "Quality Assurance"],
];

const state = { activeRunId: null, pollToken: 0 };
const panels = [...document.querySelectorAll(".page-panel")];
const navLinks = [...document.querySelectorAll("[data-view-link]")];
const requirementInput = document.getElementById("requirement");
const form = document.getElementById("workflow-form");
const characterCount = document.getElementById("character-count");

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

function showToast(message, isError = false) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.toggle("error", isError);
  toast.classList.add("show");
  window.setTimeout(() => toast.classList.remove("show"), 3400);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const contentType = response.headers.get("content-type") || "";
  const body = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    const detail = typeof body === "object" ? body.detail : body;
    throw new Error(detail || `Request failed (${response.status})`);
  }
  return body;
}

function navigate(view) {
  state.pollToken += 1;
  panels.forEach((panel) => panel.classList.toggle("hidden", panel.id !== `view-${view}`));
  navLinks.forEach((link) => link.classList.toggle("active", link.dataset.viewLink === view));
  const labels = { overview: "Overview", create: "New workflow", history: "Run history", run: "Workflow run" };
  document.getElementById("page-crumb").textContent = labels[view] || "Overview";
  if (view === "overview") loadOverview();
  if (view === "history") loadHistory();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

navLinks.forEach((link) => {
  link.addEventListener("click", (event) => {
    event.preventDefault();
    navigate(link.dataset.viewLink);
  });
});

requirementInput.addEventListener("input", () => {
  characterCount.textContent = `${requirementInput.value.length.toLocaleString()} / 20,000`;
});
requirementInput.dispatchEvent(new Event("input"));

async function checkHealth() {
  const label = document.getElementById("service-status");
  try {
    await api("/api/health");
    label.textContent = "API online";
  } catch {
    label.textContent = "API unavailable";
    label.previousElementSibling.classList.remove("online");
  }
}

async function loadOverview() {
  const container = document.getElementById("overview-runs");
  try {
    const { runs } = await api("/api/runs?limit=5");
    const completed = runs.filter((run) => run.status === "completed").length;
    document.getElementById("metric-completed").textContent = String(completed);
    container.innerHTML = runs.length ? runs.map(runRow).join("") : '<div class="empty-state compact">No workflows have been started.</div>';
    attachRunOpeners(container);
  } catch (error) {
    container.innerHTML = `<div class="empty-state compact">${escapeHtml(error.message)}</div>`;
  }
}

function runRow(run) {
  const title = (run.requirement || "Untitled requirement").replace(/\s+/g, " ").trim();
  return `<button class="run-row" data-open-run="${escapeHtml(run.id)}">
    <span class="run-row-title">${escapeHtml(title)}</span>
    <span class="run-row-date">${escapeHtml(formatDate(run.updated_at))}</span>
    <span class="run-status ${escapeHtml(run.status)}">${escapeHtml(run.status)}</span>
  </button>`;
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.valueOf()) ? value : date.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
}

function attachRunOpeners(container) {
  container.querySelectorAll("[data-open-run]").forEach((button) => {
    button.addEventListener("click", () => openRun(button.dataset.openRun));
  });
}

async function loadHistory() {
  const body = document.getElementById("history-body");
  body.innerHTML = '<tr><td colspan="5" class="table-empty">Loading workflow history...</td></tr>';
  try {
    const { runs } = await api("/api/runs?limit=100");
    if (!runs.length) {
      body.innerHTML = '<tr><td colspan="5" class="table-empty">No workflow records yet.</td></tr>';
      return;
    }
    body.innerHTML = runs.map((run) => `<tr>
      <td>${escapeHtml((run.requirement || "").replace(/\s+/g, " ").trim())}</td>
      <td>${escapeHtml(run.model)}</td>
      <td><span class="run-status ${escapeHtml(run.status)}">${escapeHtml(run.status)}</span></td>
      <td>${escapeHtml(formatDate(run.updated_at))}</td>
      <td><button class="history-open" data-open-run="${escapeHtml(run.id)}">Open</button></td>
    </tr>`).join("");
    attachRunOpeners(body);
  } catch (error) {
    body.innerHTML = `<tr><td colspan="5" class="table-empty">${escapeHtml(error.message)}</td></tr>`;
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const startButton = document.getElementById("start-button");
  startButton.disabled = true;
  startButton.textContent = "Starting workflow...";
  try {
    const run = await api("/api/runs", {
      method: "POST",
      body: JSON.stringify({
        requirement: requirementInput.value,
        model: document.getElementById("model").value,
      }),
    });
    state.activeRunId = run.id;
    renderRun(run);
    navigate("run");
    pollRun(run.id);
  } catch (error) {
    showToast(error.message, true);
  } finally {
    startButton.disabled = false;
    startButton.innerHTML = 'Start four-agent workflow <span>&rarr;</span>';
  }
});

async function openRun(runId) {
  try {
    state.activeRunId = runId;
    navigate("run");
    const run = await api(`/api/runs/${encodeURIComponent(runId)}`);
    renderRun(run);
    if (run.status === "queued" || run.status === "running") pollRun(run.id);
  } catch (error) {
    showToast(error.message, true);
  }
}

function renderRun(run) {
  state.activeRunId = run.id;
  document.getElementById("run-title").textContent = (run.requirement || "Project workflow").split(/[.!?\n]/)[0].slice(0, 100);
  document.getElementById("run-requirement").textContent = run.requirement || "";
  const status = document.getElementById("run-status");
  status.textContent = run.status;
  status.className = `run-status ${run.status}`;

  const completed = Object.values(run.stages || {}).filter((stage) => stage.status === "completed").length;
  document.getElementById("progress-count").textContent = `${completed} / ${STAGES.length}`;
  document.getElementById("progress-fill").style.width = `${(completed / STAGES.length) * 100}%`;
  document.getElementById("progress-title").textContent = run.status === "completed" ? "Workflow complete" : run.status === "failed" ? "Workflow stopped" : "Agents are processing the project";
  const current = run.stages?.[run.current_stage];
  document.getElementById("progress-subtitle").textContent = current ? `${current.label} is active` : run.status === "completed" ? "All four stages returned results" : run.status === "failed" ? "Review the error message below" : "Waiting for the next stage";

  document.getElementById("stage-list").innerHTML = STAGES.map(([key, label], index) => {
    const stage = run.stages?.[key] || { status: "pending", label };
    const cssState = stage.status === "running" ? "active" : stage.status;
    return `<div class="stage-item ${escapeHtml(cssState)}"><span>Stage ${index + 1} · ${escapeHtml(stage.status)}</span><strong>${escapeHtml(label)}</strong><small>${stage.status === "running" ? "Processing" : stage.status === "completed" ? "Output saved" : stage.status === "failed" ? "Needs attention" : "Queued"}</small></div>`;
  }).join("");

  const error = document.getElementById("run-error");
  error.textContent = run.error || "";
  error.classList.toggle("hidden", !run.error);
  const downloadButton = document.getElementById("download-button");
  downloadButton.classList.toggle("hidden", run.status !== "completed");
  downloadButton.onclick = run.status === "completed" ? () => downloadBundle(run.id) : null;

  if (run.status === "completed" && run.results) renderResults(run.results);
}

async function pollRun(runId) {
  const pollToken = ++state.pollToken;
  while (state.activeRunId === runId && state.pollToken === pollToken) {
    try {
      const run = await api(`/api/runs/${encodeURIComponent(runId)}`);
      renderRun(run);
      if (run.status === "completed" || run.status === "failed") {
        loadOverview();
        return;
      }
    } catch (error) {
      showToast(error.message, true);
      return;
    }
    await new Promise((resolve) => window.setTimeout(resolve, 1800));
  }
}

function listSection(title, items) {
  const content = items?.length
    ? `<ul>${items.map((item) => `<li>${escapeHtml(typeof item === "string" ? item : JSON.stringify(item))}</li>`).join("")}</ul>`
    : '<p>None identified.</p>';
  return `<h4>${escapeHtml(title)}</h4>${content}`;
}

function resultSection(title, body, open = false) {
  return `<details class="result-section" ${open ? "open" : ""}><summary>${escapeHtml(title)}</summary><div class="result-body">${body}</div></details>`;
}

function renderResults(results) {
  const target = document.getElementById("run-results");
  const plan = results.planner || {};
  const architecture = results.architect || {};
  const developer = results.developer || {};
  const qa = results.qa || {};

  const planHtml = `<h3>${escapeHtml(plan.title || "Project plan")}</h3><p>${escapeHtml(plan.overview || "")}</p>
    ${listSection("Functional requirements", plan.functional_requirements)}
    ${listSection("Non-functional requirements", plan.non_functional_requirements)}
    ${listSection("Assumptions", plan.assumptions)}${listSection("Open questions", plan.clarifying_questions)}
    ${listSection("Implementation phases", (plan.implementation_phases || []).map((phase) => `${phase.name}: ${(phase.tasks || []).join("; ")}`))}`;

  const components = (architecture.components || []).map((component) => `<div class="component-card"><strong>${escapeHtml(component.name)}</strong><p>${escapeHtml(component.responsibility)}</p><small>Dependencies: ${escapeHtml((component.depends_on || []).join(", ") || "None")}</small><small>Interfaces: ${escapeHtml((component.interfaces || []).join(", ") || "None listed")}</small></div>`).join("");
  const architectureHtml = `<p>${escapeHtml(architecture.system_overview || "")}</p><p><strong>Architecture style:</strong> ${escapeHtml(architecture.architecture_style || "Not specified")}</p><div class="component-grid">${components || "<p>No components returned.</p>"}</div>${listSection("Data entities", (architecture.data_entities || []).map((entity) => `${entity.name}: ${(entity.fields || []).join(", ")}. ${(entity.relationships || []).join("; ")}`))}${listSection("Design decisions", architecture.design_decisions)}${listSection("Technical risks", architecture.technical_risks)}`;

  const files = developer.files || [];
  const fileHtml = files.map((file) => `<details class="file-card"><summary>${escapeHtml(file.path)} · ${escapeHtml(file.purpose)}</summary><pre><code>${escapeHtml(file.content)}</code></pre></details>`).join("");
  const developerHtml = `<p>${escapeHtml(developer.implementation_summary || "")}</p>${listSection("Setup instructions", developer.setup_instructions)}${listSection("Known limitations", developer.known_limitations)}<h4>Generated files (${files.length})</h4>${fileHtml || "<p>No source files returned.</p>"}`;

  const cases = (qa.test_cases || []).map((test) => `${test.priority}: ${test.name} — ${test.scenario} Expected: ${test.expected_result}`).concat((qa.security_review || []).map((finding) => `${finding.severity}: ${finding.finding} Recommendation: ${finding.recommendation}`));
  const testFiles = (qa.test_files || []).map((file) => `<details class="file-card"><summary>${escapeHtml(file.path)} · ${escapeHtml(file.purpose)}</summary><pre><code>${escapeHtml(file.content)}</code></pre></details>`).join("");
  const qaHtml = `<p>${escapeHtml(qa.quality_summary || "")}</p>${listSection("Acceptance criteria", qa.acceptance_criteria)}${listSection("Test cases and security review", cases)}${listSection("Unresolved issues", qa.unresolved_issues)}<h4>Generated test files</h4>${testFiles || "<p>No separate test files were generated.</p>"}<p class="section-footnote">These tests are generated for review and have not been executed.</p>`;

  target.innerHTML = `<h2 class="results-heading">Agent outputs</h2>
    ${resultSection("01 · Planner Agent", planHtml, true)}
    ${resultSection("02 · Architecture Agent", architectureHtml)}
    ${resultSection("03 · Developer Agent", developerHtml)}
    ${resultSection("04 · Quality assurance", qaHtml)}`;
  target.classList.remove("hidden");
}

async function downloadBundle(runId) {
  try {
    const response = await fetch(`/api/runs/${encodeURIComponent(runId)}/download`);
    if (!response.ok) {
      const body = await response.json();
      throw new Error(body.detail || "Could not download project bundle.");
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `multidev-project-${runId.slice(0, 8)}.zip`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  } catch (error) {
    showToast(error.message, true);
  }
}

checkHealth();
loadOverview();
