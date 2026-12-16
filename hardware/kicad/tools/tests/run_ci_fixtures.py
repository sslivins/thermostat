"""CI-level fixtures: ci.py end to end on a relocated copy of tests/demo.

    python3 tests/run_ci_fixtures.py --out DIR

Each case builds a fresh temp tree (so nothing depends on the checkout
location), applies a mutation and runs ``ci.py --root <tree> --no-fixtures``:

  demo     a copy of tests/demo, run with --policy demo
  product  the real projects.yaml shape (main + plate, skeleton), --policy product
  gated    product policy with main generated from the P0 gate fixture
           (stub boundary manifest included) and plate skeleton
  real     the checkout's own hardware/kicad (read-only), for policy misuse

A case may add a post-check on the outputs (e.g. boundary.json present,
BOM summary reasons).  C0 must exit 0 with no codes;
its outputs (the readable demo PDF, netlist, BOM) are kept as
DIR/demo/.  Every negative must exit 1 and emit its expected code, and
only codes in its allowed set.  Writes DIR/ci_fixtures.{json,md}.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

import yaml

TESTS = pathlib.Path(__file__).resolve().parent
TOOLS = TESTS.parent
KI_REAL = TOOLS.parent
DEMO = TESTS / "demo"
sys.path.insert(0, str(TOOLS))
import lib_check  # noqa: E402
import schgen  # noqa: E402
import shard  # noqa: E402  (tests/shard.py)
GATE_FALLOUT = {"CLI_FAIL", "REPORT_CORRUPT", "REPORT_INCOMPLETE", "EXPORT_MISSING", "ERC_ERROR",
                "ERC_UNWAIVED", "BOM_INPUT", "OUTPUT_MISSING", "CHILD_FAIL"}
CASES = []


def case(cid, expect, allowed=(), desc="", tree="demo", post=None, ignore_steps=()):
    def deco(fn):
        CASES.append({"id": cid, "expect": expect, "allowed": set(allowed) | ({expect} if expect else set()),
                      "fn": fn, "desc": desc or (fn.__doc__ or "").strip(), "tree": tree, "post": post,
                      "ignore_steps": set(ignore_steps)})
        return fn
    return deco


def build_tree(kind, td: pathlib.Path):
    if kind == "real":
        return KI_REAL, "demo"
    ki = td / "ki"
    if kind == "demo":
        shutil.copytree(DEMO, ki, ignore=shutil.ignore_patterns("out", "*.kicad_prl", "__pycache__"))
        return ki, "demo"
    ki.mkdir()
    st = yaml.safe_load((KI_REAL / "projects.yaml").read_text())
    if kind == "product" and (KI_REAL / "lib").is_dir():
        # the real product library (fpgen footprints, symgen symbols)
        shutil.copytree(KI_REAL / "lib", ki / "lib", ignore=shutil.ignore_patterns("__pycache__"))
        # catalog evidence resolves from lib/sourcing.yaml as ../../bom/evidence
        shutil.copytree(KI_REAL.parent / "bom" / "evidence", td / "bom" / "evidence")
    if kind == "gated":
        shutil.copytree(TESTS / "fixture_lib", ki / "lib")
        subprocess.run([sys.executable, str(TOOLS / "symgen.py"), str(ki / "lib")], check=True,
                       capture_output=True)
        m = ki / "main"
        m.mkdir()
        d = yaml.safe_load((TESTS / "p0" / "design.yaml").read_text())
        d["project"] = "thermostat-main"  # the canonical product root schematic
        d["lib"] = "../lib/thermostat.kicad_sym"
        d["lib_uri"] = "${KIPRJMOD}/../lib/thermostat.kicad_sym"
        (m / "design.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
        shutil.copy(TESTS / "p0" / "ports.yaml", m / "ports.yaml")
        shutil.copy(TESTS / "p0" / "waivers.yaml", m / "waivers.yaml")
        schgen.build(m / "design.yaml", m)
        st["library"]["status"] = "generated"
        st["projects"]["main"].update(status="generated")
    (ki / "projects.yaml").write_text(yaml.safe_dump(st, sort_keys=False))
    return ki, "product"


def boundary_applied(out):
    """main's contract boundary gate ran and passed: boundary.json present and empty"""
    p = out / "main" / "boundary.json"
    try:
        res = json.loads(p.read_text())
    except (OSError, ValueError) as e:
        return [{"code": "BOUNDARY_NOT_RUN", "msg": f"{p}: {e}"}]
    return [] if res == [] else [{"code": "BOUNDARY_NOT_RUN", "msg": f"boundary findings {res[:3]}"}]


