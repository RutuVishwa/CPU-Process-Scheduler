import "./material.js";

const processRows = document.querySelector("#process-rows");
const addProcessButton = document.querySelector("#add-process");
const runButton = document.querySelector("#run-scheduler");
const exampleButton = document.querySelector("#load-example");
const policyInputs = document.querySelectorAll('md-radio[name="policy"]');
const quantumRow = document.querySelector("#quantum-row");
const quantumInput = document.querySelector("#quantum");
const errorMessage = document.querySelector("#error-message");
const resultPlaceholder = document.querySelector("#result-placeholder");
const simulationResult = document.querySelector("#simulation-result");
const summaryGrid = document.querySelector("#summary-grid");
const timelineTrack = document.querySelector("#timeline-track");
const timelineScale = document.querySelector("#timeline-scale");
const iterationList = document.querySelector("#iteration-list");
const processResults = document.querySelector("#process-results");

const MAX_PROCESSES = 20;

function addProcess(arrival = 0, burst = 1, priority = 1) {
  const index = processRows.rows.length + 1;
  const row = document.createElement("tr");
  row.innerHTML = `
    <td class="process-name">P${index}</td>
    <td><md-outlined-text-field class="process-input" type="number" min="0" max="100000" value="${arrival}" aria-label="P${index} arrival time"></md-outlined-text-field></td>
    <td><md-outlined-text-field class="process-input" type="number" min="1" max="1000" value="${burst}" aria-label="P${index} burst time"></md-outlined-text-field></td>
    <td><md-outlined-text-field class="process-input" type="number" min="-1000000" max="1000000" value="${priority}" aria-label="P${index} priority"></md-outlined-text-field></td>
    <td><md-icon-button class="remove-process" type="button" aria-label="Remove P${index}">
      <svg slot="icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m7 7 10 10M17 7 7 17" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
    </md-icon-button></td>
  `;
  row.querySelector(".remove-process").addEventListener("click", () => {
    row.remove();
    renumberProcesses();
  });
  processRows.append(row);
  updateProcessControls();
}

function renumberProcesses() {
  Array.from(processRows.rows).forEach((row, index) => {
    const processId = index + 1;
    row.querySelector(".process-name").textContent = `P${processId}`;
    row.querySelectorAll("md-outlined-text-field").forEach((input, inputIndex) => {
      const field = ["arrival time", "burst time", "priority"][inputIndex];
      input.setAttribute("aria-label", `P${processId} ${field}`);
    });
    row.querySelector(".remove-process").setAttribute("aria-label", `Remove P${processId}`);
  });
  updateProcessControls();
}

function updateProcessControls() {
  addProcessButton.disabled = processRows.rows.length >= MAX_PROCESSES;
  Array.from(processRows.rows).forEach((row) => {
    row.querySelector(".remove-process").disabled = processRows.rows.length === 1;
  });
}

function selectedPolicy() {
  return Array.from(policyInputs).find((input) => input.checked).value;
}

function updatePolicySelection() {
  policyInputs.forEach((input) => {
    input.closest(".policy-card").classList.toggle("selected", input.checked);
  });
  quantumRow.hidden = selectedPolicy() !== "round_robin";
}

function showError(message) {
  errorMessage.textContent = message;
  errorMessage.hidden = false;
}

function clearError() {
  errorMessage.textContent = "";
  errorMessage.hidden = true;
}

function readProcesses() {
  const processes = Array.from(processRows.rows).map((row, index) => {
    const [arrivalInput, burstInput, priorityInput] = row.querySelectorAll("md-outlined-text-field");
    const values = [arrivalInput, burstInput, priorityInput].map((input) => {
      if (!input.value.trim()) {
        throw new Error(`Fill in every value for P${index + 1}.`);
      }
      const value = Number(input.value);
      if (!Number.isSafeInteger(value)) {
        throw new Error(`P${index + 1} values must be whole numbers.`);
      }
      return value;
    });

    const [arrival, burst, priority] = values;
    if (arrival < 0 || arrival > 100000) {
      throw new Error(`P${index + 1} arrival time must be between 0 and 100000.`);
    }
    if (burst < 1 || burst > 1000) {
      throw new Error(`P${index + 1} burst time must be between 1 and 1000.`);
    }
    if (priority < -1000000 || priority > 1000000) {
      throw new Error(`P${index + 1} priority is out of range.`);
    }
    return { arrival, burst, priority };
  });

  const totalBurst = processes.reduce((total, process) => total + process.burst, 0);
  if (totalBurst > 1000) {
    throw new Error("The total burst time cannot exceed 1000.");
  }
  return processes;
}

function addSummaryMetric(label, value) {
  const metric = document.createElement("div");
  metric.className = "summary-metric";
  const valueElement = document.createElement("strong");
  valueElement.textContent = value;
  const labelElement = document.createElement("span");
  labelElement.textContent = label;
  metric.append(valueElement, labelElement);
  summaryGrid.append(metric);
}

function processColorClass(processId) {
  return `process-color-${(processId - 1) % 6}`;
}

