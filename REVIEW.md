# Review: Grid depth (branch `grid-depth`, from `narrative-v2`)

Worked Nov 26, 2026 from `docs/epic-grid-depth.md`. One commit per ticket, plus a first commit
adding the epic, `docs/roadmap.md` and the retail map draft as found. **Not merged, not pushed,
not deployed.** `/figures.json` is still byte-identical to the deployed file (tested).
`/solar/figures.json` adds one draft key, `esmeralda_7`; without it, it is byte-identical too (tested).
All 184 tests pass. (The narrative-v2 review is in that branch's history.)

## Preview locally

```bash
.venv/bin/python site/build.py && python3 -m http.server 8765 --directory site/dist
```

Rebuild the grid data from raw inputs: `.venv/bin/python -m analysis.place_transmission.build_grid`.

## New headline numbers (queue at end of 2025)

| | Five states (AZ, CO, NM, NV, UT): now on the pages | Four states (earlier scope): kept as `four_state` |
|---|--:|--:|
| Waiting to connect | **260.1 GW** | 221.2 GW |
| Requests | **918** | 731 |
| Signed agreement | **54.1 GW** (20.8%) | 43.2 GW |
| 2000–2020 capacity built | **8.3%** | 9.7% |
| WestConnect / NorthernGrid / CAISO+SPP | 99.7 / 55.1 / 64.3 | **74.6** / 55.1 / **50.5** (was 75.1 / 50.0) |
| Federal / state-city / unplaced | 10.4 / 27.9 / 2.7 | 10.4 / 27.9 / 2.7 |

Colorado alone is 38.9 GW: PSCo 24.1, Tri-State 10.7, Platte River 1.6, Colorado Springs 1.4,
Black Hills 1.0. The four-state split moved because Tri-State's 0.5 GW in New Mexico now counts
with SPP (see Ticket 2).

## Results by ticket

| Ticket | Result |
|---|---|
| 1. Service areas | The map draws HIFLD retail service territories colored by `CNTRL_AREA` → provider. `build_grid.py` rebuilds them from raw inputs, and the output is **byte-identical to the retail draft (sha `86ab02c94e…`)**. The tooltip names the local utility, and the method note explains NTUA → PacifiCorp → NorthernGrid. INPUTS now list the retail file (DataLumos 239091, checked in a browser); Control Areas is dropped as unused. Queue figures are unchanged. |
| 2. Colorado | Five states everywhere, including the front door (260 GW). The four-state series stays in `grid/figures.json` and `overview/figures.json`, and tests cover both. The map extent covers Colorado. The market view labels "SPP RTO, including RTO West (since April 1, 2026)", which shows the WestConnect/SPP seam through Colorado. |
| 3. Memberships | `analysis/place_transmission/memberships.csv` has 80 rows: provider × {plan, market, market_note, s225}, each with a source URL and the date checked. The build reads it and fails on a row with no source. The grid page shows "Memberships checked on November 26, 2026" and publishes the CSV. |
| 4. §225 | Added a draft line on §225(g)(2) (below). Tri-State's REA financing is **not confirmed**, so it stays non-exempt; the region split doesn't change either way. |
| 5. Seams (internal) | `docs/place-seams-analysis.md` and `analysis/place_transmission/seams.py`. **Verdict: at this level the data does not support the seams hypothesis.** Utilities in no region (SRP, LADWP) built the most (18.5%); regions range from 5.9% to 10.4%; the five states (8.3%) match CAISO's footprint (8.2%) and the non-ISO West (8.8%). Medians for years in queue are unreliable because operation dates are mostly missing. |
| 6. BLM × territory (internal) | `docs/place-blm-by-territory.md` and `blm_by_territory.py`. 304 of 342 five-state filings are placed by case polygon, 2 straddle, and **35 are unplaced (all 10 in CO: the case layer has no CO)**. BLM pace and overdue share barely vary by territory (about 90% of open filings overdue everywhere). **No filing is yet documented as held back by transmission.** Battle Born (NV, withdrawn 2021) cites "better proximity to transmission" alongside a BLM land-use reason. |
| 7. QA | All 3 pages checked at 1200 and 400 px, light and dark: no overflow, no console errors. 33 internal links and anchors resolve. Old `/#s1402` links still forward to `/solar/`. |

## Follow-up: framed as a pre-BAAJA starting point (draft)

Two passages now describe today's setup as a baseline, not an argument. Each has an inline
Draft tag. No figures changed; the ERCOT comparison and its caveat are untouched.

- **Grid page, opening paragraph.** The old last sentence ("that territory's planning region
  decides which new lines get built") is replaced. It now reads:
  > "Today each request is studied by the utility or grid operator whose lines it would join.
  > That provider plans new lines within its planning region, or on its own if it belongs to
  > none. This page records that starting point, before BAAJA, so that changes after it can be
  > measured."

  It makes no claim that fragmentation explains completion rates, which fits the internal seams
  verdict (Ticket 5).
- **Front door, BAAJA section.** One sentence after the CGEP estimates paragraph, linking to the
  grid page:
  > "The bill's joint planning between regions has no track record yet, so Almanac Grid tracks
  > the starting point: how the Southwest plans transmission and connects new power today,
  > before the bill."

## Follow-up: featured-project leads (internal, partial)

`docs/place-featured-leads.md`. Both parts are done, including BLM's Esmeralda 7 draft PEIS.
- **Draft PEIS:** it documents that all seven would connect at Greenlink West's Esmeralda
  Substation. BLM dropped a "Substation Capacity" alternative because it "cannot assume which
  projects will be able to tie into the substation". It gives no Greenlink schedule.
- **Esmeralda 7:** all seven filings are identified in the snapshot. All were filed in 2021, all
  are pending, and all have been past the §1402 measure's deadline since 2022.
  - BLM's 2021 release and each applicant's 2021 plan tie them to Greenlink West's Esmeralda substation.
  - BLM cancelled the joint EIS on Oct 9, 2025. Greenlink West is due mid-2027.
- **Verdict:** usable as a neutral BLM-process case. No record shows that transmission held
  them back, so the write-up makes no causal claim.
- **Correction:** the earlier BLM-by-territory doc named the wrong four filings as part of
  Esmeralda 7. That list is fixed.
- **Arizona denials:** no decision record is public for Mineral Park, Fragrant Sage or Sevenmile,
  and MLRS gives no reason.
  - Mineral Park's April 2023 draft variance report says the site was chosen for being "directly
    adjacent" to UNS Electric's planned Mineral Park Substation, and that it had a draft
    interconnection agreement. BLM denied it in February 2024 anyway, with no reason posted.
  - Nothing public on Fragrant Sage or Sevenmile.
  - None of the three is a transmission case. A FOIA request for the denial letters is the next step.
- **Lone Mountain:** confirmed as Leeward's "Esmeralda Solar Project" by a 2024 BLM categorical
  exclusion that names Lone Mountain Solar LLC.
- **Downloaded to your Downloads folder** (with your OK, Nov 27):
  `230427_Mineral Park Solar Draft VFAR_with_appendices.pdf`.

## Follow-up: Esmeralda 7 case study on the solar page (draft)

A new section, **"A case: the Esmeralda 7"** (`/solar/#esmeralda7`), between the 36-month table and
the project-type charts. It has an inline Draft tag and uses only facts the leads doc lists as
documented (BLM, Federal Register, NV Energy, MLRS).
- **What it says:**
  - Seven solar applications filed Jan 21 – Apr 28, 2021, planned around Greenlink West's
    Esmeralda substation. It quotes BLM's Aug 2021 release, and notes that Smoky Valley's plan also
    names existing facilities.
  - All seven pending on Nov 17, 2026. On the page's §1402 measure, each has been overdue since
    2022 (since 2023 even on the 2-year EIS deadline).
  - The joint review ended in October 2025: the ePlanning quote ("in agreement with the project
    developers, cancelled the EIS process").
  - The draft PEIS quote on dropping the "Substation Capacity" alternative ("no discretion over
    power purchase agreements…").
  - Greenlink West is due mid-2027, citing NV Energy's March 2026 WECC report (May 2027).
  - Links to the grid page's map (NV Energy, NorthernGrid).
- **No causal claim:** a "What the record doesn't show" paragraph says the record doesn't show
  whether either schedule affected the other. It also says no BLM reason for the cancellation was
  found, and that the queue data can't be matched to the seven.
- **Figures:** `solar/figures.json` gets `esmeralda_7`, added last. The build computes filing
  dates, status, review tier, applicant and overdue dates from the snapshot, by case serial, and
  fails if a serial is missing. The seven project names (BLM's Nov 2023 release), the dated record,
  the PEIS quote and source URLs are constants in `site/build.py`. The root `/figures.json` does
  not get the key.
- **Tests:** the root file is still checked byte for byte. `solar/figures.json` is checked with
  the added key removed, and the key must come last. A new test checks the seven cases, the Draft
  tag, the grid link and the PEIS quote.
- **Checked** at desktop width and at 400 px in dark mode, with no console errors. On a phone the
  case table scrolls sideways inside its box, like the page's other wide tables.
- **Left out on purpose (press only):**
  - Interior's Oct 14, 2025 statement that it "did not cancel the project".
  - The "after the summer of 2027" interview.
  - The Segment 2 airspace delay.
  - Developer brand names (Leeward, NextEra and others). The table shows the applicant of record
    from MLRS instead.

  Leaving out Interior's statement is a judgment call: a reader who knows it may see "the joint
  review ended" as one-sided. "Ended" is accurate for the joint EIS.
- **Not deployed.**

## Ticket 4: the §225(g)(2) wording for you to judge

Passed text (S.Amdt. 6883), identical in S. 5653:
> "In the case of an exempt transmitting utility that owns, controls, or operates electric
> transmission facilities described in paragraph (1), the Commission, notwithstanding section
> 211A(c), shall require the exempt transmitting utility to provide transmission services over
> such facilities pursuant to section 211A and the regulations of the Commission allocating the
> costs of the new or modified transmission facilities."

(g)(1) is what differs between the texts. Introduced: facilities "constructed or modified as a
result of this section". Passed: facilities "selected in a regional or joint interregional
transmission plan for the purposes of cost allocation".

Draft line now on the grid page:
> "Exempt utilities would not be wholly outside the new rules. If one owns or operates a line
> selected in a regional or joint interregional plan, FERC would require it to provide
> transmission service over that line under FPA §211A (§225(g)(2), the same in both texts)."

**Tri-State and REA financing.** The Q3 2026 10-Q (filed Nov 6, 2026) and the FY2025 10-K list
no RUS loans. RUS appears only in Basin's claim to be exempt. Tri-State has signed USDA New ERA
award letters, with "no guarantee as to the scope, amounts of funds, and the timing of such
disbursements, if any."

## Classification calls (Tickets 2–4; all in `memberships.csv`)

- **SPP RTO West members since April 1, 2026** (SPP's April 2 release; WAPA's membership page): Tri-State, Colorado Springs, Platte River and WAPA Rocky Mountain → planning "CAISO or SPP", market SPP RTO.
  - Colorado Springs and Platte River are municipal or joint-action utilities, so they are §225-exempt. They get a new status, `exempt_in_region`: exempt unless they opt in, but already in SPP's region. They count in the region totals, not "no region".
- **Tri-State's whole queue moves to SPP,** including 0.5 GW in New Mexico that was shown with PNM/WestConnect. Its New Mexico member co-ops' *territories* still draw by balancing authority (PNM), because the Colorado planning-area rule applies only in Colorado.
- **PSCo:** WestConnect (enrolled TO list), Markets+ planned October 2027 (Markets+ participant list; SPP's go-live date).
- **Black Hills Colorado Electric:** WestConnect (the list says "Black Hills Energy – Rapid City", so the entity is unclear), no market yet. SPP announced on Nov 25, 2026 that it will join SPP's RTO in late 2027, pending approvals. Not reclassified until it joins.
- **Colorado territory rule:** HIFLD's balancing authority codes put Platte River's owner cities in PSCO and Tri-State's co-ops in WACM. In Colorado each territory therefore follows its EIA planning area (`PLAN_AREA`). Black Hills' territory is assigned by name.
- **Re-verification changed notes, not categories:**
  - Markets+ is "October 2027" (APS, TEP, SRP, PSCo).
  - SRP is a Markets+ participant (not "announced plans").
  - PacifiCorp's EDAM start reads "since its May 2026 launch": CAISO doesn't state May 1.
  - "Joining" becomes "planned entry" for PNM, NV Energy, LADWP and IID.
  - Idaho Power: "no commitment found" (it is a Markets+ Phase Two participant and was leaning EDAM in 2024).
- **Provider count wording:** the grid page now says "17 utilities and grid operators" rather than "territories".

## Other judgment calls

1. **Placing BLM filings:** where territories overlap, the smaller one wins, matching the map's draw order. Without that, HIFLD's huge WAPA polygon made 150 filings look like straddles.
2. **Seams analysis classification:** by *current* membership, stated in the doc. Counting the 2026 SPP joiners as WestConnect would move WestConnect to 6.4% and CAISO/SPP to 5.9%; the verdict holds either way.
3. **Ticket 6 sources:** the cached MLRS and ePlanning records have no free text, so the transmission-tie search used press, BLM releases and a state siting filing. I didn't refetch any BLM data.
4. **Kept for reference:** `simplify_ba.py`, `sw_balancing_authorities.geojson`, `map_draft/`, `map_draft_retail/`. They are superseded by `out/`.

## Blocked

Nothing. These are partial:
- **Colorado BLM filings:** can't be placed. The BLM case layer was fetched for CA, NV, AZ, NM and UT only, and refetching would break the frozen-data rule.
- **Transmission-tie evidence:** not found for most closed filings.

## Open questions for Samuel

1. Is the §225(g)(2) line worded right? Is "wholly outside" too strong?
2. Should **Black Hills Colorado** show as an SPP RTO joiner now (announced, pending approvals), or wait until it joins?
3. **Tri-State's New Mexico member co-ops** still draw as PNM/WestConnect, while Tri-State's queue counts with SPP. Should the planning-area rule extend beyond Colorado? It would change about 10 New Mexico territories.
4. **Not confirmed from a primary source:**
   - WestConnect's member page is undated (footer 2022).
   - NorthernGrid lists "members", not "enrolled parties".
   - EDAM's exact launch day.
   - Whether the Esmeralda 7 projects depend on Greenlink West's Esmeralda substation: a search summary says so, but BLM's Nov 2023 release doesn't.
5. **Featured project:** Esmeralda 7 is now a draft case on the solar page, as a BLM-process
   case. It is not a transmission case. None qualifies as a transmission case yet. The leads, in order:
   - Battle Born's BLM correspondence.
   - The Esmeralda 7 PEIS record on Greenlink timing. The draft PEIS gives no Greenlink schedule.
   - The Arizona variance-area denials (Mineral Park, Fragrant Sage, Sevenmile).
6. **Esmeralda 7 case study:** should Interior's press-reported statement (applicants to file
   individual proposals) go in, attributed as press? Before it goes live, the leads doc also
   suggests asking NV Energy or the developers about queue positions.
7. **Copy is draft:** the Esmeralda 7 case study, the two starting-point passages above, the Colorado wording, "17 utilities and grid operators", the §225 lines, and the front door now saying "Southwest" with Colorado included.
