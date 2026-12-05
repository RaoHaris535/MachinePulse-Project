const config = window.MACHINEPULSE_CONFIG || {};
const FEATURE_NAMES = ["TP2","TP3","H1","DV_pressure","Reservoirs","Oil_temperature","Motor_current","COMP","DV_eletric","Towers","MPG","LPS","Pressure_switch","Oil_level","Caudal_impulses"];
const FEATURE_META = {
  TP2:{unit:"bar",kind:"analog",min:-1,max:20,desc:"Compressor pressure"},
  TP3:{unit:"bar",kind:"analog",min:-1,max:20,desc:"Pneumatic panel pressure"},
  H1:{unit:"bar",kind:"analog",min:-1,max:20,desc:"Cyclonic separator discharge pressure drop"},
  DV_pressure:{unit:"bar",kind:"analog",min:-1,max:20,desc:"Air-dryer tower discharge pressure drop (0 can mean under load)"},
  Reservoirs:{unit:"bar",kind:"analog",min:-1,max:20,desc:"Downstream reservoir pressure"},
  Oil_temperature:{unit:"°C",kind:"analog",min:0,max:150,desc:"Compressor oil temperature"},
  Motor_current:{unit:"A",kind:"analog",min:-1,max:50,desc:"Motor phase current (~0 off, ~4 offloaded, ~7 load, ~9 start)"},
  COMP:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Air intake valve (1=no intake/off or offloaded)"},
  DV_eletric:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Outlet valve (1=under load)"},
  Towers:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Drying tower selector (0=tower 1, 1=tower 2)"},
  MPG:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Load-start signal when APU pressure < ~8.2 bar"},
  LPS:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Low pressure signal (< ~7 bar)"},
  Pressure_switch:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Discharge/pilot control valve signal"},
  Oil_level:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Oil level warning (1=below expected)"},
  Caudal_impulses:{unit:"0/1",kind:"digital",min:0,max:1,desc:"Airflow pulse count signal"}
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

const byId = (id) => document.getElementById(id);
const elements = {
  apiUrl: byId("apiUrl"), saveUrl: byId("saveUrl"), predict: byId("predictButton"), docs: byId("docsLink"),
  connection: byId("connectionText"), service: byId("serviceStatus"), uptime: byId("uptime"),
  model: byId("modelVersion"), failureModel: byId("failureModelVersion"), failureModelStatus: byId("failureModelStatus"),
  drift: byId("driftStatus"), driftRows: byId("driftRows"), threshold: byId("threshold"),
  error: byId("errorBox"), empty: byId("resultEmpty"), content: byId("resultContent"), decision: byId("decisionLabel"),
  decisionIcon: byId("decisionIcon"), decisionWrap: document.querySelector(".decision"), score: byId("score"),
  resultThreshold: byId("resultThreshold"), scoreBar: byId("scoreBar"), thresholdMarker: byId("thresholdMarker"),
  requestId: byId("requestId"), latency: byId("latency"), failureDecision: byId("failureDecision"),
  failureLabel: byId("failureLabel"), failureProbability: byId("failureProbability"), failureThreshold: byId("failureThreshold"),
  failureRequestId: byId("failureRequestId"),
  inputHead: byId("inputHead"), inputBody: byId("inputBody"), scaledInput: byId("scaledInput"),
  loadSample: byId("loadSample"), clearRows: byId("clearRows"), jsonInput: byId("jsonInput"), applyJson: byId("applyJson"),
  tableMode: byId("tableMode"), jsonMode: byId("jsonMode")
};

const normalizeUrl = (value) => value.trim().replace(/\/$/, "");
const storedUrl = localStorage.getItem("machinepulseApiUrl");
elements.apiUrl.value = storedUrl || config.defaultApiUrl || "http://localhost:8000";

function apiUrl(path = "") { return `${normalizeUrl(elements.apiUrl.value)}${path}`; }
function setError(message = "") { elements.error.hidden = !message; elements.error.textContent = message; }
function setConnection(online, text) {
  const badge = elements.connection.closest(".connection");
  badge.classList.toggle("online", online);
  badge.classList.toggle("offline", !online);
  elements.connection.textContent = text;
}
function number(value, digits = 4) { return Number(value).toFixed(digits); }
function cloneWindow(values) { return values.map((row) => row.slice()); }

function buildInputTable() {
  const headerCells = ["<th>Step</th>"].concat(FEATURE_NAMES.map((name) => {
    const meta = FEATURE_META[name];
    const hint = meta.kind === "digital" ? "0/1" : meta.unit;
    return `<th title="${meta.desc} (${hint})">${name}<small>${hint}</small></th>`;
  }));
  elements.inputHead.innerHTML = `<tr>${headerCells.join("")}</tr>`;
  elements.inputBody.innerHTML = DEMO_WINDOW.map((row, rowIndex) => {
    const cells = [`<th class="row-label" scope="row">t${rowIndex + 1}<small>${rowIndex * 5} min</small></th>`];
    FEATURE_NAMES.forEach((name, colIndex) => {
      const meta = FEATURE_META[name];
      const step = meta.kind === "digital" ? "1" : "any";
      const min = meta.kind === "digital" ? 0 : "";
      const max = meta.kind === "digital" ? 1 : "";
      cells.push(`<td><input class="cell-input" data-row="${rowIndex}" data-col="${colIndex}" type="number" step="${step}" ${min !== "" ? `min="${min}"` : ""} ${max !== "" ? `max="${max}"` : ""} value="${row[colIndex]}" aria-label="${name} row ${rowIndex + 1}"></td>`);
    });
    return `<tr>${cells.join("")}</tr>`;
  }).join("");
  elements.inputBody.querySelectorAll(".cell-input").forEach((input) => {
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
    if (model.failure_classifier) elements.failureThreshold.textContent = number(model.failure_classifier.threshold, 6);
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

elements.loadSample.addEventListener("click", () => {
  elements.scaledInput.checked = true;
  loadWindowToTable(cloneWindow(DEMO_WINDOW));
  setError();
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
    const elapsed = performance.now() - started; const scale = Math.max(prediction.score, prediction.threshold) * 1.25;
    elements.empty.hidden = true; elements.content.hidden = false; elements.decision.textContent = prediction.label;
    elements.decisionIcon.textContent = prediction.anomaly ? "!" : "OK"; elements.decisionWrap.classList.toggle("normal", !prediction.anomaly);
    elements.score.textContent = number(prediction.score, 6); elements.resultThreshold.textContent = number(prediction.threshold, 6);
    elements.scoreBar.style.width = `${Math.min((prediction.score / scale) * 100, 100)}%`;
    elements.thresholdMarker.style.left = `${Math.min((prediction.threshold / scale) * 100, 100)}%`;
    elements.failureLabel.textContent = String(failure.label).replaceAll("_", " ");
    elements.failureProbability.textContent = number(failure.probability, 6); elements.failureThreshold.textContent = number(failure.threshold, 6);
    elements.failureDecision.classList.toggle("warning", failure.failure_warning);
    elements.requestId.textContent = `anomaly request ${result.request_id} | drift ${result.drift.status}`;
    elements.failureRequestId.textContent = `failure request ${failureResult.request_id} | max row probability`;
    elements.latency.textContent = `${Math.round(elapsed)} ms round trip`;
    drawSampleCharts();
    refreshHealth();
  } catch (error) { setError(error.message); }
  finally { elements.predict.disabled = false; elements.predict.querySelector("span").textContent = "Run live prediction"; }
});

buildInputTable();
elements.scaledInput.checked = true;
syncJsonFromTable();
drawSampleCharts();
refreshHealth();
setInterval(refreshHealth, 30000);
