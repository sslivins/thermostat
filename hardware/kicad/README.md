# hardware/kicad

Gate 2b KiCad sources and the CI gates that check them. The design intent and
gate definitions are in `docs/g2b-schematic-plan.md` (§6). The interface
contract is `docs/interface-contract.md`; nothing here overrides it.

```
projects.yaml        the state of the library and of every project (the CI source of truth)
lib/                 project-local library: symbols/*.yaml -> thermostat.kicad_sym,
                     thermostat.pretty/ footprints, provenance.yaml
main/  plate/        the two boards (status: skeleton until their sheets land)
tools/               generators (symgen, schgen), gates (erc_gate, boundary_check,
                     lib_check, bom_build), the CI driver (ci.py, ci.sh), manifest.py
tools/tests/         gate fixtures (run_fixtures.py), CI fixtures (run_ci_fixtures.py),
                     and tests/demo, the readability exhibit
```

## Running

These checks run only in the pinned image (`kicad/kicad@sha256:95b9db85…`, KiCad
10.0.9), in CI or on builder.mi:

```
bash hardware/kicad/tools/ci.sh /tmp/kicad-out     # everything CI runs, plus manifest.json
python3 hardware/kicad/tools/ci.py --out /tmp/o --no-fixtures   # quicker local loop
```

`out/steps.tsv` lists every step and its exit code; `out/ci-findings.json`
collects all finding codes. A clean rules report checks connectivity and
conventions only. It does not verify ratings, footprints or safety.

In GitHub CI (`.github/workflows/kicad.yml`) the fixture suites run apart
from the gates, so that no job exceeds 45 minutes:

- `gates` runs `ci.sh OUT --fixtures-external`. The fixtures step is
  recorded as `SKIP: external`, and the flag is refused on the demo tree.
- `fixtures` is a matrix: lib in 2 shards, ci in 3. Each job runs
  `run_fixtures.py` or `run_ci_fixtures.py --shard K/N --commit $GITHUB_SHA`.
  Shards are round robin by registration index (`tests/shard.py`). Each
  shard writes `shard.json` (suite, commit, shard, every registered id)
  and a per-fixture `seconds`.
- `fixtures-merge` runs `tests/merge_fixtures.py` for each suite. The
  expected ids come from the runner's own `--list` at this commit, not from
  the shards. The merge fails (FIXTURE_COVERAGE / FIXTURE_FAIL) on any of:
  - a missing or repeated shard, or a mismatched N or commit;
  - a registered list that differs from `--list`;
  - an id that ran zero or two times, or ran without being registered;
  - any failed fixture.
  It then writes the usual `fixtures/` and `ci_fixtures/` outputs with
  their own manifest (artifact `kicad-fixtures-<sha>`).
  `tests/test_merge_fixtures.py` covers each failure case and runs first.
- `verify` checks both artifacts against their manifests and the commit.

Locally, `ci.sh` with no options still runs both suites unsharded.

## Project states

| status | source of truth | CI does |
|---|---|---|
| `skeleton` | nothing yet | fails if any `.kicad_sch` exists in the dir |
| `generated` | `design.yaml` (library: `symbols/*.yaml`) | regenerates into a temp dir and fails on any byte difference (`REGEN_DIFF/MISSING/EXTRA`); then runs every gate |
| `frozen` | the KiCad files, edited in the GUI | runs every gate; never writes to the project; needs `FROZEN.md` and no generator YAML |

A `.kicad_sch` outside every declared project fails as `PROJECT_STATE`.

While a project is `generated`, **do not edit its KiCad files in the GUI**: CI
will flag the drift. Edit `design.yaml` and run `schgen.py` instead.

## Freeze to hand-maintained (one way)

The generator is scaffolding. To retire it for a project (or for the library),
when Stefan or a reviewer wants to edit in KiCad:

1. In one commit:
   - set its `status: frozen` in `projects.yaml`;
   - add `FROZEN.md` in its directory, recording the commit it was frozen from and the reason;
   - `git rm` its `design.yaml` (library: `lib/symbols/*.yaml`).

   CI rejects a frozen project that still has generator YAML, or that has no
   `FROZEN.md` (`PROJECT_STATE`).
2. From then on, edit only in the KiCad GUI. Regeneration is skipped for that
   project. ERC gate, boundary check, lib_check, exports and BOM still run, and
   a CI fixture proves CI never rewrites a frozen file.
3. Don't go back: there is no frozen → generated path. To use the generator
   again you would need a new project directory and a lead ruling.

