# Stream 1: settle the 12 plausible grid-ready matches

## Why

Almanac Grid looks for BLM solar right-of-way applications that have waited 36+ months on BLM (as of Nov 17, 2026) while their project already holds an executed interconnection agreement (IA). Those projects are waiting only on the permit, not on the grid.

A Dec 8, 2026 check of 35 candidate cases left:
- **4 confirmed** (all California, named in CAISO's public queue): Lycan, Redonda, Calypso, Sunbaked.
- **12 plausible**: the job here. 10 in Nevada, 2 in Arizona.
- **19 ruled out.** Run 3 (merged Dec 20, 2026) ruled out Red Flats (identity: NV Energy's WECC report names Company 168 as Dry Lake East I), Pantheon and Samantha (grid status: KR and MW suspended). Skip those three.

The plausible cases were matched by county, utility, size and timing. Berkeley Lab redacts project names for NV Energy and APS, so no public source yet ties these BLM cases to their queue requests. Use only these numbers (4 / 12 / 19). Older counts (34, or 4 / 15 / 16) are out of date.

## Input

`input_plausible_15.csv`: one row per BLM case (it still holds the 3 cases ruled out in run 3; skip NVNV105844732, NVNV105857801 and NVNV106239094), with every column from the project's research table. Key columns:
- `cse_nr`: the BLM case number (the row key; keep it exactly).
- `public_project_name`, `applicant`, `developer_parent`: what is known about who is behind the case.
- `queue_id`, `queue_mw`, `ia_status`: the matched queue request (e.g. `KR@NVE` is NV Energy's "Company KR") and what Berkeley Lab said about it.
- `blm_status_now`, `other_evidence`: notes from the Dec 8 pass.

Optional context: `context/nve_solar_queue.csv` and `context/az_solar_queue.csv` are Berkeley Lab's queue slices (through end of 2025) for finding a better match.

## The job

Work **one case per run, or a few**, in the order of the input file. For each case, answer:

1. **Is the matched queue request this project's?** Look for a document that names both the project (or its LLC) and the queue number, POI substation or MW.
2. **Does that request still hold an executed IA,** or is it withdrawn, suspended or in construction?
3. **Has BLM done anything since?** NOI, EA, EIS, decision, or a closed or withdrawn case.
4. If the match is wrong but you find the **right** queue request, give it.

Then give one verdict:
- `CONFIRMED`: a public source ties this BLM project to a request with an executed IA (or in construction).
- `LIKELY`: same developer + POI + MW + timing, but no single document names both.
- `UNCONFIRMED`: no public evidence either way after the sources below.
- `RULED OUT`: the case fails one of two separate tests (below).

**Two tests, two standards of proof.**
- **Grid status: is the matched request still active with an executed IA?** If a current queue listing shows it `withdrawn` or `suspended`, or the IA isn't executed, the case can't be grid-ready even if the match is right, so it is `RULED OUT`. interconnection.fyi is enough for this test (Berkeley Lab's NV Energy statuses are stale): use `medium` confidence and say in `notes` that NV Energy's own queue or a FERC filing would raise it to `high`. Also `RULED OUT` if BLM has already decided the case.
- **Identity: does the request belong to this project?** This test needs proof: a document tying the request to another project (e.g. a utility filing naming it). A size or voltage mismatch, or another project that fits better, is not proof.

**A suspected identity mismatch stays `UNCONFIRMED`.** If the evidence leans against the match but nothing shows the request belongs to another project (sizes or voltages don't line up, or another project fits better), keep `UNCONFIRMED` at `low` confidence. Start `notes` with `SUSPECTED MISMATCH:` and say what doesn't fit and what would prove it. Before calling a size or voltage a mismatch, check every public figure for the project (FAST-41, PUCN dockets, BLM, the developer); they often differ by phase.

## Where to look (best first)

- **PUCN "New Proposed Generation" list and dockets** (Public Utilities Commission of Nevada, pucweb1.state.nv.us). This list names the projects behind applicant LLCs. UEPA dockets give the project's MW and substation.
- **interconnection.fyi.** Its NV Energy statuses are fresher than Berkeley Lab's. Berkeley Lab showed several NV Energy requests as active with an IA that interconnection.fyi shows as withdrawn or suspended.
- **NV Energy and APS OASIS queue postings.**
- **FERC eLibrary.** Utilities file non-conforming LGIAs there, and the filing names the project LLC and queue number.
- **County records:** special use permits and planning agendas (White Pine, Lyon, Humboldt, Lander, Clark, Maricopa).
- **Developer press releases** and trade press (PV Magazine, Utility Dive, RTO Insider, local news).
- **BLM:** project pages, news releases, the NEPA register (eplanning.blm.gov), Federal Register NOIs and RODs, FAST-41 dashboard (permits.performance.gov).

**Known trap:** projects near Pahrump (Nye and western Clark County, NV) connect through GridLiance West into CAISO, not NV Energy. An NV Energy queue match for such a project is probably wrong; check CAISO's public queue report.

## Output

Copy `results_TEMPLATE.csv` to `outputs/results_YYYY-MM-DD.csv` (run date) and add one row per case you worked:

| Column | What goes in |
|---|---|
| `cse_nr` | From the input, unchanged |
| `project` | Best public project name |
| `queue_id` | The matched queue request from the input |
| `verdict` | One of the four above |
| `evidence` | One or two sentences on what the source shows |
| `source_link` | The URL a reviewer opens to check it. Separate several with ` \| ` |
| `confidence` | `high`, `medium` or `low` (see the README) |
| `correct_queue_id` | Only if you found a better request than `queue_id` |
| `blm_status_now` | BLM's status today, with its date if known |
| `checked_on` | The run date |
| `notes` | What you couldn't reach, and what would settle an `UNCONFIRMED` |

Every verdict other than `UNCONFIRMED` needs at least one link. Follow the shared rules in `../README.md`.