def prereq_blocks_candidacy(out):
    """BOM computed with the failed gate recorded; --eligible withheld"""
    try:
        s = json.loads((out / "bom" / "bom-g2b-summary.json").read_text())
        log = (out / "bom.log").read_text()
    except (OSError, ValueError) as e:
        return [{"code": "ELIGIBILITY", "msg": f"bom outputs unreadable: {e}"}]
    bad = []
    if s.get("fab_candidate") is not False:
        bad.append("fab_candidate is not false")
    if "prerequisite gate(s) failed: gates-demo" not in s.get("header", ""):
        bad.append(f"summary header lacks the failed prerequisite: {s.get('header')!r}")
    return [{"code": "ELIGIBILITY", "msg": m} for m in bad]


def edit_state(ki, fn):
    p = ki / "projects.yaml"
    st = yaml.safe_load(p.read_text())
    fn(st)
    p.write_text(yaml.safe_dump(st, sort_keys=False))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def freeze(ki):
    """The documented freeze step (README): status frozen, handoff note, design.yaml removed."""
    edit_state(ki, lambda st: st["projects"]["demo"].update(status="frozen"))
    (ki / "demo" / "design.yaml").unlink()
    (ki / "demo" / "FROZEN.md").write_text("Frozen for the fixture; hand-maintained from here.\n")


@case("C0", None, desc="relocated demo tree: state, regen, library, gates, exports, BOM all pass")
def c0(ki):
    return None


@case("C1", "REGEN_DIFF")
def c1(ki):
    """generated schematic edited by hand (drift from design.yaml)"""
    p = ki / "demo" / "demo.kicad_sch"
    t = p.read_text()
    assert "3.3 V regulator" in t
    p.write_text(t.replace("3.3 V regulator", "3.3V regulator", 1))


@case("C2", "REGEN_MISSING", GATE_FALLOUT)
def c2(ki):
    """a generated sub-sheet deleted"""
    (ki / "demo" / "sense.kicad_sch").unlink()


@case("C3", "PROJECT_STATE")
def c3(ki):
    """design.yaml deleted while the project is still 'generated'"""
    (ki / "demo" / "design.yaml").unlink()


@case("C4", "REGEN_EXTRA")
def c4(ki):
    """stale extra sheet left in a generated project"""
    shutil.copy(ki / "demo" / "sense.kicad_sch", ki / "demo" / "old.kicad_sch")


@case("C5", "ERC_ERROR", {"ERC_UNWAIVED"})
def c5(ki):
    """frozen project edited natively: not regenerated or overwritten, still ERC-gated"""
    freeze(ki)
    p = ki / "demo" / "demo.kicad_sch"
    t = p.read_text()
    i = t.rindex("\t(sheet_instances")
    p.write_text(t[:i] + '\t(label "DANGLING_FIXTURE" (at 200.66 180.34 0) (effects (font (size 1.27 1.27))'
                 ' (justify left bottom)) (uuid "0c0c0c0c-0000-4000-8000-0000000000c5"))\n' + t[i:])
    return p   # its hash must be unchanged after the run


@case("C6", "PROJECT_STATE")
def c6(ki):
    """frozen without the FROZEN.md handoff note"""
    freeze(ki)
    (ki / "demo" / "FROZEN.md").unlink()


@case("C7", "REGEN_DIFF", {"ERC_UNWAIVED", "ERC_ERROR", "ERC_WARNING"})
def c7(ki):
    """generated library edited by hand"""
    p = ki / "lib" / "thermostat.kicad_sym"
    t = p.read_text()
    assert "3.3 V LDO" in t
    p.write_text(t.replace("3.3 V LDO", "3V3 LDO", 1))


@case("C8", "PROJECT_STATE")
def c8(ki):
    """projects.yaml missing"""
    (ki / "projects.yaml").unlink()


@case("C9", "PROJECT_STATE")
def c9(ki):
    """a schematic outside every declared project"""
    (ki / "rogue").mkdir()
    shutil.copy(ki / "demo" / "sense.kicad_sch", ki / "rogue" / "rogue.kicad_sch")


@case("C10", "PROJECT_STATE")
def c10(ki):
    """project marked skeleton while schematics exist"""
    edit_state(ki, lambda st: st["projects"]["demo"].update(status="skeleton"))


@case("C11", "PROJECT_STATE")
def c11(ki):
    """library marked frozen while its YAML sources remain and no handoff note"""
    edit_state(ki, lambda st: st["library"].update(status="frozen"))


