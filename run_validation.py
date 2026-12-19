#!/usr/bin/env python3
"""Runs validation cases, fills validation-template.csv with observed results.
Expected values are written by hand (independent of simulator code)."""
import csv, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import simulator as sim

ROOT = os.path.join(os.path.dirname(__file__), "..")
rows = []

def case(tid, name, expected, observed, evidence):
    rows.append({"test_id": tid, "test_case": name, "expected": expected,
                 "observed": observed,
                 "pass_fail": "PASS" if expected == observed else "FAIL",
                 "evidence": evidence})

# T01 normal input: hand-counted from practice-data.csv (value > threshold)
res, tr, s = sim.simulate(sim.load(os.path.join(ROOT, "data/practice-data.csv")))
exp_alarm_ids = [3,4,7,8,9,12,14,15,18,19,21,23,24]
obs_alarm_ids = [int(r["sample_id"][-4:]) for r in res if r["state"] == "ALARM"]
case("T01", "Normal input",
     "24 samples: 13 ALARM (ids %s), 11 NORMAL, 0 INVALID" % exp_alarm_ids,
     "%d samples: %d ALARM (ids %s), %d NORMAL, %d INVALID" % (
         s["total"], s["ALARM"], obs_alarm_ids, s["NORMAL"], s["INVALID"]),
     "output/simulated-output.csv, output/transitions.csv")

# T02 missing/empty input: empty file and record with empty fields
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "empty.csv"); open(p, "w").close()
    _, _, s_empty = sim.simulate(sim.load(p))
res2, _, s2 = sim.simulate([{"sample_id": "X-1", "timestamp": "2026-01-01T00:00:00Z",
                             "sensor": "voltage", "value": "", "threshold": "50", "status": "open"}])
case("T02", "Missing or empty input",
     "Empty file -> 0 samples, no crash; empty value -> INVALID (missing field: value)",
     "Empty file -> %d samples, no crash; empty value -> %s (%s)" % (
         s_empty["total"], res2[0]["state"], res2[0]["reason"]),
     "tests/run_validation.py T02 block")

# T03 constraint violation
bad = [
 {"sample_id": "B1", "timestamp": "2026-01-01T00:00:00Z", "sensor": "voltage", "value": "abc", "threshold": "50", "status": "open"},
 {"sample_id": "B2", "timestamp": "2026-01-01T00:00:00Z", "sensor": "voltage", "value": "10", "threshold": "-5", "status": "open"},
 {"sample_id": "B3", "timestamp": "2026-01-01T00:00:00Z", "sensor": "pressure", "value": "10", "threshold": "50", "status": "open"},
 {"sample_id": "B4", "timestamp": "2026-01-01T00:00:00Z", "sensor": "voltage", "value": "10", "threshold": "50", "status": "weird"},
 {"sample_id": "B5", "timestamp": "2026-01-01T00:00:00Z", "sensor": "voltage", "value": "10", "threshold": "50", "status": "open"},
 {"sample_id": "B5", "timestamp": "2026-01-01T01:00:00Z", "sensor": "voltage", "value": "10", "threshold": "50", "status": "open"},
]
r3, _, s3 = sim.simulate(bad)
case("T03", "Constraint violation",
     "5 INVALID, 1 NORMAL; reasons: non-numeric value/threshold; threshold must be > 0; unknown sensor: pressure; unknown status: weird; duplicate sample_id",
     "%d INVALID, %d NORMAL; reasons: %s" % (s3["INVALID"], s3["NORMAL"],
                                              "; ".join(r["reason"] for r in r3 if r["reason"])),
     "tests/run_validation.py T03 block")

# T04 boundary: value == threshold is NORMAL, value just above is ALARM
r4, _, _ = sim.simulate([
 {"sample_id": "E1", "timestamp": "2026-01-01T00:00:00Z", "sensor": "current", "value": "50", "threshold": "50", "status": "open"},
 {"sample_id": "E2", "timestamp": "2026-01-01T01:00:00Z", "sensor": "current", "value": "51", "threshold": "50", "status": "open"}])
case("T04", "Boundary: value equals threshold (extra)",
     "E1 NORMAL, E2 ALARM", "E1 %s, E2 %s" % (r4[0]["state"], r4[1]["state"]),
     "tests/run_validation.py T04 block")

# T05 JSON mock input gives identical result to CSV
rj, _, sj = sim.simulate(sim.load(os.path.join(ROOT, "data/mock-input.json")))
case("T05", "JSON mock input matches CSV (extra)",
     "24 samples: 13 ALARM, 11 NORMAL", "%d samples: %d ALARM, %d NORMAL" % (sj["total"], sj["ALARM"], sj["NORMAL"]),
     "data/mock-input.json")

out = os.path.join(ROOT, "output/validation-results.csv")
os.makedirs(os.path.dirname(out), exist_ok=True)
sim.write_csv(out, rows, ["test_id","test_case","expected","observed","pass_fail","evidence"])
for r in rows: print(r["test_id"], r["pass_fail"], "|", r["observed"])
sys.exit(0 if all(r["pass_fail"] == "PASS" for r in rows) else 1)
