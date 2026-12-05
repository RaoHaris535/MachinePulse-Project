const config = window.MACHINEPULSE_CONFIG || {};
const FEATURE_NAMES = ["TP2","TP3","H1","DV_pressure","Reservoirs","Oil_temperature","Motor_current","COMP","DV_eletric","Towers","MPG","LPS","Pressure_switch","Oil_level","Caudal_impulses"];
const FEATURE_META = {
  TP2:{unit:"bar",kind:"analog",min:-1,max:20,desc:"Compressor pressure. Shows how much pressure the compressor is building.",effect:"Unusual pressure swings or values far from normal can make the window look abnormal."},
  TP3:{unit:"bar",kind:"analog",min:-1,max:20,desc:"Pneumatic panel pressure after the compressor.",effect:"If TP3 drifts away from normal/reservoir pressure, the system may look unstable."},
  H1:{unit:"bar",kind:"analog",min:-1,max:20,desc:"Pressure drop related to cyclonic separator discharge.",effect:"Strange discharge behavior can increase anomaly or warning risk."},
  DV_pressure:{unit:"bar",kind:"analog",min:-1,max:20,desc:"Air-dryer tower discharge pressure drop. Near 0 can happen when compressor is under load.",effect:"Abnormal dryer discharge patterns can signal unhealthy operation."},
  Reservoirs:{unit:"bar",kind:"analog",min:-1,max:20,desc:"Downstream reservoir pressure (storage tanks), usually close to TP3.",effect:"Low or unstable reservoir pressure can indicate leakage or poor air delivery."},
  Oil_temperature:{unit:"°C",kind:"analog",min:0,max:150,desc:"Compressor oil temperature.",effect:"Higher-than-normal temperature can indicate stress/overheating and raise risk."},
  Motor_current:{unit:"A",kind:"analog",min:-1,max:50,desc:"Motor phase current. Rough guide: ~0 off, ~4 offloaded, ~7 under load, ~9 starting.",effect:"Abnormal current patterns can indicate load/electrical/mechanical issues."},
  COMP:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Air intake valve signal. 1 means no air intake (off or offloaded).",effect:"Unexpected on/off pattern over the hour can change the model decision."},
  DV_eletric:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Outlet valve electrical signal. 1 means compressor is under load.",effect:"Load-state patterns that don't match normal operation can raise anomaly score."},
  Towers:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Air-drying tower selector (0 = tower 1, 1 = tower 2).",effect:"Unusual switching patterns may look abnormal to the model."},
  MPG:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Load-start signal when APU pressure drops below ~8.2 bar.",effect:"Frequent/abnormal starts can indicate pressure problems."},
  LPS:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Low-pressure signal (activates below ~7 bar).",effect:"If active often, it suggests low-pressure events and can increase risk."},
  Pressure_switch:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Discharge/pilot control valve signal.",effect:"Unexpected switching can contribute to an abnormal window pattern."},
  Oil_level:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Oil level warning. 1 means oil is below expected level.",effect:"A value of 1 is a warning sign and should be checked."},
  Caudal_impulses:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Airflow pulse signal from APU to reservoirs.",effect:"Irregular airflow pulses can indicate abnormal air delivery behavior."}
};
const DEMO_WINDOW = [
  [-0.5221, -0.6984, 0.3268, -0.2045, -0.6994, 0.0975, -0.907, 1, 0, 1, 1, 0, 1, 1, 1],
  [1.518, -0.5221, -1.5242, -0.2041, -0.525, 0.1672, 0.5518, 1, 1, 1, 1, 0, 1, 1, 1],
  [-0.523, 1.3531, 0.8459, -0.2028, 1.3515, 1.5017, 1.0634, 1, 0, 1, 1, 0, 1, 1, 1],
  [-0.522, 0.3137, 0.5823, -0.2033, 0.3131, 0.7775, -0.2082, 1, 0, 1, 1, 0, 1, 1, 1],
  [-0.5222, -0.6014, 0.351, -0.2045, -0.6025, 0.132, -0.9069, 1, 0, 1, 1, 0, 1, 1, 1],
  [0.9694, -0.8543, -1.1544, -0.2058, -0.8572, 0.0104, 0.2226, 1, 1, 1, 1, 0, 1, 1, 1],
  [-0.0537, 1.412, 0.4344, -0.2035, 1.4095, 1.533, 1.196, 1, 1, 1, 1, 0, 1, 1, 1],
  [-0.5218, 0.3728, 0.5974, -0.2043, 0.3723, 0.835, -0.0568, 1, 0, 1, 1, 0, 1, 1, 1],
  [-0.5221, -0.5378, 0.3673, -0.2039, -0.5381, 0.1613, -0.9069, 1, 0, 1, 1, 0, 1, 1, 1],
  [0.6244, -1.0243, -0.9074, -0.205, -1.0252, -0.0784, -0.002, 1, 1, 1, 1, 0, 1, 1, 1],
  [0.2476, 1.4173, 0.1627, -0.2035, 1.4145, 1.5303, 1.2842, 1, 1, 1, 1, 0, 1, 1, 1],
  [-0.5218, 0.4301, 0.612, -0.2032, 0.4297, 0.8772, 0.0666, 1, 0, 1, 1, 0, 1, 1, 1]
];