@case("C12", "ERC_ERROR", {"ERC_UNWAIVED"}, post=prereq_blocks_candidacy,
      desc="library and project frozen (candidacy-eligible state) but ERC fails: "
           "BOM records the failed prerequisite and is not offered --eligible")
def c12(ki):
    edit_state(ki, lambda st: st["library"].update(status="frozen"))
    shutil.rmtree(ki / "lib" / "symbols")
    (ki / "lib" / "FROZEN.md").write_text("Frozen for the fixture.\n")
    c5(ki)


@case("C13", None, tree="product", desc="product policy: the real projects.yaml shape (main+plate skeleton) passes")
def c13(ki):
    return None


@case("C14", "PROJECT_STATE", tree="product")
def c14(ki):
    """product: plate entry deleted"""
    edit_state(ki, lambda st: st["projects"].pop("plate"))


@case("C15", "PROJECT_STATE", tree="product")
def c15(ki):
    """product: main ports key omitted (boundary gate would be skipped)"""
    edit_state(ki, lambda st: st["projects"]["main"].pop("ports"))


@case("C16", "PROJECT_STATE", tree="product")
def c16(ki):
    """product: main ports blank"""
    edit_state(ki, lambda st: st["projects"]["main"].update(ports=""))


@case("C17", "PROJECT_STATE", tree="product")
def c17(ki):
    """product: main entry deleted"""
    edit_state(ki, lambda st: st["projects"].pop("main"))


@case("C18", None, tree="gated", post=boundary_applied, ignore_steps={"lib_check", "lib_catalog", "bom"},
      desc="product: generated main with a ports manifest gets the boundary gate "
           "(boundary.json present and clean; fixture-library field/BOM completeness out of scope)")
def c18(ki):
    return None


@case("C19", "PROJECT_STATE", GATE_FALLOUT | {"MANIFEST"}, tree="gated", ignore_steps={"lib_check", "lib_catalog", "bom"})
def c19(ki):
    """product: main generated but its ports manifest file deleted"""
    (ki / "main" / "ports.yaml").unlink()


@case("C20", "PROJECT_STATE", tree="real")
def c20(ki):
    """the real tree run with --policy demo (policy downgrade)"""
    return None



# ------------------------------------------------ project identity (round 3)
@case("C21", "PROJECT_STATE", tree="product")
def c21(ki):
    """product: plate aliases main (same dir and root schematic)"""
    edit_state(ki, lambda st: st["projects"]["plate"].update(dir="main", root="thermostat-main.kicad_sch"))


@case("C21-2", "PROJECT_STATE", tree="demo")
def c21_2(ki):
    """any policy: a second project id resolving to the same dir/root (demo/. alias)"""
    edit_state(ki, lambda st: st["projects"].update(
        alias=dict(st["projects"]["demo"], dir="demo/.")))


@case("C21-3", "PROJECT_STATE", tree="demo")
def c21_3(ki):
    """any policy: project dir escapes the tree via .."""
    edit_state(ki, lambda st: st["projects"]["demo"].update(dir="../ki/demo"))


@case("C21-4", "PROJECT_STATE", tree="demo")
def c21_4(ki):
    """any policy: project dir is a symlink to another project's directory"""
    (ki / "demo2").symlink_to(ki / "demo", target_is_directory=True)
    edit_state(ki, lambda st: st["projects"].update(alias=dict(st["projects"]["demo"], dir="demo2")))


@case("C22", "PROJECT_STATE", tree="gated")
def c22(ki):
    """product: main bound to a different manifest file in its own dir (redirected manifest)"""
    shutil.copy(ki / "main" / "ports.yaml", ki / "main" / "ports-relaxed.yaml")
    edit_state(ki, lambda st: st["projects"]["main"].update(ports="ports-relaxed.yaml"))


@case("C22-2", "PROJECT_STATE", tree="gated")
def c22_2(ki):
    """product: main ports redirected outside its project dir"""
    (ki / "plate").mkdir(exist_ok=True)
    shutil.copy(ki / "main" / "ports.yaml", ki / "plate" / "ports.yaml")
    edit_state(ki, lambda st: st["projects"]["main"].update(ports="../plate/ports.yaml"))


@case("C22-3", "PROJECT_STATE", tree="gated")
def c22_3(ki):
    """product: main/ports.yaml is a symlink to another manifest"""
    alt = ki / "elsewhere.yaml"
    shutil.copy(ki / "main" / "ports.yaml", alt)
    (ki / "main" / "ports.yaml").unlink()
    (ki / "main" / "ports.yaml").symlink_to(alt)


