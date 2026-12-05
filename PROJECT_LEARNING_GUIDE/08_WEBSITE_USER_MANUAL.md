# 08 - Website / User Manual

This is a practical guide for using the MachinePulse dashboard (`frontend/`).

## 1. What the website is for

The dashboard lets you:
- check if the API and both models are ready,
- enter a 1-hour sensor window (12 rows x 15 sensors),
- run live prediction,
- see anomaly result (LSTM) and failure-warning result (Logistic Regression),
- read a plain-language explanation and recommended actions.

## 2. Pages / sections (single-page app)

The app is one page (`frontend/index.html`) with these sections:

1. **Top bar** - brand + API status badge (`API unavailable/online`).
2. **Hero section** - project summary, API URL field, Save URL, Run live prediction, Open API docs, metrics cards.
3. **Prediction workspace**
   - Left: Sensor Window Input (Table/JSON, demo preset, scaled toggle, load/clear, feature focus)
   - Right: Prediction Result (summary, anomaly score, failure risk, recommendations)
4. **Sensor traces** - TP2, Oil temperature, Motor current charts (SVG).
5. **Feature guide** - meaning/range/effect for each sensor.
6. **Footer** - notes LSTM + Logistic Regression and Phase 1 reference profile.

## 3. What each main control does

| Control | What it does |
|---|---|
| API base URL input | Sets backend URL used by frontend (`localStorage` key `machinepulseApiUrl`). |
| Save URL | Saves URL and refreshes health/model status. |
| Run live prediction | Sends current 12x15 window to `/predict` and `/predict/failure`. |
| Open API docs | Opens `<API_URL>/docs` (FastAPI Swagger). |
| Table / JSON mode buttons | Switch between editable table and raw JSON payload editor. |
| Demo example dropdown | Selects preset: Low extreme / Low / Neutral / Max / Max extreme. |
| Load example | Loads selected preset into table and JSON. |
| Values already scaled checkbox | Sets `scaled` flag in payload. Checked = values already standardized. |
| Clear values | Fills table with zeros. |
| Apply JSON | Parses JSON, validates shape/count, loads into table. |
| Column header / table cell click | Shows “Selected sensor” explanation (meaning, range, effect). |

## 4. Input format (important)

The model expects **one window**:
- **12 rows** = 12 readings (5-minute interval) = 1 hour
- **15 columns** = sensor features in exact order

Feature order:
`TP2, TP3, H1, DV_pressure, Reservoirs, Oil_temperature, Motor_current, COMP, DV_eletric, Towers, MPG, LPS, Pressure_switch, Oil_level, Caudal_impulses`

Payload example:
```json
{
  "instances": [
    [ ...15 values... ],
    ... 12 rows total ...
  ],
  "scaled": true
}
```

`scaled: false` means raw sensor units (API scales analog features using saved scaler).  
`scaled: true` means values are already scaled.

## 5. What happens when you click “Run live prediction”

Frontend (`frontend/app.js`) does this:
1. Clears previous error.
2. Disables button and shows “Scoring window...”.
3. Builds payload from table (`getPayload()` / `readWindowFromTable()`).
4. Sends two parallel POST requests:
   - `/predict` (LSTM anomaly)
   - `/predict/failure` (Logistic Regression failure warning)
5. Parses both JSON responses.
6. If either response not OK, shows error.
7. Updates UI:
   - anomaly label/score/threshold/bar
   - failure label/risk/threshold/bar
   - request IDs and drift status
   - plain-language summary and recommendations
8. Refreshes health and scrolls result into view.

## 6. How to read the result

### A. Model decision (Anomaly / LSTM)
- **Score** = reconstruction error (how badly LSTM reconstructed the window).
- **Threshold** = validation-selected cutoff.
- **Anomaly** if score >= threshold; otherwise normal.

Simple meaning: higher score = more unusual than normal patterns.

### B. Failure-warning model (Logistic Regression)
- **Risk** = maximum 5-minute row probability inside the 1-hour window (percent shown in UI).
- **Threshold** = validation-selected cutoff.
- **Failure warning** if risk >= threshold.

Simple meaning: higher risk = more similar to historical pre-failure/warning periods.

### C. Combined summary
The UI generates a plain-language message:
- both normal
- anomaly only
- failure warning only
- both warning/anomaly (highest concern)

It also shows recommended actions (monitor, inspect sensors, compare nearby windows etc.).

## 7. What the charts show

The three SVG charts plot the current input window values (from table):
- **TP2** (compressor pressure)
- **Oil temperature**
- **Motor current**

They help you visually see trends in the selected 1-hour window. They are input visualizations, not model internals.

## 8. Errors and validation (actual behavior)

Frontend-side validation:
- missing value in table cell -> error
- non-numeric value -> error
- digital feature not 0/1 -> error
- JSON shape/count invalid -> error
- one-window only in UI (`instances` must contain exactly 1)

API-side validation (`api/schemas.py`, `inference.py`):
- wrong shape (must be batch x 12 x 15)
- non-finite numbers
- model artifacts not ready -> 503
- invalid input -> 422

## 9. First-time demo script (for evaluator)

1. Open dashboard (local `http://localhost:8080` or live Vercel URL).
2. Point out **API online** badge and model versions.
3. Explain: this is a train APU compressor sensor system (MetroPT-3), not car engine.
4. Select **Neutral** preset and click **Load example** (scaled demo values).
5. Click **Run live prediction**.
6. Explain result: LSTM anomaly score vs threshold + Logistic Regression risk vs threshold.
7. Switch to **Max extreme** preset, load it, run prediction again.
8. Show how score/risk and summary/recommendations change.
9. Click a table cell (e.g., Oil_temperature or LPS) to show sensor meaning/range/effect.
10. Open **API docs** (`/docs`) to show real endpoints.

## 10. Notes / limitations in UI

- UI sends one window at a time (API supports batch).
- Demo presets are hardcoded in frontend for convenience.
- Result explanation text is rule-based (not an LLM).
- If Render free service is sleeping, first request may be slow.
