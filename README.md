# Design Candidate Workflow — Submission

Simulated recruitment portal, Task 01. **All data synthetic.** No credentials or personal information.

## Deliverables
| Requirement | File |
|---|---|
| Workflow (states + permissions) | `docs/workflow.md` |
| Schema | `docs/schema.json` |
| Implementation | `src/workflow.py` |
| Validation evidence (≥3 cases) | `output/validation-results.csv`, `output/test-log.txt`, `src/run_tests.py` |
| Original input (untouched) | `input/practice-data.csv`, `input/data-dictionary.csv`, `input/mock-input.json` |
| Working output | `output/practice-data-working.csv` |

## Tools and how to reproduce
Python 3.8+ standard library only; no install, no network.
```
python src/workflow.py     # builds output/practice-data-working.csv
python src/run_tests.py    # runs 7 tests, writes validation-results.csv and test-log.txt
```

## Steps taken
1. Copied inputs to `input/` and left them unchanged. Confirmed `mock-input.json` and `practice-data.csv` hold identical 24 records.
2. Profiled fields: status = open 9 / pending 10 / closed 5; roles owner/agent/requester; reviewer_role recruiter/viewer.
3. Designed the state machine and permission matrix (`docs/workflow.md`) and encoded it in `workflow.py`.
4. Added validation (required fields, ID format, allowed values, duplicates, ISO date) that **flags** problems in a `data_issues` column and never overwrites values.
5. Ran 7 tests (2 normal, 1 empty input, 1 missing value, 2 constraint violations, 1 data check). All 7 passed on observed output.

## Assumptions
- The data only gives state names, not their meanings or allowed moves; transitions and the owner-withdraw rule are my design choices.
- `reviewer_role=viewer` is read-only; `agent`/`requester` cannot change state.
- `permitted_next_states` is computed per record from its own `reviewer_role` and `role`, so it shows what *that record's* reviewer/owner could do.

## Findings and limitations
- **All 24 `submitted_date` values are placeholders** ("Submitted Date 1" … "5") while the data dictionary specifies ISO date/time. They are flagged as `submitted_date_not_iso` and left as is, per the guide's "do not silently replace missing values".
- Only one reviewer and one role per record, so multi-reviewer or role-combination cases aren't modelled.
- No UI, database or authentication; this is a design plus a rule-checking prototype.
- Test T06 uses a synthetic record (APPLICATION-9999) created only for that test.

## Changes from original
Working file adds two columns (`data_issues`, `permitted_next_states`); the original five columns are byte-for-byte the same values.
