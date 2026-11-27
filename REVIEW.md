# Review: One narrative spine (branch `narrative-spine`, from `grid-depth`)

Worked Nov 27, 2026 from `docs/epic-narrative-spine.md`. There is one commit per ticket, plus a first commit adding the epic.
**Not merged, not pushed, not deployed.** All 190 tests pass. (The grid-depth review is in that branch's history.)

- **Figures:** `/figures.json` and `/solar/figures.json` are byte-identical (tested). `grid/figures.json` keeps every existing key byte for byte and adds `transmission_organizations` (computed by `build_grid.py`), `bill`, `bill_gate_2` and `spp_cpp` at the end.
- **New keys:** `overview/figures.json` adds four keys at the end: `bill_gate_2`, `plain`, `path_to_power` and `glossary`. The front door's own test needs these, because every number on that page must appear in this file.
- **Map data:** `grid/data.json` changes only Black Hills' note text (Ticket 5).

## Preview locally

The preview is running at **http://localhost:8766**. Port 8765 was already taken by the main checkout's server, which I left alone. `.claude/launch.json` gains a `public-page-alt` entry for 8766.

```bash
.venv/bin/python site/build.py && python3 -m http.server 8766 --directory site/dist
```

## The spine

"A new power plant has to clear several gates before it runs. Almanac Grid measures two of them, records how they work today, and will track whether BAAJA changes them."

The gates live in one place, `PATH_GATES` in `site/build.py`. They feed the graphic and `overview/figures.json`.

## Front door, before and after

| Before | After |
|---|---|
| h1 "New power waiting to connect in the Southwest" | h1 "The path to power in the Southwest", followed by the spine as the lede |
| A huge **260 GW** number and a lede | **The path-to-power graphic**: four gates side by side. (A funnel strip beside it was removed in the follow-up; the funnel chart below carries the numbers.) |
| "How much gets built" (funnel) | "Gate 2 today: how far proposed plants get". Adds "These are proposals… about 1 in 12 gigawatts got built". The funnel chart and the ERCOT caveat are kept, plus a Draft note on §2106's withdrawal penalties |
| "What BAAJA would change for transmission" (three bullets) | "What BAAJA would change, gate by gate": one line each on gate 1 (§1402), gate 2 (§2106, §2110, §2111; added in the follow-up) and gate 3 (§225, plus §2101 backstop siting). The CGEP estimate, citations and status line are kept |
| The starting-point sentence, buried in the BAAJA section | Its own short section, "The starting point" |
| "Where to next" cards | The same cards, each now labeled with its gate ("Gate 1", "Gates 2 and 3") |

**Cut:** the giant headline number (the funnel chart carries it), and later the funnel strip beside the graphic. Also cut: the three-bullet list. Its content now fits in the gate 3 line.

## New terms (`site/glossary.yml`)

- **Terms defined:** proposed project, grid-connection request, interconnection agreement, the queue, transmission line, planning region, grid operator, utility, balancing area, RTO (added; the grid page uses it), land permit / right-of-way, BLM, gigawatt, BAAJA, §1402, §225, FERC.
- **How the links work:** the first use of a term on a page links to "Terms on this page" at the bottom.
  - With JavaScript on, tapping the term, or pressing Enter or Space on it, opens the definition in place. Escape closes it. This was checked by keyboard and at 400 px.
  - Without JavaScript, the link jumps to the list.
- **Gigawatt:** one gigawatt at full output for a year makes about as much electricity as **810,000 average U.S. homes** buy. That uses EIA's 10,791 kWh per home for 2022: 8,760,000 MWh ÷ 10.791 MWh. The definition says that solar and wind supply fewer homes.

**Wording changes (Ticket 1 and later):**
- **Front door:** "waiting to connect" or "waiting for a grid connection" became "proposed power plants asking to connect". This applies to the page title, description, h1 and lede.
- **Grid page, description and lede:** the same change, with "Almost none are built yet" added. The kicker "Interconnection queues" became "Grid-connection requests".
- **Grid page, stat labels:**
  - "Waiting to connect" became "Proposed, asking to connect".
  - "Built through these queues" became "Built from these queues".
  - "reached operation" became "became working plants".
- **Grid page, map:**
  - Tooltip: "In queue" became "Asking to connect".
  - Circle labels: "N gigawatts in the queue" became "N gigawatts of proposed projects asking to connect". This also fixes "1 gigawatts".
  - Table subtitle and map note: "Active capacity" became "Capacity of active grid-connection requests".
- **Solar page:** "New power projects … wait for a grid connection" was replaced by the "you are here" panel.
- **Test:** a new test fails if "waiting to connect" comes back on any page.

## Headings (Ticket 4)

| Page | Before | After |
|---|---|---|
| Grid | Who plans the Southwest's transmission | Who studies grid connections and plans new lines in the Southwest |
| Grid | What BAAJA would change | What BAAJA would change at gates 2 and 3 (with "Gate 2" and "Gate 3" subheadings) |
| Solar | Solar: decided within 12 months, by filing year | How many solar applications BLM decides within a year |
| Solar | Solar applications past the §1402 deadline | How many open solar applications are past the §1402 deadline |
| Solar | A case: the Esmeralda 7 | Where gates 1 and 3 meet: the Esmeralda 7 |
| Solar | Decision timing by project type | For comparison: other project types on BLM land |

- **Kept:** "Read this first", "Solar applications: granted at the same rate, resolved far less often", "Methodology" and "Sources and method". Anchor ids are unchanged.
- **Opening panel:** Grid and Solar now open with the mini graphic (Grid: gates 2 and 3 highlighted; Solar: gate 1) and the two sentences from the epic.
- **Solar subhead:** replaced as specified.
- **Esmeralda 7:** opens with the "gates 1 and 3 meet" sentence. It makes no causal claim. The Grid page links to it under the queue table.

## Follow-up: gate 2 in "what BAAJA would change" (Nov 27)

**Which text I read.** For the introduced text, S. 5653 on govinfo. For the Senate-passed text, the engrossed Senate amendment to H.R. 2347 (EAS, dated Nov 19, 2026) on govinfo. congress.gov's S.Amdt. 6883 text page currently shows only SA 6884, a one-line amendment to it. The EAS is the text as passed, floor amendments included. The page's existing §225(g)(2) and §1402 quotes match it word for word. The sources and the comparison are in `BILL_GATE_2` in `site/build.py`, and in `bill_gate_2` in both figures files.

**All three sections survive, with changes:**

| Section | Introduced (S. 5653) | Senate-passed (EAS) |
|---|---|---|
| §2106, consolidated planning | New FPA §318. Applies to **each transmission planning region**. Planned interconnection locations with an "upfront, fixed, zonal, per-megawatt cost"; a "generator cluster study process with a single decision point"; nonrefundable security; withdrawal penalties "sufficient to deter speculative projects" | New FPA **§228**. Applies to **each Transmission Organization** (FPA §3(29): RTOs, ISOs and other FERC-approved organizations). Locations for generation **and storage**, with an "upfront, fixed, subregional, per-megawatt fee". The study process covers generator interconnection **and transmission service** requests, with a single decision point (**"cluster" is gone**), nonrefundable security, and withdrawal penalties only "after the determination of total costs of interconnection … are provided to the customer". Adds a savings clause: FERC may find current or comparable processes compliant |
| §2110, computing and AI | FERC rulemaking within 1 year on computing tools, including AI, in interconnection studies; "reopen" it every 4 years | The same, but "initiate and finalize" a rulemaking at least every 4 years |
| §2111, grid data access | New FPA §232. Transmission providers keep the grid data that studies need; anyone asked must provide it within 15 days | New FPA **§233**. Same duties. Covered studies also include planning studies under §§224–229 and 232. Penalties fall under §316A. Exempt utilities are still excluded unless they opt in |

**What this means on the pages.** The request described §2106 as "consolidated interconnection and regional planning" with cluster studies. In the passed text it reaches only grid operators, and "cluster" is dropped. In these five states that means CAISO and SPP, not APS, PNM, NV Energy or other utilities that run their own studies. The pages say so.

**Where it shows (all Draft):**
- **Front door:** a gate 2 line in "What BAAJA would change, gate by gate" (now "three of the gates").
- **Graphic:** a BAAJA tag at gate 2 (now "BAAJA: queue rules"; see the next follow-up).
- **Funnel note:** "BAAJA §2106 would add withdrawal penalties meant to deter speculative requests. This chart does not show which requests are speculative, and Almanac Grid makes no forecast of what the penalties would change."
- **Grid page:** a "Gate 2" subsection with quotes and a citation note on what changed between the texts.

**Funnel strip** beside the graphic: removed. The full funnel chart stays.

## Follow-up 2: §2106 in the Southwest, plain graphic tags (Nov 27)

**Framing kept:** Transmission Organizations only, so CAISO and SPP here.

**(a) SPP's existing process.** On March 13, 2026, FERC accepted SPP's Consolidated Planning Process, which merges SPP's regional transmission planning with its generator interconnection studies: *Southwest Power Pool, Inc.*, 194 FERC ¶ 61,192 (2026), Docket ER26-414.
- **Where the details come from:**
  - The date and the description are from SPP's March 16 release, which says the order was issued March 13 and took effect March 1, 2026.
  - The FERC Reports citation and docket are from NEPOOL counsel's March 25 memo summarizing the order.
  - FERC's eLibrary copy of the order returns a browser-only page, so I didn't read the order itself. Troutman's write-up dates the order March 19, which is the FERC open meeting where the commissioners discussed it. The other sources say March 13.
- **On the Grid page** (Draft): one bullet states the acceptance and that the passed text lets FERC find a current or comparable process compliant (§228(d)). It makes no prediction.
- **Data:** the details are in `SPP_CPP` in `site/build.py` and in `spp_cpp` in `grid/figures.json`.

**(b) Requests in SPP's western members' areas: not confirmed, so the pages don't say.**
- SPP's 2024 RTO-expansion filings (FERC's Oct 3, 2024 deficiency letter and SPP's July 24, 2024 answer, ER24-2184/2185) say SPP was "working to consolidate" the expansion members' requests into its own generator interconnection process "beginning on the effective date". They also say SPP might ask to process Eastern and Western requests separately until it cleared its backlog.
- SPP's RTO Expansion page and its 2026 market-participant transition plan don't address generator interconnection at all.
- I found no SPP document saying what actually happened after April 1, 2026.

**(c) Share of the five-state queue** (end of 2025, new key `transmission_organizations` in `grid/figures.json`, computed in `build_grid.py`):

| | GW | Share of 260.1 GW |
|---|--:|--:|
| CAISO 39.7 + SPP 10.3 | **50.0** | **19.2%** |
| SPP RTO West members' own queues: Tri-State 11.3, Platte River 1.6, Colorado Springs 1.4 | 14.3 | 5.5% |

- **Why the two rows are separate:** the queue data predate April 1, 2026, and (b) is unconfirmed. The page says "50.0 GW, 19%", then "another 14.3 GW (6%) … joined SPP's RTO on April 1, 2026, after these data". The totals add the same rounded provider figures the headline uses.
- **No other keys changed:** every existing key in the grid figures is unchanged, checked by comparing the file before and after.

**Graphic tags:**
- The tags are now plain labels: gate 1 "BAAJA: deadlines", gate 2 "BAAJA: queue rules", gate 3 "BAAJA: joint planning". All three fit on one row at 400 px.
- Section numbers stay in each gate's link text, for example "BAAJA §2106, §2110 and §2111 would change it", and on the Grid page.
- The front door's gate 2 line now reads "each grid operator (here, CAISO and SPP)".

## Ticket 5: decided

Samuel confirmed all three defaults on Nov 27, 2026. They stand as built.

1. **§225(g)(2):** "wholly outside" is gone, because the text doesn't say it. The line now reads: "Exempt utilities would still have one duty. It applies when an exempt utility owns, controls or operates a line selected in a regional or joint interregional plan. Then, under §225(g)(2), FERC 'shall require the exempt transmitting utility to provide transmission services over such facilities pursuant to section 211A.' That sentence is the same in both texts; which lines it covers differs (§225(g)(1))."
2. **Black Hills Colorado:** still WestConnect, with no market. Its tooltip now reads "Announced to join SPP's grid operator (late 2027, pending approvals)" in **both** map views. I added the planning view because joining SPP's RTO would change who plans its lines.
3. **Tri-State's New Mexico co-ops:** drawn as before. A Draft method note explains that Tri-State's queue counts with SPP while those co-ops sit in PNM's balancing area, and that the Colorado planning-area rule doesn't extend there.

## Other judgment calls

- **§1402 wording** follows the epic and `docs/plan.md`: deadlines, and developers can sue over a pattern of missed deadlines.
- **§2101 backstop siting** sits under gate 3. It is phrased as "would let FERC permit a qualifying line if states deny it or do not act."
- **Gate labels:** gate 3 is tagged "Almanac maps", not "measures", because the grid page maps who plans new lines rather than measuring them. Gate 4 is drawn dashed, with the label "Not measured".
- **Layout and links:** the graphic switches to a stacked layout below 700 px. Each gate links to its page and has a full spoken label.
- **Long sentences:** sentences over about 30 words were split in the reader-facing copy. Method notes, legal small print and quotations were left long.
- **Dependency:** `pyyaml` was added to `requirements.txt`. It was already installed in the venv.

## Checked

- **Layouts:** all three pages at 1200 px (light) and 400 px (dark). There is no page overflow and no console errors.
- **Follow-up:** the graphic at 1200 px (dark) and 400 px (light) shows no overflow, and the Grid page has no console errors.
- **Links:** all 100 internal links and anchors resolve, including the links on the SVG gates.
- **Keyboard:** checked on term popups (Enter, Space, Escape) and on the graphic's gate links, which show a focus ring.
- **Tests:** 190 pass. The new tests cover glossary links, "waiting to connect" staying gone, the graphic's structure, the "you are here" panels, the gate 2 bill sections and their citations, and the CAISO/SPP share (in the JSON and on the page).

## Open questions for Samuel

1. **Glossary wording.** In particular, check gigawatt (the 810,000-homes comparison), grid operator, RTO, and the plain description of §1402.
2. **SPP's western members' requests.** Not confirmed (see the second follow-up). If you want the page to say whether Tri-State's and the others' requests now go through SPP, the next sources are the FERC orders in ER24-2184/2185, or a question to SPP.
3. **All new copy is Draft:** the thesis, the graphic, the glossary, the "you are here" panels, the Esmeralda opener, the headings, and the gate 2 copy on both pages and the funnel note.