const SAMPLE_PRESETS = {
  low_extreme: {
    label: "Low extreme",
    scaled: true,
    description: "Very abnormal/extreme low-side pattern (scaled demo). Expect a strong anomaly signal.",
    window: Array.from({ length: 12 }, () => [-3, -3, -3, -3, -3, -3, -3, 0, 0, 0, 0, 1, 1, 0, 0])
  },
  low: {
    label: "Low",
    scaled: true,
    description: "Low/idle-like pattern (scaled demo). Usually looks abnormal compared to normal training behavior.",
    window: Array.from({ length: 12 }, () => [-1, -1, -0.8, -0.8, -1, -0.8, -1, 1, 0, 1, 0, 0, 1, 1, 0])
  },
  neutral: {
    label: "Neutral",
    scaled: true,
    description: "Balanced/normal-like pattern (scaled demo). Expected to be closest to normal.",
    window: Array.from({ length: 12 }, () => [0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 1, 0, 1, 1, 1])
  },
  max: {
    label: "Max",
    scaled: true,
    description: "High-load/stressed pattern (scaled demo). Expect anomaly score to increase vs neutral.",
    window: Array.from({ length: 12 }, () => [1.2, 1.2, 1.0, 0.8, 1.2, 1.0, 1.2, 0, 1, 1, 1, 0, 1, 1, 1])
  },
  max_extreme: {
    label: "Max extreme",
    scaled: false,
    description: "Stress/warning example: very low pressure, overheating trend, low-pressure/oil warnings and abnormal valve states. Intended to trigger both anomaly and failure-warning models.",
    window: [
      [0.0, 0.1, 0.0, 0.0, 0.1, 15.0, 0.0, 1, 0, 0, 0, 1, 1, 0, 0],
      [0.0, 0.1, 0.0, 0.0, 0.1, 18.0, 0.0, 1, 0, 0, 0, 1, 0, 0, 0],
      [0.0, 0.1, 0.0, 0.0, 0.1, 20.0, 0.0, 1, 0, 0, 0, 1, 0, 0, 0],
      [0.0, 0.1, 0.0, 0.0, 0.1, 22.0, 0.0, 1, 0, 0, 0, 1, 0, 0, 0],
      [0.0, 0.1, 0.0, 0.0, 0.1, 24.0, 0.0, 1, 0, 0, 0, 1, 0, 0, 0],
      [0.0, 0.1, 0.0, 0.0, 0.1, 25.0, 0.0, 1, 0, 0, 0, 1, 0, 0, 0],
      [0.0, 0.1, 0.0, 0.0, 0.1, 25.0, 0.0, 1, 0, 0, 0, 1, 0, 0, 0],
      [0.0, 0.1, 0.0, 0.0, 0.1, 25.0, 0.0, 1, 0, 0, 0, 1, 0, 0, 0],
      [0.0, 0.1, 0.0, 0.0, 0.1, 25.0, 0.0, 1, 0, 0, 0, 1, 0, 0, 0],
      [0.0, 0.1, 0.0, 0.0, 0.1, 25.0, 0.0, 1, 0, 0, 0, 1, 0, 0, 0],
      [0.0, 0.1, 0.0, 0.0, 0.1, 25.0, 0.0, 1, 0, 0, 0, 1, 0, 0, 0],
      [0.0, 0.1, 0.0, 0.0, 0.1, 25.0, 0.0, 1, 0, 0, 0, 1, 0, 0, 0]
    ]
  }
};

