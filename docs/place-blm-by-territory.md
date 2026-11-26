# BLM solar filings by grid territory

Internal analysis, Nov 26, 2026. Not on any page. Tables come from
`python -m analysis.place_transmission.blm_by_territory` (full output in
`analysis/place_transmission/out/blm_by_territory.md`; one row per filing, with its territory and
placement method, in `out/blm_by_territory.csv`).

**Questions.** Do BLM decision times, §1402 overdue rates or outcomes for solar right-of-way
filings differ by the grid territory a project would connect in? And does any individual filing's
record tie a delay, denial or withdrawal to transmission or interconnection?

## Method

- **Filings:** every BLM solar right-of-way case in the frozen snapshot (2026-11-19, data as of
  Nov 17, 2026), the same set as the solar page. That is 486 cases, 342 of them in AZ, CO, NM, NV
  and UT.
- **Location:** the snapshot records only the state; it has no coordinates or county. Each filing
  is therefore placed by its case polygon from BLM's right-of-way case layer, fetched Nov 24, 2026
  for Place spike 2. That layer covers CA, NV, AZ, NM and UT only, so **no Colorado filing could
  be placed**.
- **Territory:** each polygon is overlaid on HIFLD utility service territories. The filing goes
  to the provider with the largest overlap, using the grid page's provider rules, including
  Colorado's planning-area rule. Where territories overlap, the smaller one wins, as on the map.
  This matters because HIFLD's WAPA "service territory" is one huge polygon lying under most
  utilities in Nevada and Arizona. Counting raw overlaps, 150 filings appeared to straddle WAPA
  and another provider; with the map's rule, 2 do.
- **Measures, as on the solar page:**
  - *decided within 12 months:* share of filings from 2016–2024 with any final disposition within 365 days;
  - *overdue (§1402 measure):* share of open filings more than 60 days past a deadline of 1 year from filing, or 2 years with an EIS;
  - *outcomes:* shares of all filings.

### Placement (five states, 342 filings)

| Method | Filings |
|---|--:|
| Case polygon in one provider's territory | 304 |
| Case polygon straddles two providers (second ≥ 10% of overlap) | 2 (APS/SRP, TEP/WAPA DSW) |
| Polygon outside every territory; nearest within 25 km | 1 |
| Not placed: no case polygon (all 10 Colorado filings, plus 25 in other states) | 35 |

## Results (five states)

| Planning region | Filings | Decided ≤ 12 mo (filed 2016–24) | Open now | Open & overdue | Granted | Rejected | Withdrawn | Closed, no reason | Pending |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| WestConnect | 76 | 10% (of 60) | 45 | 89% | 7% | 9% | 18% | 5% | 61% |
| NorthernGrid | 211 | 16% (of 155) | 119 | 93% | 13% | 4% | 17% | 8% | 58% |
| CAISO or SPP plans it | 4 | 33% (of 3) | 1 | 100% | 25% | 25% | 0% | 25% | 25% |
| No region: federal (WAPA DSW) | 16 | 21% (of 14) | 6 | 100% | 19% | 12% | 19% | 6% | 44% |
| Not placed | 35 | 18% (of 11) | 15 | 67% | 3% | 0% | 6% | 6% | 86% |
| **All five states** | 342 | 15% (of 243) | 186 | 90% | 11% | 6% | 16% | 7% | 60% |

By provider, NV Energy's territory holds 187 of the 342 filings. Its rates are NorthernGrid's: 18%
decided within 12 months, and 93% of the open ones overdue. APS's territory has 54 (12%, 88%),
PacifiCorp's 24 (5%, 93%) and WAPA DSW's 16 (21%, 100%). Every other provider has 13 or fewer.

**Reading.** BLM's numbers barely move with the grid territory. In every group with more than a
handful of filings, about nine in ten open applications are past the §1402 measure's deadline,
and 5–21% of filings were decided within a year. The WestConnect vs NorthernGrid gap (10% vs 16%
decided within a year) is really Arizona vs Nevada. These are different BLM state offices, with
different applicant mixes, and Nevada alone is 201 filings. Nothing here suggests BLM's pace
depends on which utility a project would connect to, which is what you'd expect: BLM's process
doesn't change with the grid territory. Small groups (CAISO/SPP, PNM, EPE) are too small to read.

## Filings tied to transmission or interconnection

**Where I looked:**
- **The snapshot's own records:** the cached MLRS case actions (fetched Nov 17, 2026) are action
  codes and dates with no free text. Only one solar case has a transmission-related action, a
  "Powerline Voltage (KV)" entry on NMNM105855326, and it records no reason.
- **The cached ePlanning (NEPA register) pages:** structured fields only.
- **Public records for the five-state filings that were withdrawn, rejected or long pending:**
  press, BLM releases and state siting filings, for the largest or best-documented of them.

| Filing | Status | Evidence | Verdict |
|---|---|---|---|
| **Battle Born Solar**, NV (NVNV105875177; Solar Partners VII / Arevia; 850 MW, Mormon Mesa) | Withdrawn July 2021 | A company spokesman told the *Las Vegas Review-Journal* (July 22, 2021) that it withdrew "to relocate it to a more optimal site with better proximity to transmission." But its letter to BLM, quoted in the same article, cites "recent communication" with the agency, and reserves the right to refile "should BLM policy change to allow for solar development in the original application area." The project also drew strong local opposition. | **Partly.** Transmission was one stated reason; a land-use objection from BLM appears to have been the trigger. Feature only with both reasons. |
| **Esmeralda 7**, NV (Lone Mountain, Smoky Valley, Nivloc, Gold Dust, Esmeralda Energy Center, Red Ridge 1 and 2: all filed 2021, all pending; corrected Nov 26, see `docs/place-featured-leads.md`) | Pending; BLM dropped the joint programmatic review in 2025 | The projects are planned around NV Energy's Greenlink West line. A search summary says BLM described them connecting to a 525 kV Esmeralda substation built with Greenlink West, but I could not find that line in BLM's Nov 6, 2023 release. The documented delay is BLM's 2025 decision to review them one by one (Interior, press). | **Not shown.** Their dependence on Greenlink is plausible, but no record ties their BLM delay to transmission. Worth a closer look at the PEIS documents. |
| **Eagle Eye**, AZ (AZAZ106273318; EAGL LLC / BrightNight; 400 MW, EA) | Withdrawn April 2026 | The June 2026 application to Arizona's siting committee (Case 263) says the project "was previously located entirely on BLM land," and moved to private and state land to add up to 700 MW of gas generation. It keeps its already approved 230 kV gen-tie to the Harcuvar substation. | **Not tied.** It was a redesign; the grid connection was secured. |
| Thira Solar 650 MW (UT), Roca Verde (NM), Kane Spring Canyon (NV), Stanley Solar (AZ), Calypte (AZ), Mineral Park (AZ, denied 2024), Fragrant Sage (AZ, denied 2025), Sevenmile (AZ, denied 2025) | Withdrawn or denied 2024–26 | Nothing found giving a reason. The Mineral Park variance report on ePlanning returned "not currently available". | **No information.** |

**Bottom line:** no filing in the snapshot is yet documented as delayed, denied or withdrawn
*because of* transmission or interconnection. Battle Born is the only case with a stated transmission
reason, and it comes with a competing one. If Samuel wants a featured project, the leads are:
- **Battle Born:** BLM's side of the withdrawal, in the Las Vegas Field Office correspondence.
- **Esmeralda 7:** the PEIS record on Greenlink timing.
- **The variance-area denials in Arizona** (Mineral Park, Fragrant Sage, Sevenmile): BLM's
  variance factors include access to transmission, so their decision records may say more.
