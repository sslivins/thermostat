# KiCad built-in rule defaults (erc_gate NATIVE_EXCLUSION reference)

`kicad-10.0.9.json` holds, for the pinned KiCad 10.0.9 image:

- `erc_rule_severities`: every ERC rule key and its built-in default severity;
- `drc_rule_severities`: the same for DRC (used to reject lowered DRC severities in `.kicad_pro`);
- `erc_pin_map`: the default ERC pin-conflict matrix (0 OK, 1 warning, 2 error).

**Provenance:** extracted by `extract.py` from the KiCad sources at tag `10.0.9` (gitlab.com/kicad/code/kicad):

- `eeschema/erc/erc_item.cpp`
- `eeschema/erc/erc_settings.cpp`
- `pcbnew/drc/drc_item.cpp`
- `pcbnew/board_design_settings.cpp`

`fetch.sh [tag]` re-derives the file. Run it inside the pinned image on builder.mi or CI, never by hand-editing.

**Cross-check:** the ERC report's `ignored_checks` from a clean project in the pinned image is exactly the default ignore set (footprint_filter, four_way_junction, simulation_model_issue, single_global_label). erc_gate fails if a report differs.

**Bumping KiCad:** pin the new digest, run `fetch.sh <new tag>`, commit the new JSON, and bump `erc_gate.KICAD_VERSION` in the same commit.