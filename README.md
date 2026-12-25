# Rattle in enterprise systems (Research Edition 5)

Code, contracts, proofs, planted bugs, test harnesses and raw results behind **Side Of My Desk™ Research Edition 5**: *What Can You Build in Rattle for Enterprise Systems?*

**Status:** released with the preprint on 24 December 2026. Paper: https://doi.org/10.5281/zenodo.25617384. An edition page for engineers will follow at https://research.sideofmydesk.com/edition-5/.

- Rattle: https://github.com/anthropics/rattle, pinned to commit `3237c1496bb7566637d2bacf51c67d8c984d4e56` (initial release, 17 December 2026). Rattle itself is not included; see `EXPORT_NOTES.md`.
- All rules and data are invented or synthetic. No real company's rules, data or code are used.
- Claude models in Claude Code wrote the code, contracts, proofs and harnesses under the author's direction.

| Folder | What it holds |
|---|---|
| `rattle-field-report/` | Builds 1-5: authorization filter, scrubber, smuggling guard, JWT claims check, reconciliation |
| `article-snippets/` | Builds 6-11 (Lambda check, row guard, CI referee, retention, auto quote, boundary guards), gap fixes, follow-up runs, the E1 speed test (`e1/PROTOCOL.md`, `e1/raw.csv`) |
| `rattle-hands-on/` | The Hello, Rattle steps (h1-h5 in E1) |
| `build-tools/` | Timing, line-count and bug-planting scripts |

Build 10 (auto quote, `article-snippets/showcase/quote`): 91 lines of code, 42 of contract, 9 of proof (`build-tools/loc.sh`). Its incremental verify time was not measured.

`MANIFEST.sha256` lists the sha256 of every file except itself. `EXPORT_NOTES.md` lists what was left out and why.

## Licence

Code: MIT (`LICENSE`). Text, results and data: CC BY 4.0 (`LICENSE-RESULTS`). Rattle's own licence and notice are in `third_party/rattle/` (Apache 2.0).

Independent work by Side Of My Desk™ LLC; views are my own, not my employer's.
