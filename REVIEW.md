# Review: Narrative v2 (branch `narrative-v2`)

Worked Nov 26, 2026 from `docs/epic-narrative-v2.md`. One commit per ticket, plus a first commit that
adds the epic and the untracked map draft exactly as I found them. **Not merged, not pushed, not
deployed.** The solar numbers come from the frozen 2026-11-19 snapshot, unchanged.

## Preview locally

```bash
.venv/bin/python site/build.py && python3 -m http.server 8765 --directory site/dist
```

Then open http://localhost:8765. Tests: `.venv/bin/python -m pytest -q` (178 pass).

## What changed, by ticket

| Ticket | Result |
|---|---|
| 0. Queue input | **Done, not blocked.** Copied the real 15.6 MB workbook from Downloads over the HTML error page. `data/` stays out of git, so `analysis/place_transmission/INPUTS.sha256` + `INPUTS.md` record the inputs, and the grid build stops on a checksum mismatch. |
| 1. Multi-page build | `site/build.py` renders `site/templates/{index,grid,solar}.html`, all extending `base.html` (header + nav, shared `site.css` inlined, footer with a sources link). The BLM page moved to `/solar/` unchanged. Its `figures.json` is byte-identical to the deployed file (sha256 `1f7f4d82…`, checked by a test). All 5 anchors work, and `/#s1402`-style old links forward to `/solar/#…`. |
| 2. Grid page | `python -m analysis.place_transmission.build_grid`: checksums → entity totals → simplified balancing authority areas → `out/data.json` + `out/figures.json` (committed, with `SHA256SUMS` that `site/build.py` checks). **Its `data.json` is byte-identical to the draft's.** D3 is pinned at 7.8.5 (cdnjs), the category colors are unchanged, and type and base colors follow the site. `tests/test_grid_figures.py` asserts every headline figure in the epic. |
| 3. Front door | Headline 221 GW, then the funnel (221 → 43 GW → built 9.7% SW / 12.8% US / 24.3% ERCOT, with the ERCOT caveat), 3 BAAJA bullets with citations, bill status, and 2 cards. Every number is in `/overview/figures.json` with its source, and a test fails if a number on the page isn't. |
| 4. Solar framing | One draft paragraph at the top linking to The grid. Everything below it is identical to the deployed page. |
| 5. §225 check | The Senate-passed text **is posted**. §225(b)(2) is unchanged. §225(a)(3) is **wider** (see below). I updated the grid page's citation and the provider notes in `build_grid.py`. No classification changed. |
| Follow-up: §1402 caveat | The solar page now says the introduced text's lookback is 5 years and the Senate-passed text (S.Amdt. 6883 to H.R. 2347) uses "the 10 most recent calendar years". The "reportedly … not yet verified" wording is gone from the paragraph, chart legend and method note. Both baselines are still shown, and the "not law" caveat stays. No figures changed. |
| Follow-up: `/figures.json` | Restored: `/figures.json` is the solar figures again, byte-identical to the deployed file. The solar page still links its own copy at `/solar/figures.json` (same bytes). The front door's figures moved to `/overview/figures.json`; its link and the tests are updated. |
| 6. QA | All 3 pages checked at 1200 and 400 px, light and dark: no horizontal overflow, no console errors. Map tooltip, toggle and table selection work. 37 internal links and anchors resolve. |

## §225: introduced (S. 5653) vs Senate-passed (S.Amdt. 6883), compared Nov 26, 2026

- **(b)(2) jurisdiction: identical.** It covers all transmitting utilities, including §201(f) entities, so WAPA is covered. ERCOT utilities and exempt utilities that don't opt in are excluded.
- **(a)(3) "exempt transmitting utility": wider in the passed text.** The introduced text covered a State or political subdivision, or a co-op selling under 4,000,000 MWh/yr. The passed text adds any co-op with Rural Electrification Act financing, of any size, and agencies, instrumentalities and wholly owned corporations of those entities.
- **Effect on the map:** none for SRP, LADWP or IID, which are exempt under either text. Tri-State (0.5 GW, shown with PNM) *might* now be exempt if it has REA financing. I didn't check, so it stays "in a region", and the page says so.
- The passed text also has §225(g)(2): an exempt utility that owns facilities selected in a plan must still provide transmission service under §211A. It is not on the page. Worth a line?

## Judgment calls

1. **`figures.json` locations.** `/figures.json` keeps its old URL and bytes (the solar figures). Each page also has its own: `/solar/` and `/grid/` beside the page, and `/overview/figures.json` for the front door. `/overview/` holds only that file, with no page.
2. **Headline totals add up the per-provider values, each rounded to 0.1 GW (221.2 GW, 43.2 GW).** That matches the table and the epic. Summed before rounding they are 221.3 and 43.1; both are in `grid/figures.json` and the method note.
3. **I corrected the draft grid lede to match the data:**
   - "731 projects" became "731 requests" (LBNL rows are requests).
   - "11 territories" became 12: Idaho Power holds 1 request (0.2 GW) but has no circle.
   - "41 GW … belong to no region" became 38.3 GW (federal + state/city). Navajo-Crystal's 2.7 GW is unplaced, not "outside a region".
4. **"Built through these queues" shows 30.5 GW** (the draft said 31). The front door shows exact rates (9.7 / 12.8 / 24.3%) rather than "about 10%".
5. **CGEP's 100 GW / 38 GW figures are labeled "estimates CGEP cites".** CGEP's paper says "Some estimates suggest…" and footnotes others; reportedly Greenline Insights / C2ES, but I didn't verify that footnote. They are not CGEP's own model.
6. **Bill bullets.** Planning and cost allocation (§2103/§225) and backstop siting (§2101, amending FPA §216(b)) are each confirmed in both texts. I left kV thresholds off: IFP says 345 kV, CGEP says 230 kV, possibly for different paths.
7. **Map pipeline.** I kept the balancing-authority version that the page actually uses. The retail-territory variant (`build_map_data.js`, `simplify_retail.py`) writes a format the page can't read, so I left it as is.
8. **State outlines are committed as `sw_states.geojson`**, taken from the draft's `data.json` (us-atlas 3.0.1), instead of downloading the npm package.
9. **The map now draws at real pixel width,** so text stays legible on a phone. Below 520 px it drops the circle name labels and points to the table. I removed the draft's Google Fonts.
10. **"`southwest` notes"** was ambiguous. I read it as the provider/BAAJA notes in `build_grid.py` plus the grid page's citation.
11. **The build wipes `site/dist` before writing,** only for the default output path, so no stale files get uploaded.
12. **Subpages redirect `/grid` to `/grid/`** with one line of JS. Otherwise relative `data.json` and `figures.json` would miss if the host serves directories without the slash.
13. **Superseded files are left in place:** `map_draft/` and the top-level `entity_queue_totals.json` (`out/` replaces both). Delete them if you agree.

## Blocked

Nothing.

## Open questions for Samuel

1. **Deploy will now upload folders** (`grid/`, `solar/`). The README is updated. Check that your Vercel upload includes subfolders. Remember `--linkedin` and `--site-url` at build time.
2. **Not re-verified this session:**
   - Planning-region memberships and market dates (EDAM, Markets+, WAPA→SPP), carried over from the draft.
   - The DataLumos and CGEP links return 403 to scripts. CGEP was read through a fetcher, but DataLumos wasn't opened.
3. **Copy is draft throughout:** front door, grid lede, solar intro, and the ERCOT caveat wording.
4. **Bill status** was checked on congress.gov on Nov 26, 2026: passed Senate 62–33 on Nov 19, message sent to the House Nov 24, not law. Re-check before publishing.
