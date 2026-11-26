# Inputs for the grid page

`data/` is not in git. These files must sit under `data/external/` for
`analysis/place_transmission/build_grid.py` to run; it checks each one against
`INPUTS.sha256` first and stops on a mismatch.

| File | Source | License |
|---|---|---|
| `lbnl_queued_up_2026/lbnl_ix_queue_data_file_thru2025.xlsx` (15.6 MB) | Lawrence Berkeley National Laboratory and GridTracker, [Queued Up: 2026 Edition](https://eta-publications.lbl.gov/publications/queued-2026-edition-characteristics), project-level data through the end of 2025 | CC BY 4.0 |
| `hifld_retail_territories_2025/electric-retail-service-territories-geojson.geojson` (195 MB) | HIFLD Open, Electric Retail Service Territories, [archived on DataLumos](https://www.datalumos.org/datalumos/project/239091) after HIFLD Open shut down in August 2025 | Public domain (U.S. government) |

The map draws utility service areas (since the grid-depth epic, Nov 26, 2026). It
no longer reads `hifld_control_areas_2025/control-areas-geojson.geojson` (HIFLD
Control Areas, [DataLumos 239072](https://www.datalumos.org/datalumos/project/239072)),
whose balancing authority polygons overlap; `simplify_ba.py` and
`sw_balancing_authorities.geojson` stay for reference.

The queue file was restored on Nov 26, 2026: the copy that was here was an HTML
error page from a failed download. A file that size is a sign of the same
problem; the build's checksum check catches it.