const byId = (id) => document.getElementById(id);
const elements = {
  apiUrl: byId("apiUrl"), saveUrl: byId("saveUrl"), predict: byId("predictButton"), docs: byId("docsLink"),
  connection: byId("connectionText"), service: byId("serviceStatus"), uptime: byId("uptime"),
  model: byId("modelVersion"), failureModel: byId("failureModelVersion"), failureModelStatus: byId("failureModelStatus"),
  drift: byId("driftStatus"), driftRows: byId("driftRows"), threshold: byId("threshold"),
  error: byId("errorBox"), empty: byId("resultEmpty"), content: byId("resultContent"), decision: byId("decisionLabel"),
  decisionIcon: byId("decisionIcon"), decisionWrap: document.querySelector(".decision"), score: byId("score"),
  resultThreshold: byId("resultThreshold"), scoreBar: byId("scoreBar"), thresholdMarker: byId("thresholdMarker"), scoreScaleLabel: byId("scoreScaleLabel"),
  requestId: byId("requestId"), latency: byId("latency"), failureDecision: byId("failureDecision"),
  failureLabel: byId("failureLabel"), failureProbability: byId("failureProbability"), failureThreshold: byId("failureThreshold"), riskBar: byId("riskBar"), riskMarker: byId("riskMarker"), riskScaleLabel: byId("riskScaleLabel"),
  failureRequestId: byId("failureRequestId"),
  inputHead: byId("inputHead"), inputBody: byId("inputBody"), scaledInput: byId("scaledInput"),
  loadSample: byId("loadSample"), clearRows: byId("clearRows"), jsonInput: byId("jsonInput"), applyJson: byId("applyJson"),
  tableMode: byId("tableMode"), jsonMode: byId("jsonMode"),
  focusName: byId("focusName"), focusDesc: byId("focusDesc"), focusKind: byId("focusKind"), focusRange: byId("focusRange"), focusEffect: byId("focusEffect"),
  resultSummary: byId("resultSummary"), summaryTitle: byId("summaryTitle"), summaryText: byId("summaryText"), anomalyNote: byId("anomalyNote"), failureNote: byId("failureNote"), recommendationsList: byId("recommendationsList"),
  sampleSelect: byId("sampleSelect"), sampleDesc: byId("sampleDesc")
};

const normalizeUrl = (value) => value.trim().replace(/\/$/, "");
const storedUrl = localStorage.getItem("machinepulseApiUrl");
elements.apiUrl.value = storedUrl || config.defaultApiUrl || "http://localhost:8000";

function apiUrl(path = "") { return `${normalizeUrl(elements.apiUrl.value)}${path}`; }
function setError(message = "") { elements.error.hidden = !message; elements.error.textContent = message; if (message) elements.error.scrollIntoView({ block: "nearest", behavior: "smooth" }); }
function setConnection(online, text) {
  const badge = elements.connection.closest(".connection");
  badge.classList.toggle("online", online);
  badge.classList.toggle("offline", !online);
  elements.connection.textContent = text;
}
function number(value, digits = 4) { return Number(value).toFixed(digits); }
function cloneWindow(values) { return values.map((row) => row.slice()); }

