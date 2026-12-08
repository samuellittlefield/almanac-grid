# Stream 2: BLM decisions on long-pending solar cases since BAAJA

## Why

BAAJA was signed on **Dec 3, 2026**. One way to see whether it changes anything is to watch the oldest BLM solar right-of-way applications. If BLM starts deciding them faster, this stream catches it. If nothing moves, that is a result too.

Each run checks whether BLM decided, closed or advanced any case on the watch list since the last run.

## Input

`watchlist_long_pending.csv`: 152 BLM solar right-of-way cases that BLM's records listed as pending as of Nov 17, 2026, and that were filed on or before Nov 17, 2023 (pending 36+ months). Columns:
- `cse_nr`: BLM case number (the row key).
- `name`, `applicant`, `state`, `county`, `filed`.
- `mlrs_url`: the case's page in BLM's MLRS (mlrs.blm.gov), the best first check.
- `grid_status_dec2026`: what the interconnection queue suggested in Dec 2026 (blank if not analyzed).
- `grid_ready_check`: `confirmed`, `plausible` or `rejected` from the grid-ready check, blank if not checked. A decision on a `confirmed` case (Lycan, Redonda, Calypso, Sunbaked) matters most.

## The job

Every 1–2 weeks:

1. **For each case, check its status.** Start with `mlrs_url` (case disposition, action dates). If MLRS is down, use BLM's Rights-of-Way case disposition map layer (nlsdbpubgis.blm.gov, `Land_Use_Authorizations/Rights_of_Way_Case_Disp`, Authorized / Pending / Closed layers, by `CSE_NR`) and say so in the run log. It can lag MLRS and shows no NEPA steps, so rate a change found only there `medium`. Then look for news on the higher-value cases: first `confirmed`, then `plausible`, then the rest.
2. **Also sweep for news across all cases:**
   - BLM news releases (blm.gov/newsroom, state office pages for NV, AZ, CA, UT, NM, ID, OR, CO, WY).
   - Federal Register: Notices of Intent, Notices of Availability, Records of Decision for solar projects (federalregister.gov, agency "Land Management Bureau").
   - BLM NEPA register (eplanning.blm.gov).
   - FAST-41 dashboard (permits.performance.gov) for covered solar projects.
   - Argonne's BLM solar news feed and trade press.
3. **Record each change** in your run's changes file. A change is one of:
   - `decision_approved`, `decision_denied`, `withdrawn_or_closed`: the case's outcome.
   - `noi`, `draft_ea_or_eis`, `final_ea_or_eis`: NEPA milestones (these show movement even without a decision).
   - `other`: anything else material (e.g. FAST-41 coverage, a revised timetable). Explain in `notes`.
4. **Set `after_baaja`** to `yes` only if the event's own date is on or after 2026-12-03. A decision dated before Dec 3 but found only now is `no`. That is easy to get wrong, so use the date on the decision document, not the date of the press release or the date you found it.
5. **Log every run,** even when nothing changed, so a quiet week shows up as a result rather than a missed run.

**A Record of Decision and the later ROW grant are two rows.** Log the ROD as `decision_approved` (or `decision_denied`) with its own date, and the grant's issuance later as `other` with "ROW grant issued" in `notes`. Count decisions by the ROD row only.

Don't record a change twice. Before writing, check the earlier files in `outputs/` and skip events already logged.

## Output, per run

- `outputs/changes_YYYY-MM-DD.csv`, from `changes_TEMPLATE.csv`: one row per new event.

  | Column | What goes in |
  |---|---|
  | `run_date` | Today |
  | `cse_nr` | From the watch list, unchanged |
  | `project` | Project name |
  | `change_type` | One of the types above |
  | `event_date` | Date on the decision or notice itself |
  | `after_baaja` | `yes` or `no` (see step 4) |
  | `evidence` | One or two sentences on what the source shows |
  | `source_link` | URL a reviewer can open |
  | `confidence` | `high`, `medium` or `low` (see the README) |
  | `notes` | Anything odd, e.g. a decision on a case missing from the watch list |

- `outputs/runlog_YYYY-MM-DD.csv`, from `runlog_TEMPLATE.csv`: one row with the number of cases checked, the number of changes found, the sources checked, and any source that was unreachable (e.g. MLRS down, NEPA register wouldn't load).

A solar decision on a case **not** in the watch list (e.g. filed after Nov 2023) can go in `changes` with `cse_nr` filled in and a note saying it's off-list. These help show whether BLM is clearing old or new cases.

Follow the shared rules in `../README.md`.