# ------------------------------------------- product library (milestone 2)
@case("C23", "REGEN_DIFF", tree="product")
def c23(ki):
    """product: generated footprint hand-edited off the pads (silk moved): fpgen drift"""
    p = ki / "lib" / "thermostat.pretty" / "TI_DBV0005A.kicad_mod"
    t = p.read_text()
    assert '(layer "F.SilkS")' in t
    p.write_text(t.replace("(width 0.2)", "(width 0.12)", 1))


@case("C24", "LANDPATTERN", {"REGEN_DIFF", "LP_PLOT"}, tree="product")
def c24(ki):
    """product: a generated footprint's pad moved 0.1 mm (no longer the maker land pattern)"""
    p = ki / "lib" / "thermostat.pretty" / "TI_PW0014A.kicad_mod"
    t = p.read_text()
    assert "(at -2.9 -1.95)" in t
    p.write_text(t.replace("(at -2.9 -1.95)", "(at -2.8 -1.95)", 1))


@case("C25", "LANDPATTERN", {"LP_PLOT"}, tree="product")
def c25(ki):
    """product: a footprint added without a maker land_pattern record (stock copy, no generator)"""
    src = ki / "lib" / "thermostat.pretty" / "TI_DBV0005A.kicad_mod"
    (ki / "lib" / "thermostat.pretty" / "X_SOT23-5.kicad_mod").write_text(
        src.read_text().replace('(footprint "TI_DBV0005A"', '(footprint "X_SOT23-5"', 1))
    p = ki / "lib" / "provenance.yaml"
    st = yaml.safe_load(p.read_text())
    st["footprints"]["X_SOT23-5"] = {"source": "KiCad stock copy", "licence": "CC-BY-SA-4.0",
                                     "checked_by": "nobody"}
    p.write_text(yaml.safe_dump(st, sort_keys=False))


def native_sub(ki, old, new):
    """edit the native product symbol library (lib_catalog reads it, not the YAML)"""
    p = ki / "lib" / "thermostat.kicad_sym"
    t = p.read_text()
    assert old in t, old
    p.write_text(t.replace(old, new, 1))


def snap_path(ki):
    """the snapshot lib/sourcing.yaml names (jlc_evidence, relative to lib/)"""
    rel = yaml.safe_load((ki / "lib" / "sourcing.yaml").read_text())["jlc_evidence"]
    return (ki / "lib" / rel).resolve()


def snap_edit(ki, fn):
    p = snap_path(ki)
    d = json.loads(p.read_text())
    fn(d)
    p.write_text(json.dumps(d, indent=1))


