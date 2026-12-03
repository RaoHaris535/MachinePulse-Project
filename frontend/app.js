const config = window.MACHINEPULSE_CONFIG || {};
const zeroRow = Array(15).fill(0);
const samplePayload = { instances: [Array.from({ length: 12 }, () => [...zeroRow])], scaled: true };

const byId = (id) => document.getElementById(id);
const elements = {
  apiUrl: byId("apiUrl"), saveUrl: byId("saveUrl"), predict: byId("predictButton"), docs: byId("docsLink"),
  connection: byId("connectionText"), dot: byId("connectionDot"), service: byId("serviceStatus"), uptime: byId("uptime"),
  model: byId("modelVersion"), drift: byId("driftStatus"), driftRows: byId("driftRows"), threshold: byId("threshold"),
  error: byId("errorBox"), empty: byId("resultEmpty"), content: byId("resultContent"), decision: byId("decisionLabel"),
  decisionIcon: byId("decisionIcon"), decisionWrap: document.querySelector(".decision"), score: byId("score"), resultThreshold: byId("resultThreshold"),
  scoreBar: byId("scoreBar"), thresholdMarker: byId("thresholdMarker"), requestId: byId("requestId"), latency: byId("latency")
};

const normalizeUrl = (value) => value.trim().replace(/\/$/, "");
const storedUrl = localStorage.getItem("machinepulseApiUrl");
elements.apiUrl.value = storedUrl || config.defaultApiUrl || "http://localhost:8000";

function apiUrl(path = "") { return `${normalizeUrl(elements.apiUrl.value)}${path}`; }
function setError(message = "") { elements.error.hidden = !message; elements.error.textContent = message; }
function setConnection(online, text) {
  const badge = elements.connection.closest(".connection");
  badge.classList.toggle("online", online); badge.classList.toggle("offline", !online); elements.connection.textContent = text;
}
function number(value, digits = 4) { return Number(value).toFixed(digits); }

async function refreshHealth() {
  elements.docs.href = apiUrl("/docs");
  try {
    const [healthResponse, modelResponse] = await Promise.all([fetch(apiUrl("/health")), fetch(apiUrl("/model"))]);
    if (!healthResponse.ok || !modelResponse.ok) throw new Error(`API returned ${healthResponse.status}`);
    const health = await healthResponse.json(); const model = await modelResponse.json();
    setConnection(true, "API online"); elements.service.textContent = health.status; elements.service.className = "good";
    elements.uptime.textContent = `${Math.round(health.uptime_seconds)}s uptime`; elements.model.textContent = `v${health.model_version}`;
    elements.drift.textContent = health.drift.status.replaceAll("_", " "); elements.driftRows.textContent = `${health.drift.sample_rows} monitored rows`;
    elements.threshold.textContent = number(model.threshold); elements.resultThreshold.textContent = number(model.threshold);
  } catch (error) {
    setConnection(false, "API unavailable"); elements.service.textContent = "offline"; elements.service.className = "bad";
    elements.uptime.textContent = error.message;
  }
}

elements.saveUrl.addEventListener("click", () => { localStorage.setItem("machinepulseApiUrl", normalizeUrl(elements.apiUrl.value)); setError(); refreshHealth(); });
elements.predict.addEventListener("click", async () => {
  setError(); elements.predict.disabled = true; elements.predict.querySelector("span").textContent = "Scoring window…";
  const started = performance.now();
  try {
    const response = await fetch(apiUrl("/predict"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(samplePayload) });
    const result = await response.json(); if (!response.ok) throw new Error(result.detail || `API returned ${response.status}`);
    const prediction = result.predictions[0]; const elapsed = performance.now() - started; const scale = Math.max(prediction.score, prediction.threshold) * 1.25;
    elements.empty.hidden = true; elements.content.hidden = false; elements.decision.textContent = prediction.label;
    elements.decisionIcon.textContent = prediction.anomaly ? "!" : "✓"; elements.decisionWrap.classList.toggle("normal", !prediction.anomaly);
    elements.score.textContent = number(prediction.score, 6); elements.resultThreshold.textContent = number(prediction.threshold, 6);
    elements.scoreBar.style.width = `${Math.min((prediction.score / scale) * 100, 100)}%`; elements.thresholdMarker.style.left = `${Math.min((prediction.threshold / scale) * 100, 100)}%`;
    elements.requestId.textContent = `request ${result.request_id} · drift ${result.drift.status}`; elements.latency.textContent = `${Math.round(elapsed)} ms round trip`;
    refreshHealth();
  } catch (error) { setError(error.message); }
  finally { elements.predict.disabled = false; elements.predict.querySelector("span").textContent = "Run live prediction"; }
});

refreshHealth();
setInterval(refreshHealth, 30000);