function showFeatureFocus(featureName) {
  const meta = FEATURE_META[featureName];
  if (!meta) return;
  elements.focusName.textContent = `${featureName} (${meta.unit})`;
  elements.focusDesc.textContent = meta.desc;
  elements.focusKind.textContent = meta.kind === "digital" ? "Digital signal (0 or 1)" : "Analog sensor";
  elements.focusRange.textContent = meta.kind === "digital" ? "Allowed values: 0 or 1" : `Typical raw range: ${meta.min} to ${meta.max} ${meta.unit}`;
  elements.focusEffect.textContent = meta.effect;
}

function setActiveCell(rowIndex, colIndex) {
  elements.inputBody.querySelectorAll("td").forEach((td) => td.classList.remove("active-cell"));
  const input = elements.inputBody.querySelector(`[data-row="${rowIndex}"][data-col="${colIndex}"]`);
  if (input && input.parentElement) input.parentElement.classList.add("active-cell");
}

function buildInputTable() {
  const headerCells = ["<th>Step</th>"].concat(FEATURE_NAMES.map((name) => {
    const meta = FEATURE_META[name];
    const hint = meta.kind === "digital" ? "0/1" : meta.unit;
    return `<th title="${meta.desc}"><button type="button" class="col-help" data-feature="${name}">${name}<small>${hint}</small></button></th>`;
  }));
  elements.inputHead.innerHTML = `<tr>${headerCells.join("")}</tr>`;
  elements.inputBody.innerHTML = DEMO_WINDOW.map((row, rowIndex) => {
    const cells = [`<th class="row-label" scope="row">t${rowIndex + 1}<small>${rowIndex * 5} min</small></th>`];
    FEATURE_NAMES.forEach((name, colIndex) => {
      const meta = FEATURE_META[name];
      const step = meta.kind === "digital" ? "1" : "any";
      const min = meta.kind === "digital" ? 0 : "";
      const max = meta.kind === "digital" ? 1 : "";
      cells.push(`<td><input class="cell-input" data-row="${rowIndex}" data-col="${colIndex}" data-feature="${name}" type="number" step="${step}" ${min !== "" ? `min="${min}"` : ""} ${max !== "" ? `max="${max}"` : ""} value="${row[colIndex]}" aria-label="${name} row ${rowIndex + 1}"></td>`);
    });
    return `<tr>${cells.join("")}</tr>`;
  }).join("");

  elements.inputHead.querySelectorAll(".col-help").forEach((button) => {
    button.addEventListener("click", () => showFeatureFocus(button.dataset.feature));
  });
  elements.inputBody.querySelectorAll(".cell-input").forEach((input) => {
    input.addEventListener("focus", () => { showFeatureFocus(input.dataset.feature); setActiveCell(input.dataset.row, input.dataset.col); });
    input.addEventListener("click", () => { showFeatureFocus(input.dataset.feature); setActiveCell(input.dataset.row, input.dataset.col); });
    input.addEventListener("input", () => { syncJsonFromTable(); drawSampleCharts(); });
  });
}

function readWindowFromTable() {
  const windowData = [];
  for (let rowIndex = 0; rowIndex < 12; rowIndex += 1) {
    const row = [];
    for (let colIndex = 0; colIndex < FEATURE_NAMES.length; colIndex += 1) {
      const input = elements.inputBody.querySelector(`[data-row="${rowIndex}"][data-col="${colIndex}"]`);
      const raw = input.value.trim();
      if (raw === "") throw new Error(`Missing value at row ${rowIndex + 1}, ${FEATURE_NAMES[colIndex]}.`);
      const value = Number(raw);
      if (!Number.isFinite(value)) throw new Error(`Invalid number at row ${rowIndex + 1}, ${FEATURE_NAMES[colIndex]}.`);
      if (FEATURE_META[FEATURE_NAMES[colIndex]].kind === "digital" && value !== 0 && value !== 1) {
        throw new Error(`${FEATURE_NAMES[colIndex]} must be 0 or 1 (row ${rowIndex + 1}).`);
      }
      row.push(value);
    }
    windowData.push(row);
  }
  return windowData;
}

