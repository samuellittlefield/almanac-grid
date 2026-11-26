# Epic: Grid depth — correct boundaries, Colorado, sourced memberships, seams analysis

Written Nov 26, 2026. Samuel is away while this runs: make reasonable calls, record each in REVIEW.md, and stop before anything public. Roadmap context: `docs/roadmap.md`.

## Hard rules
- New branch `grid-depth`, created from `narrative-v2`. Commit per ticket. Do not merge, push to main, or deploy.
- `/figures.json` and the solar page's figures stay byte-identical (existing tests must keep passing).
- Every published figure traces to a source and lands in the page's figures JSON. Neutral wording. New copy is a draft.
- Tickets 5 and 6 are **internal analysis**: write them up in `docs/`, do not put them on any page.

## Ticket 1 — Grid page: utility service areas, not balancing authority areas (do first)
The grid page currently draws the coarse HIFLD Control Areas layer. Those polygons overlap heavily (northern Arizona sits inside PacifiCorp, WAPA and APS at once, so draw order decides the color). Samuel approved switching to utility service areas, and Claude built that version this morning, but the Mac copy of the draft was stale. The correct version is now in `analysis/place_transmission/map_draft_retail/` (`index.html`, `data.json` with keys `states/areas/providers/unmapped`, sha256 starts `86ab02c94e`, and `build_map_data_retail.js`).
- Method: each HIFLD retail service territory (`data/external/hifld_retail_territories_2025/`, simplified by `simplify_retail.py`) is colored by its `CNTRL_AREA` code mapped to a provider (AZPS, SRP, TEPC, WALC, PNM, EPE, NEVP, PACE, LDWP, CISO, SWPP, WACM, PSCO, IPCO, IID). PACE and PACW both map to one "PacifiCorp" provider. Multi-value codes like "WALC, WACM" take the first. Unmatched codes (BPAT, ERCO, BANC, TIDC, MISO, NOT AVAILABLE) draw as context.
- Tooltip names the local utility ("Local utility: Navajo Tribal Utility Authority").
- Update `build_grid.py` to produce this from raw inputs, add the retail file to `INPUTS.md`/`INPUTS.sha256` (its source: https://www.datalumos.org/datalumos/project/239091), and update the method note. It must explain that NTUA is listed in PacifiCorp's balancing authority, which is why much of northern Arizona is NorthernGrid.
- Queue figures must not change (tests already assert them).

## Ticket 2 — Add Colorado
- Add CO to the queue analysis, map extent and tables. Present five states (AZ, CO, NM, NV, UT) everywhere, including the front door headline. Keep the four-state figures in the figures JSON as a separate, labeled series so nothing earlier becomes unciteable. Update the tests for both.
- Classify every CO queue entity and territory (expect PSCo/Xcel, Black Hills, Tri-State, WAPA Rocky Mountain, Colorado Springs Utilities, Platte River, and others the data shows) by planning region, market and §225 status. WAPA Rocky Mountain, Tri-State, Colorado Springs and others joined SPP's RTO on April 1, 2026; confirm each from a primary source.
- The map's job here is the WestConnect–SPP seam. Make sure the market toggle shows SPP RTO West clearly.
- Log the new headline numbers and every classification call in REVIEW.md.

## Ticket 3 — Memberships as a sourced table
- Move planning-region, market and §225 classifications out of `build_grid.py` into `analysis/place_transmission/memberships.csv`, with columns: provider, field, value, effective date, source URL, date checked. The build reads it.
- Re-verify each row against a primary source (region websites or filings, CAISO/SPP market pages, FERC orders, utility announcements). Note any changes from the current page in REVIEW.md. Show a "memberships checked on <date>" line on the grid page.

## Ticket 4 — §225 details
- Draft one line for the grid page's BAAJA section on §225(g)(2) of the Senate-passed text: an exempt utility that owns facilities selected in a plan must still provide transmission service under §211A. Quote the text in REVIEW.md so Samuel can judge the wording.
- Check whether Tri-State has Rural Electrification Act financing (RUS loans). If yes, it's exempt under the passed text unless it opts in: update its classification and the page, and recompute the region split.

## Ticket 5 — Seams analysis (internal: `docs/place-seams-analysis.md`)
Question: do outcomes differ for providers in a planning region vs outside one, and between regions?
- For the five states, by planning region and by provider: for the 2000–2020 request cohort, capacity-weighted share operational, withdrawn and still active; median years from request to operation and to withdrawal. Add the same for ERCOT, CAISO and the US as comparators.
- Classify by current membership and say so. Note any provider whose region changed during the cohort window.
- End with a short plain-language verdict: does the data support, undercut, or not speak to the seams hypothesis? Name the confounders (market design, state policy, queue reforms such as FERC Order 2023, speculative requests).

## Ticket 6 — BLM solar × grid territory (internal: `docs/place-blm-by-territory.md`)
- Assign each BLM solar right-of-way filing in the frozen snapshot to a grid territory: use coordinates if the record has them, otherwise county. Record how many couldn't be placed or straddle territories.
- By territory and region: number of filings, 12-month decision rate, share overdue on the §1402 measure, and outcomes (granted, rejected, withdrawn).
- Look for individual filings whose record ties a delay, denial or withdrawal to transmission or interconnection (in the case text, serial register notes, or linked NEPA documents). List the candidates with evidence and links. Samuel wants to feature a project only if it's actually tied to the grid problem.

## Ticket 7 — QA and hand-back
- Build, preview, check all pages at 1200 and 400 px in light and dark, check all links; run all tests.
- Rewrite `REVIEW.md` for this epic: results per ticket, judgment calls, the new headline numbers, blockers, and open questions. Short and scannable. Commit `docs/roadmap.md` and this epic too.
