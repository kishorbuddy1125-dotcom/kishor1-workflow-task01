# Candidate Workflow — States and Transition Permissions

All data is **synthetic** (fictional practice case). No credentials or personal data.

## 1. States (from `status` in practice-data.csv)

| State | Meaning (assumed) | Count in practice data |
|---|---|---|
| `open` | Application submitted, awaiting recruiter pick-up | 9 |
| `pending` | Under review by a recruiter | 10 |
| `closed` | Final outcome / withdrawn. **Terminal** | 5 |

## 2. Actors

- **Recruiter-side** (`reviewer_role`): `recruiter` (can change state), `viewer` (read-only).
- **Candidate-side** (`role`): `owner`, `agent`, `requester`. Only `owner` may withdraw. `agent` and `requester` are read-only on state in this design.

## 3. State diagram

```mermaid
stateDiagram-v2
    [*] --> open: application submitted
    open --> pending: recruiter starts review
    pending --> open: recruiter returns for more info
    pending --> closed: recruiter decides
    open --> closed: recruiter closes OR owner withdraws
    closed --> [*]
```

## 4. Transition permission matrix

| From → To | recruiter | viewer | owner | agent | requester |
|---|---|---|---|---|---|
| open → pending | ✅ | ❌ | ❌ | ❌ | ❌ |
| pending → open | ✅ | ❌ | ❌ | ❌ | ❌ |
| pending → closed | ✅ | ❌ | ❌ | ❌ | ❌ |
| open → closed | ✅ | ❌ | ✅ (withdraw) | ❌ | ❌ |
| closed → any | ❌ | ❌ | ❌ | ❌ | ❌ |

Any transition not listed is denied. Implemented in `src/workflow.py` (`TRANSITIONS`, `check_transition`).

## 5. Original-to-output workflow

```
input/practice-data.csv (24 rows, original, untouched)
      │  src/workflow.py: validate each field vs schema, flag issues, compute permitted next states
      ▼
output/practice-data-working.csv  (original 5 columns unchanged + data_issues + permitted_next_states)
      │  src/run_tests.py: runs 7 validation cases
      ▼
output/validation-results.csv  +  output/test-log.txt
```