`ports.yaml` (boundary manifest) and `waivers.yaml` (ERC exceptions, each with
a rationale and reviewer acceptance) are hand-written in every state.
The generator never writes them.

The product registry is fixed: `projects.yaml` must hold exactly `main` and
`plate` (boards `main`, `plate`), and `main` must name its `ports` manifest in
every state, so the contract boundary gate can never be skipped. Once `main` is
gated, `out/main/boundary.json` is a mandatory output. `ci.py --policy demo`
exists only for the CI fixtures and is refused on this tree.

Each product id is bound to its canonical identity: `main` is `main/` with root
`thermostat-main.kicad_sch` and the reviewed manifest `main/ports.yaml`; `plate`
is `plate/` with root `thermostat-plate.kicad_sch` and no manifest. Under every
policy, `dir` must be a plain relative path inside the tree (no absolute path,
no `..`, no symlink), file keys must be bare names, nothing may be a symlink,
and no two projects may resolve to one directory or root schematic. A registry
or identity failure stops the run at the `state` step: no gate executes against
an aliased or redirected project.

A drawn owner sheet (a stub replaced by its owner's circuit) carries title-block
comments `Owner: #9`, `Owner_Rev: 9r7` and `Sources: V_BR:U94:3` (REF:PIN once drawn). A revision bump
is one commit that updates the sheet, the manifest stub and its source entries;
`boundary_check` rejects a wrong owner, a stale revision or an inventory mismatch.

Source identity: every `(net, REF)` in a stub's inventory binds exactly one
`expected_sources` row carrying that stub, its owner and its revision; stripping
them does not turn the row into a "stable" source (`SOURCE_ATTR`). Once drawn, the
inventory names the pin (`Sources: V_BR:U94:3`, manifest `sources: {V_BR:
[U94:3]}`), and the observed endpoint must be exactly that refdes and pin on that
net (`SOURCE_ENDPOINT`); every observed row, owned or stable, names its own refdes
as endpoint. A `(stub, net, REF)` is declared once and a refdes has one row per
net, whatever the list order (`SOURCE_ATTR`); source declarations are accepted
only on the power/ground classes that enforce them (`SOURCE_CLASS`). Stable
sources with no owner remain allowed.

## Native ERC/DRC overrides

Exclusions and anything that **weakens** a check are rejected
(`NATIVE_EXCLUSION`). That covers a severity lowered below KiCad's default, a
rule set to ignore, a pin-map cell lowered, and DRC exclusions. Overrides that
make a check **stricter** are allowed: warning → error, ignore → warning or error,
or a pin-map cell raised. Every exception goes in `waivers.yaml`.

## Library conventions

Generic R/C/L/D symbols use KiCad's stock pin numbering, so stock and JLC
footprints map without remaps:

- R, C, C_Polarized, L: pins 1 and 2 (polarised C: pin 1 = +);
- D, Schottky, Zener, LED: 1 = K, 2 = A, matching diode footprints where pad 1 = cathode;
- TVS (bidirectional): A1 / A2.

`lib_check` enforces this (`CONVENTION`). Every footprint has a provenance entry:
stock KiCad 10.0.9 with its SHA-256, or a vendor or hand-drawn source with its
datasheet reference (`PROVENANCE`). Critical parts carry a datasheet pin table
(`PIN_TABLE`). Which parts are critical comes from the independent list
`lib/critical.yaml` (`critical:` drawn parts, `pending:` plan §5 parts not
drawn yet, each with a reason), not from the per-symbol flag: the flag must agree
with the list both ways, so dropping the flag or the table from a listed part
fails. A listed part that is not drawn, a drawn part still pending, duplicate or
conflicting pin numbers (native symbol or table) and, in a frozen library, any
pending entry are `PIN_TABLE`.

### Footprints from maker land patterns (`fpgen`, `LANDPATTERN`)

Every product footprint carries a `land_pattern` record in `lib/provenance.yaml`:
the maker's drawing number and revision as printed, the document id (it must
exist in `lib/datasheets.yaml`, with URL and SHA-256), the land page and the
stencil page (integers >= 1), the corner radius, and the pads transcribed in mm
(KiCad orientation, y down, pin 1 top left). Copper, solder mask and paste are
separate in the record because TI draws them separately:

- `mask: {type: nsmd, margin: m}`: copper = printed land, mask opening = land + m;
- `mask: {type: smd, under: u}`: copper = land + 2u under the mask, mask opening = land;
- `mask: {type: aperture, size, at}`: pad on F.Cu only plus an unnumbered F.Mask
  pad (margin 0) for the opening;
