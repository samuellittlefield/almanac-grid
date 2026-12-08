# Stream 2 questions, run of 2026-12-08

1. **MLRS was down, so I used BLM's own case map layer instead.** Every MLRS page (case pages and the home page) returned "upstream connect error" all session. As the per-case check I queried BLM's Rights-of-Way case disposition map service (the same layer `scripts/ingest_blm.py` falls back to): Authorized, Pending and Closed layers, by `CSE_NR`. None of the 177 watch-list serials is in Authorized or Closed; all 177 are in Pending. Is this layer an acceptable stand-in for MLRS on future runs when MLRS is down? It can lag MLRS, and it gives a disposition and date but no case actions (so it can't show NEPA steps).

2. **Bonanza Solar: a decision, but the case still reads Pending.** BLM's NEPA register shows the Record of Decision on 11/20/2026 (before BAAJA, so `after_baaja = no`). BLM's case layer still lists both Bonanza serials (NVNV105848474 and NVNV106871982) as Pending, and FAST-41 still shows the ROW final decision as not complete, estimated 12/19/2026. I logged the ROD once, on NVNV105848474. Should the later grant issuance, when it shows up in BLM's records, be logged as its own `decision_approved` row (with its own date), or treated as the same event?

3. **Off-list authorization: Yellow Pine Solar III (NVNV106272537), dated Dec 3.** Logged as off-list at medium confidence. The date comes from BLM's case records, not a decision document; MLRS would settle it.

4. **Two AZ solar cases show "Closed" with a 2042 date.** AZAZ106203845 and AZAZ106203846 (Solar Development Grant, no name) appear in BLM's Closed layer with CSE_DISP_DT 2303683140000, which is in 2042. They're off-list and the date is plainly a data error, so I didn't log them as changes. Want these flagged anywhere?
