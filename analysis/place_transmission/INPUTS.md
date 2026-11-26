# Inputs for the grid page

`data/` is not in git. These files must sit under `data/external/` for
`analysis/place_transmission/build_grid.py` to run; it checks each one against
`INPUTS.sha256` first and stops on a mismatch.

| File | Source | License |
|---|---|---|
| `lbnl_queued_up_2026/lbnl_ix_queue_data_file_thru2025.xlsx` (15.6 MB) | Lawrence Berkeley National Laboratory and GridTracker, [Queued Up: 2026 Edition](https://eta-publications.lbl.gov/publications/queued-2026-edition-characteristics), project-level data through the end of 2025 | CC BY 4.0 |
| `hifld_control_areas_2025/control-areas-geojson.geojson` (68 MB) | HIFLD Open, Control Areas (2021 boundaries), [archived on DataLumos](https://www.datalumos.org/datalumos/project/239072) after HIFLD Open shut down in August 2025 | Public domain (U.S. government) |

`hifld_retail_territories_2025/` is used only by the unfinished retail-territory
variant (`simplify_retail.py`, `build_map_data.js`), not by the page.

The queue file was restored on Nov 26, 2026: the copy that was here was an HTML
error page from a failed download. A file that size is a sign of the same
problem; the build's checksum check catches it.
