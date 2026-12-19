#!/usr/bin/env python3
"""Simulated sensor-monitor firmware (synthetic data only).

Each sample is one simulated sensor "read". Threshold state logic:
  value >  threshold -> ALARM
  value <= threshold -> NORMAL   (equal counts as NORMAL; see README)
  bad record         -> INVALID  (never crashes; reason recorded)
The simulator also tracks a per-sensor state machine and logs transitions
(e.g. voltage NORMAL -> ALARM), like firmware reporting state changes.

Usage: python3 simulator.py INPUT(.csv|.json) [-o output.csv] [-t transitions.csv]
"""
import argparse, csv, json, sys
from datetime import datetime

SENSORS = {"voltage", "current", "temperature"}
STATUSES = {"open", "pending", "closed"}
FIELDS = ["sample_id", "timestamp", "sensor", "value", "threshold", "status"]


def load(path):
    """Read CSV or JSON into a list of dicts. Empty file -> []."""
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8") as f:
            text = f.read().strip()
        return json.loads(text) if text else []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def validate(rec):
    """Return (value, threshold, error). error is None when record is valid."""
    for k in FIELDS:
        if rec.get(k) is None or str(rec[k]).strip() == "":
            return None, None, f"missing field: {k}"
    try:
        datetime.strptime(str(rec["timestamp"]), "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None, None, "bad timestamp"
    if rec["sensor"] not in SENSORS:
        return None, None, f"unknown sensor: {rec['sensor']}"
    if rec["status"] not in STATUSES:
        return None, None, f"unknown status: {rec['status']}"
    try:
        value, threshold = float(rec["value"]), float(rec["threshold"])
    except (TypeError, ValueError):
        return None, None, "non-numeric value/threshold"
    if value != value or threshold != threshold:  # NaN
        return None, None, "NaN value/threshold"
    if threshold <= 0:
        return None, None, "threshold must be > 0"
    return value, threshold, None


def simulate(records):
    """Run the simulation. Returns (results, transitions, summary)."""
    results, transitions = [], []
    last_state = {}          # sensor -> last valid state
    seen_ids = set()
    for rec in records:
        value, threshold, err = validate(rec)
        sid = str(rec.get("sample_id", "")).strip()
        if err is None and sid in seen_ids:
            err = "duplicate sample_id"
        seen_ids.add(sid)
        if err:
            state, reason = "INVALID", err
        else:
            state = "ALARM" if value > threshold else "NORMAL"
            reason = ""
            s = rec["sensor"]
            if last_state.get(s) != state:
                transitions.append({"timestamp": rec["timestamp"], "sensor": s,
                                    "from": last_state.get(s, "INIT"), "to": state,
                                    "sample_id": sid})
            last_state[s] = state
        results.append({**{k: rec.get(k, "") for k in FIELDS},
                        "state": state, "reason": reason})
    summary = {"total": len(results)}
    for st in ("NORMAL", "ALARM", "INVALID"):
        summary[st] = sum(r["state"] == st for r in results)
    return results, transitions, summary


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input")
    ap.add_argument("-o", "--output", default="output/simulated-output.csv")
    ap.add_argument("-t", "--transitions", default="output/transitions.csv")
    a = ap.parse_args(argv)
    results, trans, summary = simulate(load(a.input))
    write_csv(a.output, results, FIELDS + ["state", "reason"])
    write_csv(a.transitions, trans, ["timestamp", "sensor", "from", "to", "sample_id"])
    print("SUMMARY", json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