function createTimelineBlock(event) {
  const block = document.createElement("div");
  const isIdle = event.kind === "idle";
  block.className = `timeline-block ${isIdle ? "idle-block" : processColorClass(event.processId)}`;
  block.title = isIdle
    ? `CPU idle from ${event.start} to ${event.end}`
    : `P${event.processId}: time ${event.start} to ${event.end}`;

  const process = document.createElement("strong");
  process.textContent = isIdle ? "IDLE" : `P${event.processId}`;
  const interval = document.createElement("span");
  interval.textContent = `${event.start} → ${event.end}`;
  block.append(process, interval);
  return block;
}

function createIterationEntry(event) {
  const entry = document.createElement("li");
  const isIdle = event.kind === "idle";
  entry.className = `iteration-entry ${isIdle ? "idle-entry" : processColorClass(event.processId)}`;

  const marker = document.createElement("span");
  marker.className = "iteration-marker";
  const content = document.createElement("div");
  content.className = "iteration-content";

  const heading = document.createElement("div");
  heading.className = "iteration-entry-heading";
  const title = document.createElement("strong");
  title.textContent = isIdle ? "CPU idle" : `Iteration ${event.iteration} · P${event.processId}`;
  const time = document.createElement("span");
  time.textContent = `${event.start} → ${event.end}`;
  heading.append(title, time);
  content.append(heading);

  if (!isIdle) {
    const state = document.createElement("p");
    state.className = "iteration-state";
    state.textContent = event.completed
      ? "Process completed"
      : `${event.remaining} time unit${event.remaining === 1 ? "" : "s"} remaining · returned to ready queue`;
    const queueLabel = document.createElement("span");
    queueLabel.className = "queue-label";
    queueLabel.textContent = "READY QUEUE";
    const queue = document.createElement("p");
    queue.className = "queue-value";
    queue.textContent = event.readyQueue || "(empty)";
    content.append(state, queueLabel, queue);
  }

  entry.append(marker, content);
  return entry;
}

function renderSimulation(result) {
  const { events, metrics, processResults: results } = result;
  summaryGrid.replaceChildren();
  timelineTrack.replaceChildren();
  iterationList.replaceChildren();
  processResults.replaceChildren();

  addSummaryMetric("Processes", String(metrics.processCount));
  addSummaryMetric("Elapsed time", `${metrics.totalTime} units`);
  addSummaryMetric("Avg. turnaround", `${metrics.averageTurnaround.toFixed(2)} units`);
  addSummaryMetric("Avg. waiting", `${metrics.averageWaiting.toFixed(2)} units`);

  events.forEach((event) => {
    timelineTrack.append(createTimelineBlock(event));
    iterationList.append(createIterationEntry(event));
  });
  timelineScale.replaceChildren();
  const firstTime = document.createElement("span");
  firstTime.textContent = "0";
  const finalTime = document.createElement("span");
  finalTime.textContent = `${metrics.totalTime} time units`;
  timelineScale.append(firstTime, finalTime);

  results.forEach((process) => {
    const resultCard = document.createElement("article");
    resultCard.className = `process-result-card ${processColorClass(process.processId)}`;
    const name = document.createElement("strong");
    name.textContent = `P${process.processId}`;
    const values = document.createElement("span");
    values.textContent = `Complete ${process.completion} · Turnaround ${process.turnaround} · Waiting ${process.waiting}`;
    resultCard.append(name, values);
    processResults.append(resultCard);
  });

  simulationResult.hidden = false;
  resultPlaceholder.hidden = true;
  const liveBadge = document.querySelector(".live-badge");
  liveBadge.classList.add("is-complete");
  liveBadge.querySelector(".status-label").textContent = "COMPLETE";
}

async function runSimulation() {
  clearError();
  runButton.disabled = true;
  runButton.querySelector(".run-label").textContent = "Running…";
  const liveBadge = document.querySelector(".live-badge");
  liveBadge.classList.remove("is-complete");
  liveBadge.querySelector(".status-label").textContent = "RUNNING";
  try {
    const policy = selectedPolicy();
    const payload = {
      processes: readProcesses(),
      policy,
    };
    if (policy === "round_robin") {
      const quantum = Number(quantumInput.value);
      if (!Number.isSafeInteger(quantum) || quantum < 1 || quantum > 1000) {
        throw new Error("Time quantum must be between 1 and 1000.");
      }
      payload.quantum = quantum;
    }

    const response = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.error || "The scheduler could not complete the simulation.");
    }
    renderSimulation(result);
  } catch (error) {
    showError(error.message || "An unexpected error occurred.");
  } finally {
    runButton.disabled = false;
    runButton.querySelector(".run-label").textContent = "Run simulation";
    if (simulationResult.hidden) {
      liveBadge.classList.remove("is-complete");
      liveBadge.querySelector(".status-label").textContent = "READY";
    } else {
      liveBadge.classList.add("is-complete");
      liveBadge.querySelector(".status-label").textContent = "COMPLETE";
    }
  }
}

addProcessButton.addEventListener("click", () => addProcess());
runButton.addEventListener("click", runSimulation);
policyInputs.forEach((input) => input.addEventListener("change", updatePolicySelection));
exampleButton.addEventListener("click", () => {
  processRows.replaceChildren();
  addProcess(0, 5, 2);
  addProcess(1, 3, 1);
  addProcess(2, 1, 3);
  renumberProcesses();
  clearError();
});

addProcess(0, 5, 2);
addProcess(1, 3, 1);
addProcess(2, 1, 3);
updatePolicySelection();