function loadWindowToTable(windowData) {
  if (!Array.isArray(windowData) || windowData.length !== 12) throw new Error("Window must contain exactly 12 rows.");
  windowData.forEach((row, rowIndex) => {
    if (!Array.isArray(row) || row.length !== FEATURE_NAMES.length) throw new Error(`Row ${rowIndex + 1} must contain exactly 15 values.`);
    row.forEach((value, colIndex) => {
      if (!Number.isFinite(Number(value))) throw new Error(`Invalid number at row ${rowIndex + 1}, ${FEATURE_NAMES[colIndex]}.`);
      const input = elements.inputBody.querySelector(`[data-row="${rowIndex}"][data-col="${colIndex}"]`);
      input.value = String(value);
    });
  });
  syncJsonFromTable();
  drawSampleCharts();
}

function syncJsonFromTable() {
  try {
    const payload = { instances: [readWindowFromTable()], scaled: elements.scaledInput.checked };
    elements.jsonInput.value = JSON.stringify(payload, null, 2);
  } catch (_error) {
    // keep last valid JSON visible while the user is editing incomplete values
  }
}

function parseWindowInput(text) {
  const parsed = JSON.parse(text);
  if (Array.isArray(parsed)) return { instances: [parsed], scaled: elements.scaledInput.checked };
  if (parsed && Array.isArray(parsed.instances)) {
    if (parsed.instances.length !== 1) throw new Error("This UI sends one window at a time. Provide exactly 1 item in instances.");
    return { instances: parsed.instances, scaled: Boolean(parsed.scaled) };
  }
  if (parsed && Array.isArray(parsed.window)) return { instances: [parsed.window], scaled: Boolean(parsed.scaled) };
  throw new Error("JSON must be a 12x15 array, or an object with instances containing one 12x15 window.");
}

function getPayload() {
  const windowData = readWindowFromTable();
  return { instances: [windowData], scaled: elements.scaledInput.checked };
}

function drawSensorTrace(svgId, featureIndex, valueId) {
  const svg = byId(svgId);
  let values;
  try { values = readWindowFromTable().map((row) => row[featureIndex]); }
  catch (_error) { values = DEMO_WINDOW.map((row) => row[featureIndex]); }
  const width = 320; const height = 110; const padding = 10;
  const minimum = Math.min(...values); const maximum = Math.max(...values);
  const range = maximum - minimum || 1;
  const point = (value, index) => {
    const x = padding + (index / (values.length - 1)) * (width - padding * 2);
    const y = height - padding - ((value - minimum) / range) * (height - padding * 2);
    return [x, y];
  };
  const points = values.map(point);
  const polyline = points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const area = `M ${points[0][0]} ${height - padding} L ${points.map(([x, y]) => `${x} ${y}`).join(" L ")} L ${points.at(-1)[0]} ${height - padding} Z`;
  svg.innerHTML = `
    <line class="sensor-gridline" x1="${padding}" y1="${height / 2}" x2="${width - padding}" y2="${height / 2}"></line>
    <line class="sensor-gridline" x1="${padding}" y1="${height - padding}" x2="${width - padding}" y2="${height - padding}"></line>
    <path class="sensor-area" d="${area}"></path>
    <polyline class="sensor-trace" points="${polyline}"></polyline>`;
  byId(valueId).textContent = number(values.at(-1), 3);
}

function drawSampleCharts() {
  drawSensorTrace("tp2Chart", 0, "tp2Latest");
  drawSensorTrace("oilChart", 5, "oilLatest");
  drawSensorTrace("motorChart", 6, "motorLatest");
}

function average(values) { return values.reduce((sum, value) => sum + value, 0) / values.length; }

