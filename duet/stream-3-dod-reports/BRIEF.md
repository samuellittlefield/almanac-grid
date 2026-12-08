# Stream 3: DoD wind-review status reports

## Why

Wind projects near military radar need a Department of Defense (DoD) review before the FAA clears them. In **Renewable Northwest v. Hegseth** (U.S. District Court for the District of Oregon, No. 3:26-cv-01092; CourtListener docket 73419573), the court ordered DoD to file **monthly status reports** on how many wind projects sit at each of five review stages. These filings are the only public count of how many projects DoD is holding up. The site's wind page (gate 4, "Radar review") is built from them.

The reports give **approximate counts, never project names.**

## Part A: one row per status report (monthly)

### The five stages (as the injunction, ECF 125 at 35–36, numbers them)

| Column | Stage |
|---|---|
| `cat5_preliminary_review` | Category 5: preliminary review. DoD either clears the project (Finding of No Impact) or issues a notice of presumed risk |
| `cat4_presumed_risk_awaiting_mrt` | Category 4: presumed risk found, first meeting with the mitigation response team (MRT) not yet held |
| `cat3_mrt_in_progress` | Category 3: mitigation talks under way (90-day rule unless extended) |
| `cat2_awaiting_draft_ma` | Category 2: talks done, waiting for DoD's draft mitigation agreement |
| `cat1_awaiting_countersignature` | Category 1: developer signed, waiting for DoD's countersignature |

Other columns:
- `report_date`: the filing date. `period_end`: the date the counts are "as of", if the report says (else the filing date).
- `ecf`: the docket entry number, e.g. `164` or `160-1` for an attachment.
- `document`: the document's title as filed.
- `cat3_past_deadline`, `cat4_past_deadline`: how many in that category are past their deadline, counting agreed extensions. Blank if the report doesn't say.
- `cat5_cleared_no_impact_in_period`: how many Category 5 projects were closed with a Finding of No Impact in the reporting period.
- `total_in_review`: the report's own total if it gives one. Otherwise the sum of categories 2–5 and say so in `note`. (Category 1 projects have finished DoD's substantive review.)
- `url`: the PDF link on CourtListener (storage.courtlistener.com/recap/...).
- `note`: how the numbers were read: approximations ("about", "approximately"), projects moving between categories, extensions, anything that doesn't fit a column. Follow the style of the existing rows.

### Existing rows

`analysis/wind/dod_reports.csv` in this repo already has two reports: Nov 3, 2026 (ECF 160-1) and Dec 4, 2026 (ECF 164). Read them first to match their style. **Don't edit that file.** The site build reads it directly. A reviewer copies accepted rows into it.

### Each run

1. **Check the docket** (courtlistener.com/docket/73419573/) for status reports, declarations or notices filed by the federal defendants since the last row.
2. **Backfill first:** the September and October reports (ECF 144 and ECF 153) have not been read yet. Add a row for each.
3. **Next report:** due around early January 2027, then monthly.
4. For each report, copy `report_rows_TEMPLATE.csv` to `outputs/report_rows_YYYY-MM-DD.csv` (run date) and add one row per report. Use the dod_reports columns plus:
   - `source_pages`: the PDF page(s) or paragraph(s) each number came from, e.g. "p. 3 ¶4 (cat 1–2); p. 4 ¶6 (cat 3)".
   - `confidence`: `high` if every number is stated in the filing; `medium` if any number is derived (e.g. a total you summed); `low` if any number is read from a chart or inferred.
   - `reviewer_notes`: anything a reviewer should know, like a category the report redefines or a count that contradicts the prior report.
5. **Copy numbers as filed.** If the filing says "approximately 110", enter `110` and keep "approximately" in `note`. Don't round, reconcile or estimate missing counts. Leave a cell blank when the report doesn't give it.
6. **Also note other filings that matter:** a motion to modify or end the reporting duty, an appeal, or a ruling on compliance. Put these in `outputs/QUESTIONS_YYYY-MM-DD.md`.

**Reading the PDFs:** CourtListener's RECAP archive holds them. If a direct fetch is blocked, open the PDF in a browser and read it there.

## Part B: re-check the 12 "possible" queue matches (once, then as needed)

The plaintiffs' amended complaint (ECF 36, June 22, 2026, ¶¶32–51) names 25 wind projects and their DoD stage. Each was matched to grid-operator interconnection queues (`analysis/wind/plaintiff_projects.csv`). The site names a queue request only when a document ties it to the project (`named` in the queue, or `state_filing`). The 12 `possible` matches, by county and size only, are counted but not named.

`input_possible_12.csv` lists those 12 with the current match and its basis.

For each project, try to move it to one of:
- `named`: the grid operator's queue lists the request under the project's name.
- `state_filing`: a state siting or PUC filing (or a county permit) ties the project to the queue request or its POI and MW.
- `possible`: still only county + size. Say what you checked.
- `not_found`: the evidence shows the matched request is another project's and no better one exists. Like stream 1, this needs proof. A suspected mismatch stays `possible`, with notes starting `SUSPECTED MISMATCH:`.

Good sources: ERCOT's GIS report (names projects), SPP's GI study reports (sometimes name the customer), MISO and PJM queue pages, BPA's queue, Public Service Co. of Colorado's queue, state siting dockets (Texas PUC, Kansas KCC, Illinois county zoning boards, Oregon EFSC, Washington EFSEC), developer press releases, interconnection.fyi.

Copy `queue_check_TEMPLATE.csv` to `outputs/queue_check_YYYY-MM-DD.csv`:

| Column | What goes in |
|---|---|
| `project` | From the input, unchanged |
| `queue_id` | The current match from the input |
| `proposed_queue_match` | `named`, `state_filing`, `possible` or `not_found` |
| `correct_queue_id` | Only if a different request fits better |
| `queue_mw`, `ia_status` | For the request you end on, as of the source's date |
| `evidence` | One or two sentences on what the source shows |
| `source_link` | URL(s), separated by ` \| ` |
| `confidence` | `high`, `medium` or `low` (see the README) |
| `checked_on` | Run date |
| `notes` | What you couldn't reach, and what would settle it |

Every row other than `possible` needs at least one link.

Follow the shared rules in `../README.md`: write only inside `outputs/`, work on a branch and open a pull request, never push to `main`.