- `paste: land` (stencil = land; the paste radius must equal the land radius),
  `paste: {size, at}` or `paste: {windows: [...]}` (unnumbered F.Paste pads,
  margin 0), or `paste: hold` (no paste yet; needs a `PASTE*` hold record with
  owner and phase). Per-pad overrides cover mixed pads (DSE, DDA, DNH exposed pads).
- radii per layer: `corner_r` is the radius of the printed feature; `paste_r`
  where the stencil drawing gives a different one. KiCad plots a roundrect with
  margin m at radius r + m, and a rect with m > 0 as a rounded rect of radius m;
  fpgen sets the copper ratio so every printed radius is the maker's.
- `keepouts: [{name, layers, rules, polygon}]`: rule areas the footprint
  carries (the TPSI3050 DWZ isolation-barrier keep-out on `*.Cu`: no tracks,
  vias, pads or pour), so the board DRC enforces them in phase 2.
- `paste: none` (batch 2b): no stencil aperture because the maker forbids
  paste on the land (the TC2030 test-probe pads); needs a `paste_note` citing
  the instruction, otherwise the record is unreadable (`LANDPATTERN`).
- shapes `roundrect | rect | oval | circle`; `circle` (a BGA ball land) needs
  equal width and height in the record and in the footprint.
- pad grids: `{grid: row, n, start, step, size, pins}` for a module edge row
  (pins must list exactly n numbers) and `{grid: array, rows, cols, pitch,
  size, pins}` for a ball array centred on the origin, row A at the top and
  column 1 at the left (top view); pins lists the balls present and each must
  lie inside rows x columns.
- `{npth: d, at, mask_margin}`: an unnumbered non-plated round alignment hole,
  pad size = drill (no copper ring), mask opening d + 2m on both sides. Plated
  holes and THT pads are still not representable. lp_plot also exports KiCad's
  Excellon drill files and checks each hole (pseudo-layers `NPTH`, `PTH`).