function collectInputSignals(windowData) {
  const signals = [];
  const last = windowData[windowData.length - 1];
  const oil = windowData.map((row) => row[5]);
  const motor = windowData.map((row) => row[6]);
  const reservoir = windowData.map((row) => row[4]);
  const oilRise = oil[oil.length - 1] - oil[0];
  const motorMax = Math.max(...motor);
  const motorAvg = average(motor);
  const lpsCount = windowData.filter((row) => row[11] === 1).length;
  const oilLevelWarnings = windowData.filter((row) => row[13] === 1).length;

  if (oilLevelWarnings > 0) signals.push(`Oil level warning is active in ${oilLevelWarnings} of 12 readings.`);
  if (lpsCount > 0) signals.push(`Low-pressure signal (LPS) was active in ${lpsCount} of 12 readings.`);
  if (motorMax > 8.5 || motorAvg > 7.5) signals.push(`Motor current is high (max ${motorMax.toFixed(2)} A), which can indicate heavy load or stress.`);
  if (oilRise > 5) signals.push(`Oil temperature rises by ${oilRise.toFixed(2)} across the hour.`);
  if (Math.abs(last[4] - last[1]) > 2) signals.push(`Reservoir pressure and TP3 are far apart in the latest reading, which can indicate pressure imbalance.`);
  if (signals.length === 0) signals.push("No obvious warning flags were found in the basic sensor checks (oil level, low-pressure signal, motor/current spike, temperature rise)." );
  return signals;
}

function renderRecommendations(items) {
  elements.recommendationsList.innerHTML = "";
  items.forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    elements.recommendationsList.appendChild(li);
  });
}

function explainResult(windowData, prediction, failure, driftStatus) {
  const signals = collectInputSignals(windowData);
  const anomaly = Boolean(prediction.anomaly);
  const warning = Boolean(failure.failure_warning);
  const scoreGap = prediction.score - prediction.threshold;
  const riskGap = failure.probability - failure.threshold;

  let title = "Normal behavior";
  let tone = "good";
  let summary = "Both models think this 1-hour window looks normal. The sensor pattern is close to what the system learned as healthy operation.";
  const actions = [];

  if (anomaly && warning) {
    title = "High risk - unusual and failure-like";
    tone = "bad";
    summary = "Both models are concerned. The LSTM says this window does not look like normal compressor behavior, and the Logistic Regression model sees a pattern similar to past pre-failure periods.";
    actions.push("Inspect the compressor soon (pressure, leaks, oil level, and motor load).");
    actions.push("Compare this window with nearby time windows to confirm the issue is persistent, not a one-off spike.");
  } else if (anomaly && !warning) {
    title = "Unusual pattern detected";
    tone = "warn";
    summary = "The LSTM thinks this window is unusual compared to normal operation, but the failure-warning model is not strongly predicting an upcoming failure. This can be an early warning or a new operating pattern.";
    actions.push("Monitor the next few windows closely and check for sudden sensor changes.");
    actions.push("Review pressure/temperature/current trends before taking maintenance action.");
  } else if (!anomaly && warning) {
    title = "Failure-warning pattern detected";
    tone = "warn";
    summary = "The failure-warning model sees similarity to historical pre-failure behavior, even though the LSTM anomaly score is below its threshold. Treat this as a caution signal.";
    actions.push("Check maintenance indicators: oil level, low-pressure alarms, temperature, and motor current.");
    actions.push("Run another nearby window and inspect real-time sensor trends.");
  } else {
    actions.push("No urgent action from this window. Keep monitoring normally.");
    actions.push("If you expected a fault, try a real/raw window around the incident time (12 rows × 15 values). ");
  }

  actions.push(`Input checks: ${signals[0]}`);
  if (signals.length > 1) actions.push(`Another check: ${signals[1]}`);
  if (driftStatus && driftStatus !== "insufficient_data" && driftStatus !== "no_drift") {
    actions.push(`Drift monitor status is "${String(driftStatus).replaceAll("_", " ")}" - recent inputs may be different from training data, so review results carefully.`);
  }

  elements.resultSummary.className = `result-summary ${tone}`;
  elements.summaryTitle.textContent = title;
  elements.summaryText.textContent = summary;

  elements.anomalyNote.textContent = anomaly
    ? `Simple meaning: this 1-hour pattern looks different from normal. The score is ${number(prediction.score, 6)}, which is above the threshold ${number(prediction.threshold, 6)} (by ${number(Math.abs(scoreGap), 6)}).`
    : `Simple meaning: this 1-hour pattern looks close to normal. The score is ${number(prediction.score, 6)}, which is below the threshold ${number(prediction.threshold, 6)}.`;

  elements.failureNote.textContent = warning
    ? `Simple meaning: this window looks similar to past warning/failure periods. Risk is ${number(failure.probability * 100, 2)}% (threshold ${number(failure.threshold * 100, 2)}%, +${number(Math.abs(riskGap) * 100, 2)}%).`
    : `Simple meaning: this window does not strongly match past warning/failure periods. Risk is ${number(failure.probability * 100, 2)}% (threshold ${number(failure.threshold * 100, 2)}%).`;

  renderRecommendations(actions);
}

