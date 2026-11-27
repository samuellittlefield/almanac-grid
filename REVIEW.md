# Review: One narrative spine (branch `narrative-spine`, from `grid-depth`)

Worked Nov 27, 2026 from `docs/epic-narrative-spine.md`. There is one commit per ticket, plus a first commit adding the epic.
**Not merged, not pushed, not deployed.** All 188 tests pass. (The grid-depth review is in that branch's history.)

- **Figures:** `/figures.json` and `/solar/figures.json` are byte-identical (tested). `grid/figures.json` is unchanged.
- **New keys:** `overview/figures.json` adds three keys at the end: `plain`, `path_to_power` and `glossary`. The front door's own test needs these, because every number on that page must appear in this file.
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
| A huge **260 GW** number and a lede | **The path-to-power graphic**: four gates side by side, then a funnel strip (260 GW → 54 GW → about 8% built) |
| "How much gets built" (funnel) | "Gate 2 today: how far proposed plants get". Adds "These are proposals… about 1 in 12 gigawatts got built". The funnel chart and the ERCOT caveat are kept |
| "What BAAJA would change for transmission" (three bullets) | "What BAAJA would change, gate by gate": one line on gate 1 (§1402) and one on gate 3 (§225, plus §2101 backstop siting). The CGEP estimate, citations and status line are kept |
| The starting-point sentence, buried in the BAAJA section | Its own short section, "The starting point" |
| "Where to next" cards | The same cards, each now labeled with its gate ("Gate 1", "Gates 2 and 3") |

**Cut:** the giant headline number (the funnel strip and the chart carry it). Also cut: the three-bullet list. Its content now fits in the gate 3 line.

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
| Grid | What BAAJA would change | What BAAJA would change at gate 3 |
| Solar | Solar: decided within 12 months, by filing year | How many solar applications BLM decides within a year |
| Solar | Solar applications past the §1402 deadline | How many open solar applications are past the §1402 deadline |
| Solar | A case: the Esmeralda 7 | Where gates 1 and 3 meet: the Esmeralda 7 |
| Solar | Decision timing by project type | For comparison: other project types on BLM land |

- **Kept:** "Read this first", "Solar applications: granted at the same rate, resolved far less often", "Methodology" and "Sources and method". Anchor ids are unchanged.
- **Opening panel:** Grid and Solar now open with the mini graphic (Grid: gates 2 and 3 highlighted; Solar: gate 1) and the two sentences from the epic.
- **Solar subhead:** replaced as specified.
- **Esmeralda 7:** opens with the "gates 1 and 3 meet" sentence. It makes no causal claim. The Grid page links to it under the queue table.

## Ticket 5 defaults: please confirm

1. **§225(g)(2):** "wholly outside" is gone, because the text doesn't say it. The line now reads: "Exempt utilities would still have one duty. It applies when an exempt utility owns, controls or operates a line selected in a regional or joint interregional plan. Then, under §225(g)(2), FERC 'shall require the exempt transmitting utility to provide transmission services over such facilities pursuant to section 211A.' That sentence is the same in both texts; which lines it covers differs (§225(g)(1))."
2. **Black Hills Colorado:** still WestConnect, with no market. Its tooltip now reads "Announced to join SPP's grid operator (late 2027, pending approvals)" in **both** map views. I added the planning view because joining SPP's RTO would change who plans its lines.
3. **Tri-State's New Mexico co-ops:** drawn as before. A Draft method note explains that Tri-State's queue counts with SPP while those co-ops sit in PNM's balancing area, and that the Colorado planning-area rule doesn't extend there.

## Other judgment calls

- **Gate 2 has no BAAJA line.** The sections Almanac tracks (§2101 and §2103) are about lines, not about how grid-connection requests are studied. I didn't read the whole bill to rule out a provision elsewhere, so the page makes no claim either way.
- **§1402 wording** follows the epic and `docs/plan.md`: deadlines, and developers can sue over a pattern of missed deadlines.
- **§2101 backstop siting** sits under gate 3. It is phrased as "would let FERC permit a qualifying line if states deny it or do not act."
- **Gate labels:** gate 3 is tagged "Almanac maps", not "measures", because the grid page maps who plans new lines rather than measuring them. Gate 4 is drawn dashed, with the label "Not measured".
- **Layout and links:** the graphic switches to a stacked layout below 700 px. Each gate links to its page and has a full spoken label.
- **Long sentences:** sentences over about 30 words were split in the reader-facing copy. Method notes, legal small print and quotations were left long.
- **Dependency:** `pyyaml` was added to `requirements.txt`. It was already installed in the venv.

## Checked

- **Layouts:** all three pages at 1200 px (light) and 400 px (dark). There is no page overflow and no console errors.
- **Links:** all 100 internal links and anchors resolve, including the links on the SVG gates.
- **Keyboard:** checked on term popups (Enter, Space, Escape) and on the graphic's gate links, which show a focus ring.
- **Tests:** 188 pass. The new tests cover glossary links, "waiting to connect" staying gone, the graphic's structure, and the "you are here" panels.

## Open questions for Samuel

1. The three Ticket 5 defaults above.
2. **Glossary wording.** In particular, check gigawatt (the 810,000-homes comparison), grid operator, RTO, and the plain description of §1402.
3. **Front door length.** Is the funnel chart still needed below the funnel strip, or should one of them go?
4. **Gate 2 under BAAJA.** Leave it out, or add "no change in the sections Almanac tracks"?
5. **All new copy is Draft:** the thesis, the graphic, the glossary, the "you are here" panels, the Esmeralda opener and the headings.
