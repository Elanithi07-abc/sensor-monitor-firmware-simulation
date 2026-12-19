# Sensor Monitor – Simulated Firmware (Task 2)

All data is **synthetic practice data** (from the supplied `practice-data.csv`). No real systems, credentials or personal data are used.

## Contents (all files are in the repository root)
| File | Purpose |
|---|---|
| `simulator.py` | Simulator code (Python 3 standard library only) |
| `practice-data.csv` | Supplied input (24 samples) |
| `mock-input.json` | Supplied mock input (same 24 samples, JSON) |
| `data-dictionary.csv` | Field meanings |
| `run_validation.py` | Runs validation cases, writes evidence |
| `simulated-output.csv` | Per-sample result (original fields + `state`, `reason`) |
| `transitions.csv` | Per-sensor state-change log |
| `validation-results.csv` | Completed validation template (T01-T03 + 2 extra) |

## Workflow (original -> output)
`practice-data.csv` -> `simulator.py` (read each sample, validate, apply threshold logic, track per-sensor state) -> `simulated-output.csv` + `transitions.csv` -> `run_validation.py` -> `validation-results.csv`.

## Setup & run
Requires Python 3.8+, no packages. Run from the repository folder:
```
python3 simulator.py practice-data.csv
python3 run_validation.py
```
Expected: `SUMMARY {"total": 24, "NORMAL": 11, "ALARM": 13, "INVALID": 0}` and all validation rows PASS.

## Logic
- Each row is one simulated sensor read.
- `value > threshold` → **ALARM**; otherwise **NORMAL**.
- Invalid rows → **INVALID** with a reason; the simulator never crashes on bad input.
- A per-sensor state machine (`INIT → NORMAL/ALARM`) logs every change to `transitions.csv`.

## Assumptions & decisions
1. `value == threshold` is NORMAL (alarm only when the limit is exceeded). The brief does not specify; this is my choice.
2. Thresholds must be > 0; sensors limited to voltage/current/temperature; statuses to open/pending/closed (taken from the data).
3. Timestamps must be ISO `YYYY-MM-DDTHH:MM:SSZ`; `sample_id` kept as text; duplicates are INVALID.
4. The `status` column (open/pending/closed) is a record workflow field; it is preserved but does not affect ALARM/NORMAL.
5. Rows are processed in file order (no time sorting).
6. Expected values in validation were worked out by hand from the data, not from simulator output.

## Limitations
- Simulation only: no real hardware, timing, interrupts, ADC noise, debouncing or hysteresis.
- Single fixed threshold per row; no units or range checks per sensor type.
- Validation covers a small set of cases (5), not exhaustive testing.
