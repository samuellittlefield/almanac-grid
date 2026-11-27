# Epic: One narrative spine — "the path to power"

Written Nov 27, 2026. Feedback from Samuel: the pages are individually solid but disjointed; there's no central narrative, and the front door's "waiting to connect" is unclear (approval to be built? built power waiting for a wire?). Goal: step above the analysis and teach how the pieces depend on each other, simply. Every page should answer "where does this fit?" in one glance.

## Hard rules
- Branch `narrative-spine`, created from `grid-depth`. Commit per ticket. Do not merge, push to main, or deploy.
- No published figure changes value. `/figures.json` and `/solar/figures.json` existing keys stay byte-identical (tests must pass). Labels and wording may change.
- Plain language, aimed at a smart reader with no energy background. Short sentences. Define a term the first time it appears, or don't use it.
- New and rewritten copy is Draft (keep the inline Draft tags). Samuel edits words.

## The spine (use this everywhere)
**A new power plant has to clear several gates before it runs. Almanac Grid measures two of them, records how they work today, and will track whether BAAJA changes them.**

The gates (they run in parallel, and a project can fail at any of them):
1. **Land permit:** permission to use the site. On federal land that's BLM; elsewhere it's state or local. *Almanac measures BLM's pace (Solar page).* BAAJA §1402 adds deadlines and lets developers sue over a pattern of delays.
2. **Grid connection:** the utility or grid operator studies the project, signs an interconnection agreement, and names the upgrades needed. *Almanac measures the queue (front door, Grid page).*
3. **New lines behind the connection:** when the grid is full, connecting more power needs new transmission. Lines within a planning region are planned by that region; lines between regions have little process today. *Almanac maps who plans them (Grid page).* BAAJA §225 requires neighboring regions to plan together.
4. **A buyer and financing:** a utility or other customer signs to buy the power. Not measured; mention so the picture is complete.

**What the queue numbers are:** proposed power plants that have formally asked to connect. Almost none are built yet. They are not built plants waiting for a wire. Historically about 1 in 12 requested gigawatts in these five states got built.

## Ticket 1 — Shared vocabulary
- Add `site/glossary.yml` (or similar) with one plain definition each: proposed project, grid-connection request (interconnection request), interconnection agreement, the queue, transmission line, planning region, grid operator, utility, balancing area, land permit / right-of-way, BLM, gigawatt (with a household-scale comparison from a cited source), §1402, §225.
- Replace "waiting to connect" everywhere (titles, meta descriptions, stat labels, alt text) with wording that says what it is, e.g. "proposed power plants asking to connect to the grid". Same for any other ambiguous term found while doing this; list each change in REVIEW.md.
- Terms on first use link to or reveal their glossary definition (simple tooltip or footnote; must work on phone and keyboard).

## Ticket 2 — "Path to power" explainer graphic
- An inline SVG diagram for the front door: a proposed project on the left, the four gates, a built plant on the right. Gates 1 and 2 (and 3, on the map) visibly marked "Almanac measures this"; the bill's provisions marked at the gates they touch (§1402 at land permit, §225 at new lines). Show that the gates run in parallel, not one after another.
- Include the funnel numbers in or beside it: 260 GW requested → 54 GW with a signed agreement → about 8% of 2000–2020 requests built.
- Requirements: readable at 400 px (stack vertically), light and dark themes from existing tokens, text in the SVG uses theme text colors, an accessible description, no animation needed.
- Build a small "you are here" version (same shapes, one gate highlighted) for use at the top of the Grid and Solar pages.

## Ticket 3 — Front door rewrite around the spine
Order:
1. One-sentence thesis (the spine, plainly).
2. The path-to-power graphic.
3. Today's numbers, relabeled per Ticket 1 (keep the funnel and the ERCOT comparison with its caveat).
4. What BAAJA would change, organized by gate (one line each: land permit, grid connection if relevant, new lines). Keep citations and the bill-status line.
5. The starting-point sentence (Almanac records today so change can be measured).
6. Where to next: cards for The grid and Solar, each naming its gate.
- Keep it short. If a section doesn't serve the spine, cut it and note it in REVIEW.md.

## Ticket 4 — Tie the Grid and Solar pages to the spine
- Each opens with the "you are here" mini-graphic and two sentences: which gate this page covers and what question it answers.
  - Grid: gates 2 and 3. "Who studies a project's grid connection, and who plans the lines it may need."
  - Solar: gate 1. "How long BLM takes to decide whether a solar project can use federal land."
- Solar subhead: replace "Almanac Grid is a free tracker … geothermal leases." with "Solar right-of-way applications on BLM land, from public agency records. Wind, transmission, pipelines and geothermal leases appear near the end of the page for comparison."
- Esmeralda 7: open with one sentence placing it on the path: it's the one case where gate 1 (BLM permit, pending) and gate 3 (a new line, Greenlink West, due 2027) meet, and BLM's draft PEIS reviews them separately. No causal claim. Link from the Grid page to it.
- Rename section headings where needed so a skimmer can follow the story from headings alone. List before/after in REVIEW.md.

## Ticket 5 — Open questions: set defaults, don't block
- §225(g)(2) line: soften "wholly outside" if the text doesn't say it; quote the bill.
- Black Hills Colorado: keep current category; tooltip says "announced to join SPP's grid operator (late 2027, pending approvals)".
- Tri-State's New Mexico member co-ops: leave as drawn; add a method note explaining Tri-State's queue counts with SPP while its member co-ops sit in PNM's balancing area.
- Record each default in REVIEW.md as a decision for Samuel to confirm.

## Ticket 6 — Copy and QA pass
- Read all three pages top to bottom as a newcomer: every term defined or linked, the spine visible on each page, no sentence longer than ~30 words where avoidable, consistent terms.
- Build, preview, check 1200 and 400 px, light and dark, keyboard access for tooltips and the graphic, all links; run tests.
- Rewrite REVIEW.md: before/after of the front door structure, the new terms, judgment calls, and open questions. Keep it short.
- Leave the local preview server running at the end and print its URL.