async function refreshHealth() {
  elements.docs.href = apiUrl("/docs");
  try {
    const [healthResponse, modelResponse] = await Promise.all([fetch(apiUrl("/health")), fetch(apiUrl("/model"))]);
    if (!healthResponse.ok || !modelResponse.ok) throw new Error(`API returned ${healthResponse.status}`);
    const health = await healthResponse.json(); const model = await modelResponse.json();
    setConnection(true, "API online"); elements.service.textContent = health.status; elements.service.className = "good";
    elements.uptime.textContent = `${Math.round(health.uptime_seconds)}s uptime`; elements.model.textContent = `v${health.model_version}`;
    elements.failureModel.textContent = health.failure_model_ready ? `v${health.failure_model_version}` : "offline";
    elements.failureModel.className = health.failure_model_ready ? "good" : "bad";
    elements.failureModelStatus.textContent = health.failure_model_ready ? "Logistic Regression ready" : "Classifier unavailable";
    elements.drift.textContent = String(health.drift.status).replaceAll("_", " "); elements.driftRows.textContent = `${health.drift.sample_rows} monitored rows`;
    elements.threshold.textContent = number(model.threshold); elements.resultThreshold.textContent = number(model.threshold);
    if (model.failure_classifier) {
      elements.failureThreshold.textContent = `${number(model.failure_classifier.threshold * 100, 2)}%`;
    }
  } catch (error) {
    setConnection(false, "API unavailable"); elements.service.textContent = "offline"; elements.service.className = "bad";
    elements.failureModel.textContent = "offline"; elements.failureModel.className = "bad"; elements.uptime.textContent = error.message;
  }
}

function setMode(mode) {
  const tableActive = mode === "table";
  elements.tableMode.hidden = !tableActive;
  elements.jsonMode.hidden = tableActive;
  document.querySelectorAll(".mode-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.mode === mode);
  });
  if (!tableActive) syncJsonFromTable();
}

document.querySelectorAll(".mode-button").forEach((button) => {
  button.addEventListener("click", () => setMode(button.dataset.mode));
});

elements.saveUrl.addEventListener("click", () => {
  localStorage.setItem("machinepulseApiUrl", normalizeUrl(elements.apiUrl.value));
  setError(); refreshHealth();
});

function applyPreset(name) {
  const preset = SAMPLE_PRESETS[name] || SAMPLE_PRESETS.neutral;
  elements.scaledInput.checked = Boolean(preset.scaled);
  loadWindowToTable(cloneWindow(preset.window));
  elements.sampleDesc.textContent = `${preset.label} example: ${preset.description}`;
  setError();
}

elements.loadSample.addEventListener("click", () => {
  applyPreset(elements.sampleSelect.value);
});

elements.sampleSelect.addEventListener("change", () => {
  applyPreset(elements.sampleSelect.value);
});

elements.clearRows.addEventListener("click", () => {
  const zeros = Array.from({ length: 12 }, () => Array.from({ length: FEATURE_NAMES.length }, () => 0));
  loadWindowToTable(zeros);
  setError();
});