`tools/fpgen.py` builds the `.kicad_mod`; CI regenerates and fails on any byte
difference (`REGEN_DIFF`). `lib_check --require-land-pattern` then re-derives the
expected geometry from the record and compares every committed footprint
(`LANDPATTERN`) at feature level, both ways: every plotted copper, mask and
paste feature (layer, centre, size, shape, corner radius) must be in the record
and every recorded feature in the footprint. Pad numbers, rotation (0 only), layer
set (a numbered pad must be on F.Cu; paste-only numbered pads fail), explicit
mask and paste margins (KiCad's implicit board default is not accepted) and the
keep-outs are checked as well. **Undeclared artwork fails**: any line, arc,
circle, polygon, rectangle, text or copper zone on a copper (any layer, inner
included), mask, paste or Edge.Cuts layer, and any pad on B.* or an inner layer.
The drawing reference must resolve: document in `datasheets.yaml` and the page
within its `pages` count. Open holds are allowed while the library is generated;
when it is frozen every open hold is `LIB_HOLD`. These checks read the native
`.kicad_mod` and keep working after the generator is retired.

`tools/lp_plot.py` (CI step `lp_plot`, product policy) is the independent
half: each footprint is plotted alone to Gerber by the pinned kicad-cli and the
flashes, regions and draws on F/B.Cu, F/B.Mask, F/B.Paste and Edge.Cuts are
compared with the same record (`LP_PLOT`). It checks what a fab receives,
including KiCad's margin and radius arithmetic. The Gerbers are in the
`lp-plot/` artifact.

What no tool checks is the transcription itself: the **reviewer compares each
record with the cited page** (the `lib-svg/` renders in the CI artifact help).
Thermal vias under exposed pads (`VIA-EP` holds) and copper zones are layout
items (phase 2).

### YAML and pin names

All generator and gate YAML is read with `tools/strictyaml.py`: only `true` and
`false` are booleans, so a pin named `ON`, `OFF`, `YES` or `NO` stays a string.
symgen rejects non-string pin names or types (`SYMGEN_REJECT`), and `lib_check`
scans every native IC symbol for pin names that would be booleans or numbers in
YAML 1.1 (`PIN_NAME`), independently of the generator.
Footprint names are the maker's package code (`TI_DBV0005A`). Hand_Class:
H1 leaded, pitch ≥ 0.95 mm (iron); H2 leaded, pitch ≤ 0.65 mm; H3 leadless or
thermal pad (reflow or hot air only); H4 hand-only mechanical items; H0 bare
copper with no part fitted (the TC2030 test-probe pads; DNP in the BOM).

### Sourcing catalog (`lib/catalog.csv`)

`tools/lib_catalog.py` enumerates the **native** `thermostat.kicad_sym` (so it
still works after the library is frozen) and writes one row per symbol from the
JLC snapshot named in `lib/sourcing.yaml` (`hardware/bom/evidence/jlc-<date>.json`).
CI checks:

- `CATALOG_SNAPSHOT`: source; `fetched_utc` an ISO-Z timestamp that parses as a
  real date and is not in the future; each result a row list or exactly
  `{error: text}`; rows with library base/expand, `stock` an integer >= 0
  (not a bool or string) and `lcsc` `C<digits>`;
- `CATALOG_COVERAGE`: every native symbol with a footprint has Manufacturer and MPN;
- `CATALOG_QUERY`: the MPN was actually queried (a missing key or an `{error}`
  record is never "not-listed");
- `CATALOG_MAKER`: the LCSC code is a row whose maker equals the symbol's maker
  exactly, via `maker_aliases` (no prefix matching; second-source rows under the
  same MPN never count; the "JLCPCB Assembly" rows are not the maker);
- `CATALOG_CLASS`: `JLC_Class` equals the snapshot class;
- `CATALOG_ALT`: a symbol's `Alternates` must name only admitted alternates, and
  every `admitted_alternates` entry needs `approved: true` (the boolean; `"yes"`
  or `1` fail), `for` = exact MPNs of drawn symbols, and non-empty `maker`,
  `lcsc` and `evidence`;
- `CATALOG_DRIFT`: the committed CSV is current.

`single_source = yes` until an exact alternate is admitted in
`sourcing.yaml: admitted_alternates` (same maker-verified pinout and land pattern).
Candidates under review are listed in `alternate_candidates` and never clear the
flag. `hardware/bom/tools/jlc_fetch.py` records a failed query (HTTP 403/429,
timeout, connection error, a non-JSON body, a JSON body without the search
envelope, `code` != 200 or `success` false, a non-integer stock) as
`{error: ...}`; only a valid envelope yields a list, which may be empty
("not-listed"). Fixtures F0-F1 exercise each case with an injected opener.
A keyword search is read **to the end**: `jlc_fetch.py` pages through
`componentPageInfo.total` (25 rows per page, at most 40 pages) and records an
error, never a short list, when a full first page has no total, the page cap is
reached, a later page is empty, or fewer distinct rows than the total arrive
(fixtures F2-F2-5). Page 1 alone once hid the Bourns SMBJ45CA row (89 hits).
Every page must carry the same total as page 1. The live result can grow while
it is being paged (seen: 26 -> 51 hits, the exact row on page 3), which shifts
the page boundaries, so a changed total restarts the whole read; after 3
attempts it is an error. A later page without a total, with a bad envelope, a
non-list list, a row without componentCode, or a row count other than the
total implies, is an error (fixtures F3-F3-7). The endpoint has no exact-MPN
mode: searchType, componentModelEn and matchType were probed on
2026-12-14 PT and returned the unchanged keyword result (SMBJ45CA, 89 hits);
componentBrandList does filter, but by JLC's own brand strings, so it is not
used as the primary query.
Authorised-distributor stock (Digi-Key, Mouser) was not retrievable on
2026-12-14 PT (HTTP 403 / captcha, no API key); the column says so (Q-M2-1).

### Discretes (batch 2a-3)

Two-pin parts (`r`, `c`, `d_schottky`, `d_tvs_bi`) use the TWO_PIN templates
and the stock Device conventions (`CONVENTION`: pin 1 = K for diodes, so the
footprint's pad 1 is the cathode band). Three-lead diode packages use the
`darray` template: one glyph per diode, the common terminal on the right,
pin numbers shown, a hidden `no_connect` pin for an unconnected lead (BAS21
pin 2) so every pad maps to a pin. Their pin order differs between makers,
so each is `critical` with a datasheet `pin_table`. Discrete makers print one
land outline and no solder-mask definition: those records use the project
default mask (nsmd 0.05 mm) and say so in `mask_note`.

The diode glyph is derived from the verified pin roles, not a separate flag:
in a darray the common pin is named K or A and every arm takes the
opposite role (A1/A2 or K1/K2). common_is is only a cross-check, and
symgen refuses a contradiction (SYMGEN_REJECT, fixtures N57-N57-3).
lib_check POLARITY reads the native drawing, so it still holds after the
freeze: for a glyph whose triangles all point the same way, every K* pin must
attach beyond the tip and every A* pin behind the base (fixtures N57-4 and
N57-5 reverse a glyph natively). Bidirectional TVS glyphs and transistor arrows
(no A/K pin names) are not checked.

**Fabrication-readiness hold (mask and land tolerances).** The land, mask and
paste geometry follows each maker's drawing, or the project default where the
maker gives none (mask_note). Before fabrication readiness, confirm with the
chosen fab and assembler that their solder-mask registration and minimum mask
web, their paste-aperture rules and their fab tolerances suit these
footprints, in particular the fine-pitch and exposed-pad TI packages (DSE, DNH,
DDA, DRC, DSS, DBT). This is not a library gate and is not checked by CI.

### Modules and connectors (batch 2b)

Fixtures N58 to N58-15 and the P-L2 plot baseline cover the record forms below.

Gates hardened in the be1286c review:

- **jlc_fetch** treats a malformed envelope, a row without a code or model,
  a page duplicate, a missing total or a short page as a query error. Only
  the explicit zero envelope (`total: 0`) is a real empty result, and so
  `not-listed`. Covered by fixtures F4 to F4-11; snapshot `jlc-2026-12-15c`.
- **`paste: none`** needs `paste_note: {document, page, rev, note}` bound to
  the footprint itself: the document and revision are the land record's own
  (`land_pattern.document` / `rev`), the revision is the one registered for
  that document in `datasheets.yaml`, the page lies within its `pages`, and
  the document carries an approval `no_paste: [{footprint, page, rev}]` for
  this footprint. A valid citation copied from another footprint, a wrong
  revision or an unapproved self-citation fails (N58-10 to N58-20; N58-16 is
  the review probe that deleted all 50 A121 paste apertures under the TC2030
  citation).
- **Holds** are exactly `{id, what, owner, until}` of non-blank strings,
  `owner` a hw-* role and `until` one of `phase 2 layout`, `phase 2
  placement`, `fabrication readiness` (a YAML boolean is not an owner;
  N59-9, N59-10). A `LIB-DEV-*` hold runs until fabrication readiness.
- **PIN1_CUE**: every footprint with a declared `envelope` carries a
  diagonal F.Fab chamfer on pin 1's side of the body on each axis where pin
  1 is off-centre (fpgen puts it in pin 1's quadrant; N60 moves the ST_DPAK
  cue back to the 31d91a0 corner).
- **The Excellon parser** is a whitelist (KiCad's metric decimal header,
  G90/G05, defined tools, full `X…Y…` hits, M30). Slots, routes, modal
  coordinates, inch units, undefined tools and records after M30 fail
  (fixtures D0 to D7).
- **POLARITY** is checked per triangle. An arm pin is judged against the
  triangle on its line, and an array's common pin against every triangle,
  so one reversed arm fails (N57-6, plus product N57-7 AZ23C12 and N57-8
  BAT54C). Only opposed triangles on the same pin line (bidirectional
  TVS) are skipped.

| Part | Footprint | Source | Notes |
|---|---|---|---|
| ESP32-S31-WROOM-1U-N16R16V | `Espressif_ESP32-S31-WROOM-1U` | Espressif S31-WROOM-1/1U datasheet v0.5 (preliminary), Table 3-2 pins, Fig 11-2 recommended land | hold **S31-PRELIM** (re-check against the release datasheet); mask and paste are the project default (Espressif gives none); EP thermal vias are hold `VIA-EP` (phase 2). Pin 63 is ANT2 (disabled by default, note 3). Not listed at LCSC (`n/a` with na_reason). |
| A121-001-T&R | `Acconeer_A121_fcCSP50` | Acconeer A121 datasheet v1.8 Fig 9.1 (top view; Fig 3.1 is a bottom view), cross-checked with Acconeer's Altium library | 0.30 mm NSMD ball lands, 0.5 mm pitch; single source |
| TC2030-IDC-NL | `TagConnect_TC2030-IDC-NL` | Tag-Connect TC2030-IDC-NL footprint drawing rev B | 6 pads, 3 NPTH, no paste (note 3), contact-area keep-out; hold **TC-CLR** (note 2: 0.51 mm pad-to-track clearance becomes a phase-2 board rule) and **TC-PLACE** (phase-2 placement: back side, DNP, mating orientation, no paste in the flipped B.Paste output, cable/alignment access); DNP |
| TS820-600B-TR | `ST_DPAK` | ST DS2118 Rev 9: Fig 16 p8 DPAK footprint (tab 6.7 x 6.7, leads 3.0 x 1.6 at 4.572), pin numbering from the standard DPAK numbering of the p1 package figure (K, A on the tab, G), cross-checked against the outline's anode/cathode marking (lead ruling) | critical, pin_table 1 K / 2 A (tab) / 3 G; body envelope assumed centred on the land |
| ERJ-P08J103V | `Panasonic_ERJP08` | Panasonic ERJP08 datasheet p3 dimensions; land is **IPC-7351B 1206 density B, recorded deviation LIB-DEV-ERJP08** (Panasonic's land document timed out from builder.mi and the laptop, every mirror tried) | hold **LIB-DEV-ERJP08** blocks fabrication readiness until verified against Panasonic's recommended land |

Recorded deviations: lib_check's LANDPATTERN rule accepts a `deviation` only as
exactly `{id: LIB-DEV-*, basis, calc}` (non-blank strings) **and** an owned hold
with the same id, so a deviation can never silently stand in for a maker land
(fixtures P-L3, N59, N59-2, N59-3; N59-4 swaps the DPAK K/G lands).
`lib/holds.yaml` (schema 3) is the independent, permanent registry of
**every** footprint hold (not only deviations); each entry has `status: open`
or `status: cleared`. An open entry names id, footprint, owner and until,
and while it is open the footprint must carry that hold with the same owner
and until; a LIB-DEV entry also pins the cited record and `land_sha256`
(fpgen.land_digest of the deviated land), and the footprint must carry the
deviation. Deleting a hold (N59-16), or a deviation and its hold together
(N59-5), fails, as do an unregistered hold or deviation (N59-17, N59-6), a
hold whose until moved (N59-18) and a changed deviated land (N59-12).

Holds are never deleted (lead ruling on the fbb4b40 review): lib_check takes
a baseline, every (id, footprint) in the registry at the merge base with
origin/main and at every branch commit that touched holds.yaml (or its old
name deviations.yaml), and any of them missing now fails (N63-5 J2 MM-HOLE
deleted from both files, N63-6 the ERJP08 deviation, hold and entry deleted
together, N63-11 the git baseline over a branch that registered and then
deleted a hold). No baseline fails closed (N63-10); CI checks out the full
history for it. The checker does not judge evidence: a hold becomes
`status: cleared` only with `cleared_by: {issue: 10, comment: N}`, a land
digest and a note, and CI fetches comment N through the GitHub API
(workflow token, read-only `issues: read`). The comment must be on #10, its
author in `lib/hold_authorisers.yaml`, and its body must contain the line
`CLEAR-HOLD: <ID> land_sha256=<digest>` for that id and the land as it is
now; then the footprint may drop the hold and its deviation (P-L4, from a
recorded API response). A missing comment (N63), a wrong author (N63-2), id
(N63-3) or digest (N63-4), a real lead comment that does not clear it
(N63-7), a comment on another issue (N63-8) and an unreachable API (N63-9)
fail, as do a cleared entry without cleared_by (N59-7) or with a non-#10
reference (N59-8, N59-13), a cleared hold still on the footprint (N59-14)
and a land changed after clearing (N59-15). Recorded responses for fixtures
are in `tools/tests/hold_api/` (real API responses, trimmed to the fields
lib_check reads).
Catalog
`query_spellings` (sourcing.yaml) lets a distributor spelling of an MPN be
queried too: the key must be a drawn MPN, each spelling may differ only by
hyphens, rows of all spellings merge, and a failed query of any spelling fails
(run_ci_fixtures C29-4, C29-5). Rows of the same LCSC code from several
spellings are one row when maker, class and stock agree (C29-8); when they
disagree the code is CATALOG_QUERY "conflicting evidence" and no row is used,
never first-row-wins (C29-6 stock, C29-7 class).

Plated through-hole lands: a pad spec with `drill: d` is a plated land
(copper and nsmd mask on both faces, round finished hole d, no paste key; the
hole must leave an annular ring). lib_check accepts a `thru_hole` pad only as
a numbered circle/oval/rect with one round drill on `*.Cu *.Mask` with an
explicit mask margin and compares it with the record like any land
(run_fixtures N61..N61-8; plotted P-L5, N61-2).

Inner layers: the record's layer policy for a plated land is a land on every
inner copper layer (`(remove_unused_layers no)`; the record has no key to say
otherwise, N61-18). A pad with `(remove_unused_layers yes)` mismatches its
record (N61-16), and `keep_end_layers` / `zone_layer_connections` are not
representable (N61-15). lp_plot plots every footprint on a four-layer board
and expects each plated land on In1.Cu and In2.Cu (P-L5, P-L6; N61-17 is the
plotted regression with the inner lands removed).

Placement attributes: exactly one class token, the one the pads make it
(`through_hole` with a plated hole, else `smd`); `exclude_from_pos_files` and
`exclude_from_bom` only on an exempt bare pad; any other attr token fails
(N61-5, N61-9, N61-10, N61-12, N61-14). lp_plot also checks KiCad's actual
pick-and-place export: the part is listed once, and in the `--smd-only` file
iff the provenance mount is SMD (N61-11 doubled class, N61-13 a placed part
excluded). One definition of an exempt bare pad, `lib_check.bare_pad_exempt`,
serves both checks: the name is `TestPoint_Pad_*` or `Fiducial_*` and every
pad is smd with a positive size on exactly one copper side, a mask opening
on that side and no paste. With `exclude_from_pos_files` such a footprint
must give zero rows in both pick-and-place files, and zero rows is then the
valid result (P-L7); without a mask opening (N62, plotted N62-2), without
copper geometry (N62-3) or with paste (N62-4) it is a placed part.

BOM quantity per refdes (lead ruling): the symbol field `BOM_Qty_Per_Refdes`
(default 1) is the number of parts one reference designator places; J2 = 9
(nine single contacts on one footprint). lib_catalog CATALOG_QTY requires a
positive integer and, when it is above 1, the footprint's count of numbered
plated (thru_hole) pads (run_ci_fixtures C36 J2 = 8, C36-2 an SMD part = 2,
C36-3 not an integer). bom_build carries it as `qty` (line quantity = qty x
boards).

J2 (lead rulings, provisionally accepted): `MillMax_0914-2-15-20-77-14-11-0`
is one contact; `MillMax_0914-2_J2_1x09` is the nine-contact row (DET_A R C W1
Y1 G S1 S2 DET_B) at the contract 2.54 mm pitch with +1.5 mm on both sides of
R and C (gaps 4.04, 5.54, 4.04, then 2.54; span 26.32, flange hull +/-14.075,
inside zone B9 x +/-17 with the row centred at x 0). The maker gives only the
.029 in minimum hole for the .025 +/- .002 in tail, so the 0.85 mm hole / 1.40
mm land are a project calculation under hold MM-HOLE: the radial gap runs
0.042 to 0.173 mm and the ring is 0.235 mm at the 0.93 maximum hole before
registration; the 0.15 gap limit is unproven until the fab and solder process
confirm it. Hold J2-VIEW: pin 1 at -x in the component (back) face view; layout
confirms the mirrored view.

Batch 2b/C adds STM32L431CBU6 (UFQFPN48, EP holds PASTE-EP and VIA-EP),
the ECS-240-8-36-RWN-TR crystal, EVQP7C01P, MF-MSMF035/60X-2, BSS123,
MMBZ5242BLT1G, DMP10H400SE-13 and SQD40P10-40L_GE3.
Batch 2b/C2 adds REF3425IDBVR (TI DBV0006A; datasheet by text hash, see
datasheets.yaml `bytes_vary`), SUM90P10-19L-E3 (Vishay_D2PAK_AN826, from
AN826 on datasheet p8) and PCSR2512BR020M6 (RESI_PCSR2512, Kelvin 4-pad,
from the RESI C16009 V8 land on p3). SUM90P10's envelope is the combined
T/N factory-package maximum; PCSR2512 carries hold PCSR-ALIGN (first-article
overlap, seating and Kelvin 4-wire check). The crystal is single source:
the Yajingxin TXM24M0004252BBCEO00T was not admitted (+/-45 ppm year one vs
the ECS +/-35, and no A121 reference-clock limit is published), so the ECS
part carries `sourcing_risk` in sourcing.yaml (catalog flag, CATALOG_RISK if
the MPN is unknown). SHT45-AD1B-R2 (Sensirion_SHT4x_DFN4, SHT4x v6.4
Figure 17) has no die-pad land and a keep-out under the body (5.3) on every
copper layer (`*.Cu`; lead ruling on the 738580e review): no tracks, vias or
pour; pads stay allowed because KiCad counts the footprint's own four lands
against its own rule area.

Keep-out DRC (`lp_plot`): every footprint with a rule area is placed on the
four-layer board by KiCad itself (`pcbnew.FootprintLoad`, in a child process)
and checked with `kicad-cli pcb drc`. The bare footprint must trip no
`items_not_allowed`; a 0.2 mm track across the area's centroid must be
flagged on exactly the layers the record lists (P-L10: SHT4x and the TPSI3050
barrier on F/In1/In2/B, TC2030 on F.Cu only). The SHT4x area narrowed to F.Cu
in the footprint fails on In1 (N71) and B (N71-2).

Supply (lib_catalog CATALOG_SUPPLY): a symbol may carry `Supply`. The default
is `JLC` (bought and placed by JLC). `consigned` means the part is bought
elsewhere and consigned to JLC; it needs a non-empty `Supply_Note` naming the
source and the ruling, and the catalog flags it `consigned`. A `Supply_Note`
on a JLC part, or any other value, is a finding. SQD40P10-40L_GE3 is
consigned (Vishay via Digi-Key or Mouser; lead ruling on #10).

Consignment policy (lib_check CONSIGN_POLICY): the governed list in
`lib/critical.yaml` `consigned:` is protected like holds. Each entry has
`status` (active | removed), `maker`, `distributor`, `ruling` and `changes`,
all real strings. Entries are never deleted; CI compares them with the merge
base (plus the first branch commit carrying each entry). Any change needs a
`changes:` record citing an #10 comment by an approver that contains
`POLICY-CHANGE: <MPN> <field>=<value>` for each changed field; CI verifies it
through the GitHub API and fails if the API cannot be reached.

Approvers (lib_check AUTHORISERS; lead ruling on the 738580e review): for
both holds and the consignment policy the approvers are read only from
`lib/hold_authorisers.yaml` at the merge base (while the file is new on the
branch, its first branch commit). An edit on the PR head counts only when a
`changes:` record cites an #10 comment by a merge-base approver with the line
`AUTHORISER-CHANGE: add|remove <login>`, verified through the API; any other
edit is reported and ignored. Fixtures: the PR adds itself and approves its
own POLICY-CHANGE (N70, N70-2) or CLEAR-HOLD with its own AUTHORISER-CHANGE
(N70-3, N70-4); no approver baseline (N70-5); an authorised addition (P-L11).

Datasheet text hashes (`bytes_vary` docs): PR CI (`kicad.yml` datasheets job)
never downloads (lead ruling on the 738580e review): it re-hashes the copies
in an Actions cache that only `datasheets-live.yml` writes, from a download
whose text hash and page count matched. A doc missing from the cache fails
with "cache miss: run datasheets-live" (test_ds_text
cold_pr_cache_makes_no_vendor_request asserts no request reaches the vendor).
`datasheets-live.yml` runs weekly, on workflow_dispatch and on pushes to
`hw/**` that touch the datasheet tools or `datasheets.yaml`; it opens or
comments on the issue "datasheets-live: maker datasheet text changed" on a
mismatch. `tools/ds_schema.py` is the one strict schema both tools use
(booleans must be YAML booleans, hashes quoted hex). When a maker serves more
than one copy of the same revision, `text_sha256_also` lists the other
accepted text hashes, each with `why` the copies differ and the `ruling`,
added in a reviewed commit; any other hash still fails (tps3840, #14).

A PR that adds a datasheet or hash misses, because PR runs see only their
own ref's and main's caches. To onboard it, dispatch `datasheets-live` on
main with `pr: <N>`. The `pr-fill` job runs with a read-only token that is
not persisted, and executes nothing from the PR. It reads that PR head's
`datasheets.yaml` as one blob of data. `ds_text live --pr-trusted` then
refuses the whole manifest before any request or write if:
- the schema fails, or an id is not a safe file name;
- a URL is not https;
- a `strip` regex is not already on main for that id.

Downloads follow only https redirects (no file:, ftp: or http:). Every
body, redirect responses included, stops at 64 MiB. Before each connection,
the first request and every redirect hop, the host is resolved. Any
loopback, private, link-local, CGNAT, multicast, unspecified or reserved
address (v4 or v6, including v4-mapped) is refused. The socket connects to
the checked address, with TLS verified for the host name. All writes are confined to the scratch and cache directories. The
cache is saved only after an offline `verify` of the PR's whole manifest
passes against the filled cache. A doc that is unreachable and has no valid
cached copy fails the dispatch and leaves no partial key. Covered by
test_ds_text `pr_*`, `redirect_to_another_scheme_is_refused`,
`oversize_body_is_refused`, `oversize_redirect_body_is_refused` and
`address_classes_are_refused_v4_and_v6`.
Still deferred, with the reason: the parts listed in
`datasheets/inbox/README.md` (maker document not retrievable or ambiguous:
Molex FFCs, WAGO 2601, AC05, BT1, HSH1840, F1 clips, AON5820, VEML7700,
SKRTLAE010). C_BULK and
LMR38020 are on hold (#8); #9 store parts
other than AON5820 stay out.