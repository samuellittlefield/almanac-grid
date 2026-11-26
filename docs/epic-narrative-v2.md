# Epic: Narrative v2 — front door, grid map, project-type pages

Written Nov 26, 2026. Samuel is away while this runs: make reasonable calls, record each one in REVIEW.md, and stop before anything public.

## Hard rules
- Work on a new git branch `narrative-v2`. Commit per ticket. Do not merge, do not push to main, and **do not deploy** (production is a manual Vercel upload of `site/dist`; leave it alone).
- The live page's numbers come from the frozen 2026-11-19 snapshot. Do not refetch or change them.
- Neutral record: no advocacy wording. Every figure on a page must trace to a source file or a cited outside source, and must land in a figures JSON like the existing `figures.json`.
- Copy you write is a draft: mark new pages with a visible "Draft" eyebrow. Samuel will edit the words.

## Context (read first)
- `README.md` (public page and Vercel sections), `site/build.py`, `site/template.html`, `docs/plan.md`, `docs/place-*.md`.
- New this session: `analysis/place_transmission/` — `map_draft/index.html` + `map_draft/data.json` (working D3 map), `build_map_data.js`, `entity_queue_totals.py`, `simplify_retail.py`, `simplify_ba.py`.
- Inputs: `data/external/lbnl_queued_up_2026/` (see Ticket 0), `data/external/hifld_retail_territories_2025/`, `data/external/hifld_control_areas_2025/`.

## Narrative (the site's journey)
1. **Front door: what's at stake.** How much new power is waiting to connect, how little historically gets built, and what BAAJA changes. Short. Links onward.
2. **The grid: who plans the transmission.** The Southwest map. Transmission is the gate every project type passes through, so it sits between the front door and the type pages.
3. **Project types: how each one moves under the bill.** v1 is Solar only. The existing BLM/§1402 page content becomes evidence here instead of the homepage.

## Ticket 0 — Restore the queue input
`data/external/lbnl_queued_up_2026/lbnl_ix_queue_data_file_thru2025.xlsx` is currently an HTML error page (a failed download). The real file (15.6 MB) is in Samuel's Downloads as `lbnl_ix_queue_data_file_thru2025.xlsx`; if you can read it, copy it over. If not, record it in REVIEW.md as a blocker and continue with the committed `map_draft/data.json`, which already holds the computed totals.
Source: https://eta-publications.lbl.gov/publications/queued-2026-edition-characteristics (CC BY 4.0; attribute Lawrence Berkeley National Laboratory and GridTracker).

## Ticket 1 — Multi-page static build
- Turn `site/build.py` into a multi-page build with a shared layout (header with site name + nav: Overview, The grid, Solar; shared CSS; footer with sources link).
- Output: `dist/index.html` (front door), `dist/grid/index.html` (+ its data.json), `dist/solar/index.html` (the current page's content, intact).
- Keep every existing anchor working on the solar page (`#solar`, `#s1402`, `#status36`, `#types`, `#method`). Add a redirect note or link on the front door for anyone holding an old link to a section.
- Acceptance: `python site/build.py` builds all three pages from the same snapshot with checksums verified; the existing solar figures are byte-identical in the new figures JSON.

## Ticket 2 — Grid page (port the map)
- Port `analysis/place_transmission/map_draft/` into the build as `dist/grid/`. Keep D3 pinned (`d3/7.8.5` from cdnjs) and the validated palette tokens. Match the site's existing type and colors where they conflict, but keep the map's category colors (they passed a colorblind check).
- Make the data reproducible: a script (`analysis/place_transmission/build_grid.py` or a Makefile target) that runs entity totals → map data from the inputs in `data/external/`. Commit the generated `data.json` too.
- Add a test that asserts the headline figures: 221.2 GW active in AZ/NV/NM/UT; 43.2 GW with executed IA; 731 requests; region split WestConnect 75.1, NorthernGrid 55.1, CAISO+SPP 50.0, federal 10.4, state/municipal 27.9, no territory 2.7; 2000–2020 cohort operational 9.7%. (If Ticket 0 is blocked, assert against the committed data.json.)
- Acceptance: page works at 400 px width, light and dark; tooltip, toggle and table work; no console errors.

## Ticket 3 — Front door: what's at stake
Sections, in order (draft copy, short):
1. Headline figure: 221 GW waiting to connect in AZ/NV/NM/UT (end of 2025).
2. The funnel: 221 GW requested → 43 GW with a signed agreement → about 10% of 2000–2020 requests built (Southwest), vs 24% ERCOT, 13% US. Note that ERCOT also uses a faster interconnection model, so the contrast is not proof of cause.
3. What BAAJA changes for transmission (3 bullets): joint interregional planning required (FERC sets standards; regions pick lines); FERC backstop siting; cost allocation to beneficiaries. Cite S.5653 §2103 and secondary sources (IFP "How the Permitting Deal Works"; Columbia CGEP). Attributed outside estimate allowed: Columbia CGEP — reforms similar to the bill could enable ~100 GW more wind/solar/storage and 38 GW more interregional capacity by 2035; label as their modeled estimate.
4. Bill status line: passed the Senate Nov 19, 2026 as an amendment to H.R. 2347; not law. Check current status before writing; record the date checked.
5. Two cards linking to The grid and Solar.
- Acceptance: every number appears in the figures JSON with its source.

## Ticket 4 — Solar page framing
- Add a short intro to `dist/solar/` that places it in the journey (one paragraph + link back to the grid page). Do not change any existing figures, charts, or methodology text.

## Ticket 5 — Verify the §225 reading
The grid page says: under the introduced text (S.5653 §2103, new FPA §225(a)(3), (b)(2)), FERC planning jurisdiction reaches all transmitting utilities incl. federal ones (so WAPA would be covered), while a State or political subdivision, or a co-op selling < 4,000,000 MWh/yr, is an "exempt transmitting utility" unless it opts in (so SRP and LADWP are exempt).
- Check whether the Senate-passed text (S.Amdt. 6883 to H.R. 2347) is posted on congress.gov. If yes, compare §225 and update the page and `southwest` notes if anything changed. If not, keep the existing caveat and log the check in REVIEW.md.

## Ticket 6 — QA and hand-back
- Build, serve `site/dist` locally, check every page at 1200 px and 400 px in light and dark, check all links and anchors.
- Write `REVIEW.md` at the repo root: what changed per ticket, every judgment call, anything blocked, open questions for Samuel, and the exact command to preview locally. Keep it short and scannable.