elements.scaledInput.addEventListener("change", () => { syncJsonFromTable(); });
elements.applyJson.addEventListener("click", () => {
  try {
    const payload = parseWindowInput(elements.jsonInput.value);
    elements.scaledInput.checked = Boolean(payload.scaled);
    loadWindowToTable(payload.instances[0]);
    setMode("table");
    setError();
  } catch (error) {
    setError(error.message);
  }
});

elements.predict.addEventListener("click", async () => {
  setError(); elements.predict.disabled = true; elements.predict.querySelector("span").textContent = "Scoring window...";
  const started = performance.now();
  try {
    const payload = getPayload();
    const requestBody = JSON.stringify(payload);
    const [anomalyResponse, failureResponse] = await Promise.all([
      fetch(apiUrl("/predict"), { method: "POST", headers: { "Content-Type": "application/json" }, body: requestBody }),
      fetch(apiUrl("/predict/failure"), { method: "POST", headers: { "Content-Type": "application/json" }, body: requestBody })
    ]);
    const [result, failureResult] = await Promise.all([anomalyResponse.json(), failureResponse.json()]);
    if (!anomalyResponse.ok) throw new Error(result.detail || `Anomaly API returned ${anomalyResponse.status}`);
    if (!failureResponse.ok) throw new Error(failureResult.detail || `Failure API returned ${failureResponse.status}`);

    const prediction = result.predictions[0]; const failure = failureResult.predictions[0];
    const elapsed = performance.now() - started;
    const scoreScale = prediction.anomaly
      ? Math.max(prediction.score * 1.15, prediction.threshold * 1.6, 0.1)
      : Math.max(prediction.threshold * 1.6, prediction.score * 1.25, 0.1);
    const riskScale = Math.max(failure.threshold * 1.3, failure.probability * 1.2, 0.2, 1);
    elements.empty.hidden = true; elements.content.hidden = false; elements.decision.textContent = prediction.label;
    elements.decisionIcon.textContent = prediction.anomaly ? "!" : "OK"; elements.decisionWrap.classList.toggle("normal", !prediction.anomaly);
    elements.score.textContent = number(prediction.score, 6); elements.resultThreshold.textContent = number(prediction.threshold, 6);
    elements.scoreBar.style.width = `${Math.min((prediction.score / scoreScale) * 100, 100)}%`;
    elements.thresholdMarker.style.left = `${Math.min((prediction.threshold / scoreScale) * 100, 100)}%`;
    elements.scoreScaleLabel.textContent = `scale 0 to ${number(scoreScale, 3)} (marker = threshold)`;
    elements.failureLabel.textContent = String(failure.label).replaceAll("_", " ");
    elements.failureProbability.textContent = `${number(failure.probability * 100, 2)}%`;
    elements.failureThreshold.textContent = `${number(failure.threshold * 100, 2)}%`;
    elements.riskBar.style.width = `${Math.min((failure.probability / riskScale) * 100, 100)}%`;
    elements.riskMarker.style.left = `${Math.min((failure.threshold / riskScale) * 100, 100)}%`;
    elements.riskScaleLabel.textContent = `scale 0 to ${number(riskScale * 100, 1)}% (marker = threshold)`;
    elements.failureDecision.classList.toggle("warning", failure.failure_warning);
    elements.requestId.textContent = `anomaly request ${result.request_id} | drift ${result.drift.status}`;
    elements.failureRequestId.textContent = `failure request ${failureResult.request_id} | max row probability`;
    elements.latency.textContent = `${Math.round(elapsed)} ms round trip`;
    explainResult(payload.instances[0], prediction, failure, result.drift?.status);
    drawSampleCharts();
    refreshHealth();
    elements.content.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) { setError(error.message); }
  finally { elements.predict.disabled = false; elements.predict.querySelector("span").textContent = "Run live prediction"; }
});

buildInputTable();
showFeatureFocus("TP2");
elements.sampleSelect.value = "neutral";
applyPreset("neutral");
refreshHealth();
setInterval(refreshHealth, 30000);
