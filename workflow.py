"""Candidate workflow: state machine + permission checks (synthetic data only).
Run:  python src/workflow.py   (from the submission root; Python 3.8+, stdlib only)
"""
import csv, json, re, sys, io
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["application_id", "role", "status", "submitted_date", "reviewer_role"]
STATES = {"open", "pending", "closed"}
APPLICANT_ROLES = {"owner", "agent", "requester"}
REVIEWER_ROLES = {"recruiter", "viewer"}
ID_RE = re.compile(r"^APPLICATION-\d{4}$")
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:\d{2})?)?$")

# (from, to) -> actor roles allowed. Actor = reviewer_role value, or the
# application's own `role` for the withdraw transition (see docs/workflow.md).
TRANSITIONS = {
    ("open", "pending"):   {"recruiter"},
    ("pending", "open"):   {"recruiter"},
    ("pending", "closed"): {"recruiter"},
    ("open", "closed"):    {"recruiter", "owner"},   # owner may withdraw
}

def check_transition(record, actor, target):
    """Return (allowed: bool, reason: str). Never mutates the record."""
    cur = record.get("status", "")
    if cur not in STATES:
        return False, f"DENIED: current status '{cur}' is not a valid state"
    if target not in STATES:
        return False, f"DENIED: target status '{target}' is not a valid state"
    if cur == "closed":
        return False, "DENIED: 'closed' is terminal; no outgoing transitions"
    allowed = TRANSITIONS.get((cur, target))
    if allowed is None:
        return False, f"DENIED: {cur}->{target} is not a defined transition"
    if actor not in allowed:
        return False, f"DENIED: actor '{actor}' may not do {cur}->{target} (needs {sorted(allowed)})"
    return True, f"ALLOWED: {cur}->{target} by {actor}"

def next_states(record):
    """Per-record reachable states, split by who may perform them."""
    cur = record["status"]
    out = []
    for (a, b), actors in TRANSITIONS.items():
        if a == cur:
            who = [x for x in sorted(actors) if x == record["reviewer_role"] or x == record["role"]]
            if who:
                out.append(f"{b}[{'/'.join(who)}]")
    return ";".join(out)

def validate_record(r):
    issues = []
    for f in FIELDS:
        if not str(r.get(f, "")).strip():
            issues.append(f"missing:{f}")
    if r.get("application_id") and not ID_RE.match(r["application_id"]):
        issues.append("bad_application_id_format")
    if r.get("role") and r["role"] not in APPLICANT_ROLES:
        issues.append("unknown_role")
    if r.get("status") and r["status"] not in STATES:
        issues.append("unknown_status")
    if r.get("reviewer_role") and r["reviewer_role"] not in REVIEWER_ROLES:
        issues.append("unknown_reviewer_role")
    if r.get("submitted_date") and not ISO_RE.match(r["submitted_date"]):
        issues.append("submitted_date_not_iso")   # flagged, value NOT replaced
    return issues

def load_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))

def process(rows):
    if not rows:
        raise ValueError("EMPTY INPUT: no records to process")
    out, ids = [], set()
    for r in rows:
        issues = validate_record(r)
        if r.get("application_id") in ids:
            issues.append("duplicate_application_id")
        ids.add(r.get("application_id"))
        o = dict(r)
        o["data_issues"] = ";".join(issues) if issues else "none"
        o["permitted_next_states"] = next_states(r) if not any(
            i.startswith(("missing:status", "unknown_status")) for i in issues) else ""
        out.append(o)
    return out

def main():
    rows = load_csv(ROOT / "input/practice-data.csv")
    out = process(rows)
    cols = FIELDS + ["data_issues", "permitted_next_states"]
    with open(ROOT / "output/practice-data-working.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(out)
    # cross-check: CSV and mock-input.json should hold the same records
    js = json.load(open(ROOT / "input/mock-input.json"))
    print("csv_records", len(rows), "json_records", len(js), "identical", js == rows)
    from collections import Counter
    print("status", dict(Counter(r["status"] for r in rows)))
    print("issues", dict(Counter(i for o in out for i in o["data_issues"].split(";"))))

if __name__ == "__main__":
    main()