@case("C36", "CATALOG_QTY", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c36(ki):
    """product: J2 BOM_Qty_Per_Refdes 8 on a nine-contact footprint (lead ruling: equals the plated pads)"""
    native_sub(ki, '(property "BOM_Qty_Per_Refdes" "9"', '(property "BOM_Qty_Per_Refdes" "8"')


@case("C36-2", "CATALOG_QTY", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c36_2(ki):
    """product: BOM_Qty_Per_Refdes 2 on an all-SMD part (ST_DPAK has no plated contact pads)"""
    native_sub(ki, '(property "MPN" "TS820-600B-TR"', '(property "BOM_Qty_Per_Refdes" "2")\n\t\t(property "MPN" "TS820-600B-TR"')


@case("C36-3", "CATALOG_QTY", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c36_3(ki):
    """product: J2 BOM_Qty_Per_Refdes 'nine' (not a positive integer)"""
    native_sub(ki, '(property "BOM_Qty_Per_Refdes" "9"', '(property "BOM_Qty_Per_Refdes" "nine"')


@case("C37", "CATALOG_SUPPLY", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c37(ki):
    """product: SQD40P10-40L_GE3 consigned with its Supply_Note blanked (lead ruling: name the source)"""
    p = ki / "lib" / "thermostat.kicad_sym"
    t = p.read_text()
    new, n = re.subn(r'\(property "Supply_Note" "[^"]*"', '(property "Supply_Note" ""', t, count=1)
    assert n == 1
    p.write_text(new)


@case("C37-2", "CATALOG_SUPPLY", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c37_2(ki):
    """product: Supply 'LCSC-ish' (neither JLC nor consigned)"""
    native_sub(ki, '(property "Supply" "consigned"', '(property "Supply" "LCSC-ish"')


@case("C38", "CATALOG_SUPPLY", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c38(ki):
    """e9a27b4 review 1: SQD40P10-40L_GE3's Supply and Supply_Note fields both deleted
    from the native symbol (it would default to JLC); the governed list in critical.yaml
    still names it, so the catalog fails"""
    p = ki / "lib" / "thermostat.kicad_sym"
    new, n = re.subn(r'\t\t\(property "Supply(_Note)?" "[^"]*"\n(?:\t\t\t.*\n)*?\t\t\)\n', "", p.read_text())
    assert n == 2, n
    p.write_text(new)


@case("C38-2", "CATALOG_SUPPLY", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c38_2(ki):
    """e9a27b4 review 1: Supply consigned kept, Supply_Note set to the placeholder 'TBD'"""
    p = ki / "lib" / "thermostat.kicad_sym"
    new, n = re.subn(r'\(property "Supply_Note" "[^"]*"', '(property "Supply_Note" "TBD"', p.read_text(), count=1)
    assert n == 1
    p.write_text(new)


@case("C38-3", "CATALOG_SUPPLY", {"REGEN_DIFF", "CATALOG_DRIFT", "CONSIGN_POLICY"}, tree="product")
def c38_3(ki):
    """e9a27b4 review 1: the governed entry deleted from critical.yaml while the symbol
    still says consigned (a consigned part needs a governed entry, so the list cannot
    be shortened silently)"""
    p = ki / "lib" / "critical.yaml"
    t = p.read_text()
    new, n = re.subn(r"\n  SQD40P10-40L_GE3:\n(?:    .*\n)+", "\n  {}\n", t, count=1)
    assert n == 1
    p.write_text(new.replace("consigned:\n  {}\n", "consigned: {}\n"))


@case("C40", "CATALOG_YAML", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c40(ki):
    """738580e review 4: the SN74LVC1G17DBVR candidate key re-indented into the ECS
    crystal's folded text (the slip that dropped it from the catalog)"""
    p = ki / "lib" / "sourcing.yaml"
    t = p.read_text()
    old = "    land-compatible.\n  SN74LVC1G17DBVR: >-\n"
    assert old in t
    p.write_text(t.replace(old, "    land-compatible.  SN74LVC1G17DBVR: >-\n", 1))


@case("C39", "CONSIGN_POLICY", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c39(ki):
    """1cf360b review 1 probe, end to end: the SQD40P10 governed entry AND the symbol's
    Supply/Supply_Note fields deleted (the catalog row came out a clean JLC row); the
    consignment policy baseline still has the entry"""
    p = ki / "lib" / "thermostat.kicad_sym"
    new, n = re.subn(r'\t\t\(property "Supply(_Note)?" "[^"]*"\n(?:\t\t\t.*\n)*?\t\t\)\n', "", p.read_text())
    assert n == 2, n
    p.write_text(new)
    c = ki / "lib" / "critical.yaml"
    new, n = re.subn(r"\n  SQD40P10-40L_GE3:\n(?:    .*\n)+", "\n  {}\n", c.read_text(), count=1)
    assert n == 1
    c.write_text(new.replace("consigned:\n  {}\n", "consigned: {}\n"))


@case("C26", "CATALOG_MAKER", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c26(ki):
    """product: a TI logic part cites a second-source LCSC row (TECH PUBLIC C19829662 for 1G17)"""
    native_sub(ki, '(property "LCSC" "C7836"', '(property "LCSC" "C19829662"')


@case("C27", "CATALOG_CLASS", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c27(ki):
    """product: JLC_Class claimed basic for an extended part"""
    native_sub(ki, '(property "JLC_Class" "extended"', '(property "JLC_Class" "basic"')


@case("C28", "CATALOG_MAKER", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c28(ki):
    """product: maker 'Texas Instrumentz' shares the 8-char prefix with the row's maker (prefix loophole)"""
    native_sub(ki, '(property "Manufacturer" "Texas Instruments"', '(property "Manufacturer" "Texas Instrumentz"')


@case("C29", "CATALOG_QUERY", {"CATALOG_DRIFT"}, tree="product")
def c29(ki):
    """product: the MPN key is absent from the snapshot (no query): cannot be 'not-listed'"""
    snap_edit(ki, lambda d: d["parts"].pop("TPS22918DBVR"))


@case("C29-2", "CATALOG_QUERY", {"CATALOG_DRIFT"}, tree="product")
def c29_2(ki):
    """product: the snapshot holds an {error} record for the MPN (failed query)"""
    snap_edit(ki, lambda d: d["parts"].__setitem__("TPS22918DBVR", {"error": "HTTP 503"}))


@case("C29-3", "CATALOG_SNAPSHOT", {"CATALOG_DRIFT", "CATALOG_MAKER"}, tree="product")
def c29_3(ki):
    """product: snapshot metadata invalid (fetched_utc removed) and a row with library 'unknown'
    (the malformed row is never evidence, so the symbol's LCSC code also loses its maker row:
    CATALOG_MAKER is the expected consequence)"""
    def f(d):
        d.pop("fetched_utc")
        d["parts"]["SN74LVC1G08DBVR"][0]["library"] = "unknown"
    snap_edit(ki, f)


@case("C29-4", "CATALOG_QUERY", {"CATALOG_DRIFT"}, tree="product")
def c29_4(ki):
    """product: the distributor spelling (ERJP08J103V) of a drawn MPN holds a failed query:
    the hyphenated MPN's empty result must not stand alone"""
    snap_edit(ki, lambda d: d["parts"].__setitem__("ERJP08J103V", {"error": "HTTP 429"}))


@case("C29-5", "CATALOG_QUERY", {"CATALOG_DRIFT", "CATALOG_MAKER"}, tree="product")
def c29_5(ki):
    """product: query_spellings maps ERJ-P08J103V to a different MPN (a 100 k part), not a spelling"""
    p = ki / "lib" / "sourcing.yaml"
    t = p.read_text()
    assert "ERJ-P08J103V: [ERJP08J103V]" in t
    p.write_text(t.replace("ERJ-P08J103V: [ERJP08J103V]", "ERJ-P08J103V: [ERJP08J104V]"))


def _erj_dup(**kw):
    """31d91a0 review F3: the hyphenated spelling's (empty) query gains a row
    for the same LCSC code C2088065, copied from ERJP08J103V with edits"""
    def f(d):
        row = dict(d["parts"]["ERJP08J103V"][0])
        assert row["lcsc"] == "C2088065"
        row.update(kw)
        d["parts"]["ERJ-P08J103V"] = [row]
    return f


@case("C29-6", "CATALOG_QUERY", {"CATALOG_DRIFT", "CATALOG_MAKER", "CATALOG_CLASS"}, tree="product")
def c29_6(ki):
    """product: C2088065 under both spellings with conflicting stock (first row must not win)"""
    snap_edit(ki, _erj_dup(stock=0))


@case("C29-7", "CATALOG_QUERY", {"CATALOG_DRIFT", "CATALOG_MAKER", "CATALOG_CLASS"}, tree="product")
def c29_7(ki):
    """product: C2088065 under both spellings with conflicting assembly class (basic vs expand)"""
    snap_edit(ki, _erj_dup(library="base"))


@case("C29-8", None, set(), tree="product")
def c29_8(ki):
    """product: C2088065 under both spellings with identical rows: one row, no finding"""
    snap_edit(ki, _erj_dup())


@case("C30", "CATALOG_COVERAGE", {"REGEN_DIFF", "CATALOG_DRIFT", "FIELD_MISSING"}, tree="product")
def c30(ki):
    """product: an on-board native symbol without an MPN (catalog must cover every native symbol)"""
    native_sub(ki, '(property "MPN" "SN74LVC1G08DBVR"', '(property "MPN" ""')


@case("C30-2", "CATALOG_ALT", {"REGEN_DIFF", "CATALOG_DRIFT"}, tree="product")
def c30_2(ki):
    """product: Alternates names a candidate that is not admitted (would clear single_source)"""
    native_sub(ki, '(property "Alternates" "none"', '(property "Alternates" "74LVC1G17W5-7"')


def freeze_lib(ki):
    edit_state(ki, lambda st: st["library"].update(status="frozen"))
    (ki / "lib" / "FROZEN.md").write_text("Frozen for the fixture; hand-maintained from here.\n")
    for y in (ki / "lib" / "symbols").glob("*.yaml"):
        y.unlink()


@case("C31", "LIB_HOLD", {"PIN_TABLE"}, tree="product")
def c31(ki):
    """product library frozen (YAML deleted) with open EP paste/via holds and plan §5 critical parts still pending: LIB_HOLD (+ PIN_TABLE for the pending list); catalog still covers the native symbols"""
    freeze_lib(ki)

# ------------------------------------ catalog strict typing (29c43d4 review F4)
def _row(d, mpn="SN74LVC1G08DBVR"):
    return d["parts"][mpn][0]


@case("C32", "CATALOG_SNAPSHOT", {"CATALOG_DRIFT", "CATALOG_MAKER"}, tree="product")
def c32(ki):
    """snapshot row stock is the string "12" (not an integer)"""
    snap_edit(ki, lambda d: _row(d).__setitem__("stock", "12"))


@case("C32-2", "CATALOG_SNAPSHOT", {"CATALOG_DRIFT", "CATALOG_MAKER"}, tree="product")
def c32_2(ki):
    """snapshot row stock is the boolean true (bool is an int subclass in Python)"""
    snap_edit(ki, lambda d: _row(d).__setitem__("stock", True))


@case("C32-3", "CATALOG_SNAPSHOT", {"CATALOG_DRIFT", "CATALOG_MAKER"}, tree="product")
def c32_3(ki):
    """snapshot row stock -1"""
    snap_edit(ki, lambda d: _row(d).__setitem__("stock", -1))


@case("C32-4", "CATALOG_SNAPSHOT", {"CATALOG_DRIFT"}, tree="product")
def c32_4(ki):
    """fetched_utc matches the ISO-Z pattern but is not a date (2026-02-30T25:61:00Z)"""
    snap_edit(ki, lambda d: d.__setitem__("fetched_utc", "2026-02-30T25:61:00Z"))


@case("C32-5", "CATALOG_SNAPSHOT", {"CATALOG_DRIFT", "CATALOG_QUERY"}, tree="product")
def c32_5(ki):
    """a non-list result that is not exactly {error: text} ({error: "", rows: []})"""
    snap_edit(ki, lambda d: d["parts"].__setitem__("TPS22918DBVR", {"error": "", "rows": []}))


@case("C32-6", "CATALOG_SNAPSHOT", {"CATALOG_DRIFT", "CATALOG_MAKER"}, tree="product")
def c32_6(ki):
    """row lcsc 'C7836x' (not C<digits>)"""
    snap_edit(ki, lambda d: _row(d).__setitem__("lcsc", _row(d)["lcsc"] + "x"))


def _src_edit(ki, old, new):
    p = ki / "lib" / "sourcing.yaml"
    t = p.read_text()
    assert old in t, old
    p.write_text(t.replace(old, new, 1))


@case("C33", "CATALOG_ALT", {"CATALOG_DRIFT"}, tree="product")
def c33(ki):
    """admitted alternate with approved: "yes" (a string, not the boolean)"""
    _src_edit(ki, "    approved: true\n", '    approved: "yes"\n')


@case("C33-2", "CATALOG_ALT", {"CATALOG_DRIFT"}, tree="product")
def c33_2(ki):
    """admitted alternate for a prefix (SN74LVC1G17), not the exact primary MPN"""
    _src_edit(ki, "    for: [SN74LVC1G17DBVR]\n", "    for: [SN74LVC1G17]\n")


@case("C33-3", "CATALOG_ALT", {"CATALOG_DRIFT"}, tree="product")
def c33_3(ki):
    """admitted alternate without evidence"""
    p = ki / "lib" / "sourcing.yaml"
    t = p.read_text()
    i = t.index("    evidence: >-", t.index("74LVC1G17W5-7:"))
    j = t.index("\n\n", i)
    p.write_text(t[:i] + t[j + 1:])


@case("C33-4", "CATALOG_ALT", {"CATALOG_DRIFT"}, tree="product")
def c33_4(ki):
    """admitted alternate with approved: 1 (a number, not the boolean)"""
    _src_edit(ki, "    approved: true\n", "    approved: 1\n")


@case("C34", "LANDPATTERN", {"LIB_HOLD", "LP_PLOT", "PIN_TABLE"}, tree="product")
def c34(ki):
    """library frozen (no generator, no regeneration check), then an F.Cu line drawn across the TPSI3050 barrier: the native checks still catch it"""
    freeze_lib(ki)
    p = ki / "lib" / "thermostat.pretty" / "TI_DWZ0008A.kicad_mod"
    t = p.read_text()
    p.write_text(t.replace("\t(embedded_fonts no)",
                           '\t(fp_line (start -5 0) (end 5 0) (stroke (width 0.2) (type solid)) (layer "F.Cu"))\n'
                           "\t(embedded_fonts no)", 1))

@case("C35", "STEP_CRASH", {"CATALOG_DRIFT"}, tree="product")
def c35(ki):
    """the JLC snapshot is truncated JSON: lib_catalog crashes; the crash is a coded finding, never a silent pass"""
    p = snap_path(ki)
    p.write_text(p.read_text()[:200])

def run_case(c, td: pathlib.Path):
    ki, policy = build_tree(c["tree"], td)
    if c["tree"] == "real":
        policy = "demo"  # C20: the misuse under test
    extra = []
    if (ki / "lib" / "holds.yaml").exists():
        # the copied tree is not a git checkout: the hold baseline is the
        # pristine registry, taken before the mutation
        bl = td / "hold-baseline.json"
        crit = ki / "lib" / "critical.yaml"
        bl.write_text(json.dumps({"keys": sorted(lib_check.registry_keys((ki / "lib" / "holds.yaml").read_text())),
                                  "policy": lib_check.policy_states(crit.read_text()) if crit.exists() else {},
                                  "authorisers": sorted(lib_check.load_authorisers(ki / "lib") or [])}))
        extra = ["--hold-baseline", str(bl)]
    watch = c["fn"](ki) if c["tree"] != "real" else None
    before = sha(watch) if watch else None
    out = td / "out"
    r = subprocess.run([sys.executable, str(TOOLS / "ci.py"), "--root", str(ki), "--out", str(out),
                        "--no-fixtures", "--policy", policy] + extra, capture_output=True, text=True)
    try:
        f = json.loads((out / "ci-findings.json").read_text())
    except (OSError, ValueError) as e:
        f = [{"code": "HARNESS_ERROR", "msg": f"ci-findings.json: {e}; rc={r.returncode}\n{r.stdout[-800:]}"}]
    f = [x for x in f if x.get("step") not in c["ignore_steps"]]
    if watch and sha(watch) != before:
        f.append({"code": "FROZEN_OVERWRITTEN", "msg": f"{watch.name} changed during the CI run"})
    if c["post"]:
        f += c["post"](out)
    if c["expect"] is None and r.returncode != 0 and not f and not c["ignore_steps"]:
        f.append({"code": "HARNESS_ERROR", "msg": f"rc={r.returncode} with no codes\n{r.stdout[-800:]}"})
    if c["expect"] is not None and r.returncode == 0:
        f.append({"code": "EXIT_ZERO", "msg": "ci.py exited 0 on a negative case"})
    return f, out, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--shard", help="K/N: run every N-th case from the K-th (1-based; tests/shard.py)")
    ap.add_argument("--commit", help="the revision under test, recorded in shard.json")
    ap.add_argument("--list", action="store_true", help="print the registered case ids and exit")
    a = ap.parse_args()
    if a.list:
        print("\n".join(c["id"] for c in CASES))
        return
    if not a.out:
        ap.error("--out is required")
    sh = shard.parse(a.shard)
    dst = pathlib.Path(a.out)
    dst.mkdir(parents=True, exist_ok=True)
    ids = [c["id"] for c in CASES]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        raise SystemExit(f"duplicate case ids: {dup}")
    (dst / "shard.json").write_text(json.dumps(shard.header("ci", a.commit, sh, ids), indent=1) + "\n")
    results = []
    for n, c in enumerate(CASES):
        if a.only and c["id"] not in a.only:
            continue
        if not shard.mine(n, sh):
            continue
        t0 = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="elec-sch-ci-") as td:
            td = pathlib.Path(td)
            try:
                f, out, r = run_case(c, td)
            except Exception as e:  # a crash is a failure, never a pass
                f, out, r = [{"code": "HARNESS_ERROR", "msg": f"{type(e).__name__}: {e}"}], None, None
            codes = sorted({x["code"] for x in f})
            ok = (not f) if c["expect"] is None else (c["expect"] in codes and set(codes) <= c["allowed"])
            if c["id"] == "C0" and out is not None and out.exists():
                if (dst / "demo").exists():
                    shutil.rmtree(dst / "demo")
                shutil.copytree(out, dst / "demo")
        results.append({"id": c["id"], "desc": c["desc"], "expect": c["expect"] or "pass",
                        "codes": codes, "ok": ok, "findings": f, "seconds": round(time.monotonic() - t0, 1)})
        print(f"{'PASS' if ok else 'FAIL'} {c['id']:4} expect={c['expect'] or 'pass':16} got={codes}")
        if not ok:
            for x in f[:8]:
                print(f"      {x['code']}: {str(x.get('msg'))[:240]}")
    (dst / "ci_fixtures.json").write_text(json.dumps(results, indent=1) + "\n")
    lines = ["| Case | Description | Expected | Emitted codes | Result |", "|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} | {r['desc']} | `{r['expect']}` | "
                     f"{', '.join(f'`{c}`' for c in r['codes']) or '—'} | {'pass' if r['ok'] else '**FAIL**'} |")
    (dst / "ci_fixtures.md").write_text("\n".join(lines) + "\n")
    bad = [r["id"] for r in results if not r["ok"]]
    print(f"ci fixtures: {len(results) - len(bad)}/{len(results)} ok" + (f"; FAILED {bad}" if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
