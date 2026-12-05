# Contributor Changes

## Summary

Added a custom sensor-input workflow to the MachinePulse frontend dashboard so users can enter their own 1-hour sensor window values and run live predictions from the UI (instead of only using the hardcoded demo sample).

## Changes made

### 1. Frontend custom input (dashboard)

- Added an **editable 12 x 15 input table** for one prediction window.
  - 12 rows = 12 readings, 5 minutes apart, in chronological order (1 hour).
  - 15 columns = MetroPT-3 sensor features in the required model order.
- Added a **JSON input mode** so users can paste a window as JSON and apply it to the table.
- Added a **`Values already scaled` toggle**:
  - `scaled: false` (recommended for real readings): enter raw sensor values; the API applies the Phase 1 scaler.
  - `scaled: true`: values are already standardized with the training scaler (demo sample uses this).
- Added **Load demo sample** and **Clear values** actions.
- Updated prediction flow to send the current user-edited window to both endpoints:
  - `POST /predict` (LSTM Autoencoder anomaly detection)
  - `POST /predict/failure` (Logistic Regression failure-warning risk)
- Updated sensor charts to reflect the current window in the editor.

### 2. Feature/value guide in UI

Added a "What each value means" section explaining:

- The 12 x 15 window format and why the full 1-hour window is required.
- Each of the 15 features, including units/type and meaning.
- What changes when values are edited (model sees a different pattern; score/risk may move above/below threshold).
- Clarified that outputs are anomaly/risk signals, not a component-level root-cause diagnosis.

## Feature reference (12 x 15)

| # | Feature | Type / raw unit | Meaning |
|---|---|---|---|
| 1 | `TP2` | analog, bar (-1 to 20) | Compressor pressure |
| 2 | `TP3` | analog, bar (-1 to 20) | Pneumatic panel pressure |
| 3 | `H1` | analog, bar (-1 to 20) | Pressure drop when cyclonic separator discharges |
| 4 | `DV_pressure` | analog, bar (-1 to 20) | Air-dryer tower discharge pressure drop (near 0 can indicate compressor under load) |
| 5 | `Reservoirs` | analog, bar (-1 to 20) | Downstream reservoir pressure (usually close to TP3) |
| 6 | `Oil_temperature` | analog, °C (0 to 150) | Compressor oil temperature |
| 7 | `Motor_current` | analog, A (-1 to 50) | Motor phase current (~0 off, ~4 offloaded, ~7 under load, ~9 starting) |
| 8 | `COMP` | digital, 0/1 | Air intake valve signal (1 = no intake / off or offloaded) |
| 9 | `DV_eletric` | digital, 0/1 | Outlet valve signal (1 = under load) |
| 10 | `Towers` | digital, 0/1 | Drying tower selector (0 = tower 1, 1 = tower 2) |
| 11 | `MPG` | digital, 0/1 | Load-start signal when APU pressure drops below ~8.2 bar |
| 12 | `LPS` | digital, 0/1 | Low-pressure signal (active when pressure < ~7 bar) |
| 13 | `Pressure_switch` | digital, 0/1 | Discharge/pilot control valve signal |
| 14 | `Oil_level` | digital, 0/1 | Oil level warning (1 = below expected level) |
| 15 | `Caudal_impulses` | digital, 0/1 | Airflow pulse signal from APU to reservoirs |

## Files changed

- `frontend/index.html` - added input editor UI (table/JSON), controls, and feature guide section.
- `frontend/app.js` - added input table generation/validation, JSON parse/apply, payload construction from user input, and chart updates from edited values.
- `frontend/styles.css` - added styles for input editor, table, JSON mode, and guide cards.
- `CONTRIBUTOR_CHANGES.md` - this change log.

## Expected JSON payload (one window)

```json
{
  "instances": [
    [
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    ]
  ],
  "scaled": false
}
```

## Verification

- `node --check frontend/app.js` passed.
- `git diff --check` passed.

No backend/model/API logic was changed in this update (frontend-only change).

## Notes

- These changes are local unless committed and pushed.
- Existing unrelated untracked files (`playwright_demo.py`, `playwright_guide.py`, `playwright_integration_demo.py`) were not modified or included.
- The deployed Vercel site will reflect this change only after the updated frontend is deployed/pushed.
