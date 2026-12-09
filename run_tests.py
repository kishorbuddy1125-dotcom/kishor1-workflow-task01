"""Executes the validation cases and writes observed results to output/."""
import csv, sys, io, contextlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import workflow as W

rows = {r["application_id"]: r for r in W.load_csv(W.ROOT / "input/practice-data.csv")}
log, results = [], []

def record(tid, case, expected, observed, ok, evidence):
    results.append([tid, case, expected, observed, "PASS" if ok else "FAIL", evidence])
    log.append(f"{tid} | {case}\n  expected: {expected}\n  observed: {observed}\n  result: {'PASS' if ok else 'FAIL'}")

# T01 normal: pending + recruiter closes the application
r = rows["APPLICATION-0001"]; ok, msg = W.check_transition(r, r["reviewer_role"], "closed")
record("T01", "Normal input: APPLICATION-0001 (pending, reviewer recruiter) -> closed",
       "ALLOWED: pending->closed by recruiter", msg, ok and msg.startswith("ALLOWED"),
       "src/workflow.py check_transition; logged in output/test-log.txt")

# T02 empty input
try:
    W.process([]); obs, ok = "no error raised", False
except ValueError as e:
    obs, ok = f"ValueError: {e}", "EMPTY INPUT" in str(e)
record("T02", "Missing or empty input: process([]) with zero records",
       "Clear ValueError 'EMPTY INPUT'; no output file produced, nothing guessed", obs, ok,
       "src/workflow.py process(); logged in output/test-log.txt")

# T03 constraint violation: viewer tries to move open -> pending
r = rows["APPLICATION-0023"]; ok, msg = W.check_transition(r, r["reviewer_role"], "pending")
record("T03", "Constraint violation: APPLICATION-0023 (open, reviewer viewer) -> pending",
       "DENIED: viewer is read-only", msg, (not ok) and msg.startswith("DENIED"),
       "Permission matrix in docs/workflow.md; logged in output/test-log.txt")

# T04 terminal state
r = rows["APPLICATION-0004"]; ok, msg = W.check_transition(r, "recruiter", "open")
record("T04", "Constraint violation: APPLICATION-0004 (closed) -> open by recruiter",
       "DENIED: closed is terminal", msg, (not ok) and "terminal" in msg,
       "State rule: closed has no outgoing transitions")

# T05 withdraw by owner
r = rows["APPLICATION-0015"]; ok, msg = W.check_transition(r, r["role"], "closed")
record("T05", "Normal input: APPLICATION-0015 (open, role owner) withdraws -> closed",
       "ALLOWED: open->closed by owner", msg, ok and "owner" in msg, "Withdraw rule in docs/workflow.md")

# T06 missing field in a record
bad = {"application_id": "APPLICATION-9999", "role": "owner", "status": "", "submitted_date": "2026-01-05", "reviewer_role": "recruiter"}
out = W.process([bad])[0]
record("T06", "Missing value: record with empty status",
       "Flagged 'missing:status'; value left empty (not replaced); no permitted next states",
       f"data_issues={out['data_issues']}; status='{out['status']}'; permitted_next_states='{out['permitted_next_states']}'",
       out["data_issues"] == "missing:status" and out["status"] == "" and out["permitted_next_states"] == "",
       "Synthetic record labelled APPLICATION-9999 (test only)")

# T07 real data: placeholder dates
full = W.process(list(rows.values()))
n = sum("submitted_date_not_iso" in o["data_issues"] for o in full)
record("T07", "Data check: submitted_date vs dictionary (ISO date/time) across practice-data.csv",
       "All 24 values flagged as not ISO; originals preserved", f"{n} of {len(full)} flagged; first value still '{full[0]['submitted_date']}'",
       n == 24 and full[0]["submitted_date"] == "Submitted Date 1", "output/practice-data-working.csv column data_issues")

with open(W.ROOT / "output/validation-results.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["test_id","test_case","expected","observed","pass_fail","evidence"]); w.writerows(results)
(W.ROOT / "output/test-log.txt").write_text("\n".join(log) + "\n")
print("\n".join(log))
