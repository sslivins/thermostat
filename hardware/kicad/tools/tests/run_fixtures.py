"""Gate fixtures (plan §6.3): P0 must pass; each negative must fail with
its reason code, and only with codes in its allowed set.

    python3 tests/run_fixtures.py --out DIR

Fixtures are P0 plus a declared mutation, generated fresh every run from
tests/p0 (design.yaml, ports.yaml, waivers.yaml) and tests/libfix.
Writes DIR/fixtures.json and DIR/fixtures.md; exit 1 on any fixture failure.
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

TESTS = pathlib.Path(__file__).resolve().parent
TOOLS = TESTS.parent
sys.path.insert(0, str(TOOLS))
import bom_build  # noqa: E402
import erc_gate  # noqa: E402
import gates  # noqa: E402
import lib_check  # noqa: E402
import schgen  # noqa: E402

FIX = []


def fixture(fid, expect, allowed=(), kind="sch", desc=""):
    def deco(fn):
        FIX.append({"id": fid, "expect": expect, "allowed": set(allowed) | ({expect} if expect else set()),
                    "kind": kind, "fn": fn, "desc": desc or (fn.__doc__ or "").strip()})
        return fn
    return deco


def part(d, sheet, ref):
    for s in d["sheets"]:
        if s["name"] == sheet:
            for p in s["parts"]:
                if p["ref"] == ref:
                    return s, p
    raise KeyError(ref)


def sub_text(path, old, new, count=1):
    t = path.read_text()
    if t.count(old) < 1:
        raise RuntimeError(f"fixture anchor not found in {path.name}: {old}")
    path.write_text(t.replace(old, new, count))


# ----------------------------------------------------------------- schematic
@fixture("P0", None, desc="baseline: every net class, both declared V_BR sources, chain, flags")
def p0(d, p, w):
    return None


@fixture("N1", "PORT_MISSING", {"PORT_UNLISTED", "ERC_ERROR", "ERC_UNWAIVED", "DRIVER_COUNT"})
def n1(d, p, w):
    """renamed hierarchical port (sub-sheet label CTRL -> CTRL_X)"""
    return lambda out: sub_text(out / "ui_branch.kicad_sch", '(hierarchical_label "CTRL"',
                                '(hierarchical_label "CTRL_X"')


@fixture("N2", "ENDPOINT_MISMATCH", {"ENDPOINT_EXTRA"})
def n2(d, p, w):
    """stable endpoint moved to a different pin (U2 CTRL wired to pin 6)"""
    _, u2 = part(d, "root", "U2")
    u2["pins"][3], u2["pins"][6] = u2["pins"][6], u2["pins"][3]


@fixture("N3", "ENDPOINT_EXTRA", {"PULL_MISMATCH"})
def n3(d, p, w):
    """extra endpoint on a boundary net (R9 CTRL->GND)"""
    part(d, "root", "R1")[0]["parts"].append({"ref": "R9", "sym": "R", "value": "1M",
                                             "pins": {1: "CTRL", 2: "GND"}})


@fixture("N4", "DRIVER_COUNT", {"ENDPOINT_EXTRA", "ERC_ERROR"})
def n4(d, p, w):
    """two outputs on a push-pull net"""
    part(d, "root", "R1")[0]["parts"].append({"ref": "U9", "sym": "FX_OPA", "value": "OPA",
                                             "pins": {1: "VSYS", 2: "GND", 3: "ID", 4: "CTRL"}})


@fixture("N5", "OD_PULL_MISSING", {"ENDPOINT_MISMATCH", "ERC_ERROR"})
def n5(d, p, w):
    """open-drain net with its pull removed"""
    s, r1 = part(d, "root", "R1")
    s["parts"].remove(r1)


@fixture("N6", "OD_PUSH_PULL", {"ENDPOINT_EXTRA", "ERC_ERROR"})
def n6(d, p, w):
    """open-drain net with a push-pull output driver"""
    part(d, "root", "R1")[0]["parts"].append({"ref": "U9", "sym": "FX_OPA", "value": "OPA",
                                             "pins": {1: "VSYS", 2: "GND", 3: "ID", 4: "nFLT"}})


@fixture("N7", "POWER_DECL")
def n7(d, p, w):
    """V_BR with one of its two expected_sources entries deleted"""
    vbr = next(n for n in p["nets"] if n["name"] == "V_BR")
    vbr["expected_sources"] = [s for s in vbr["expected_sources"] if s["id"] != "U94"]


@fixture("N7b-1", "POWER_TRANSITION", {"POWER_OBSERVED", "SOURCE_ENDPOINT"})
def n7b1(d, p, w):
    """source marked observed while its stub is still a placeholder"""
    vbr = next(n for n in p["nets"] if n["name"] == "V_BR")
    vbr["expected_sources"][0]["state"] = "observed"
    vbr["expected_sources"][0]["endpoint"] = "XA1:1"


@fixture("N7b-2", "POWER_TRANSITION")
def n7b2(d, p, w):
    """stub sheet Stub_Rev differs from the manifest"""
    part(d, "ui_branch", "XA1")[1]["fields"]["Stub_Rev"] = "8r11"


@fixture("N7b-3", "POWER_TRANSITION", {"POWER_DECL"})
def n7b3(d, p, w):
    """manifest says the stub is drawn but the placeholder is still there"""
    p["stubs"]["B"]["state"] = "drawn"


@fixture("N8-1", "POWER_OBSERVED", {"ERC_ERROR"})
def n81(d, p, w):
    """power_out pin on a stub placeholder"""
    part(d, "energy_store", "XB1")[1]["sym"] = "FX_STUB_B_PWR"


@fixture("N8-2", "POWER_OBSERVED", {"ENDPOINT_EXTRA", "ERC_ERROR"})
def n82(d, p, w):
    """unlisted visible power_out on V_BR"""
    part(d, "root", "R1")[0]["parts"].append({"ref": "U9", "sym": "FX_REG", "value": "REG",
                                             "pins": {1: "VSYS", 2: "GND", 3: "V_BR"}})


@fixture("N9-1", "FLAG_SET", {"ERC_ERROR"})
def n91(d, p, w):
    """PWR_FLAG removed from V_BR"""
    part(d, "root", "R1")[0]["flags"] = ["GND"]


@fixture("N9-2", "FLAG_SET", {"ERC_ERROR"})
def n92(d, p, w):
    """extra PWR_FLAG on VSYS"""
    part(d, "root", "R1")[0]["flags"] = ["GND", "V_BR", "VSYS"]


@fixture("N9-3", "FLAG_SET", {"PORT_MISSING", "PORT_UNDECLARED", "ERC_ERROR", "ERC_UNWAIVED"})
def n93(d, p, w):
    """stub pin no-connected but not listed as such"""
    part(d, "ui_branch", "XA1")[1]["pins"][5] = "NC"


@fixture("N10", "CHAIN_ORDER", {"ENDPOINT_MISMATCH", "ENDPOINT_EXTRA"})
def n10(d, p, w):
    """reversed 165 chain"""
    _, u4 = part(d, "root", "U4")
    _, u5 = part(d, "root", "U5")
    u4["pins"].update({3: "Q0", 4: "Q1"})
    u5["pins"].update({3: "QH_A", 4: "Q0"})


@fixture("N11", "ERC_UNWAIVED")
def n11(d, p, w):
    """new ERC warning (dangling no-connect) with no waiver"""
    return add_dangling_nc


def add_dangling_nc(out):
    sub_text(out / "p0.kicad_sch", "\t(sheet_instances",
             '\t(no_connect (at 300.99 280.67) (uuid "0b0b0b0b-0000-4000-8000-000000000011"))\n\t(sheet_instances')


@fixture("P0w", None, desc="N11 plus a one-to-one waiver with rationale and ack: must pass")
def p0w(d, p, w):
    w["erc"] = [{"rule": "no_connect_dangling", "sheet": "/",
                 "items": ["0b0b0b0b-0000-4000-8000-000000000011"],
                 "rationale": "fixture: proves a matched waiver passes", "ack": "fixture"}]
    return add_dangling_nc


@fixture("N12", "WAIVER_STALE")
def n12(d, p, w):
    """stale waiver (matches no violation)"""
    w["erc"] = [{"rule": "pin_not_connected", "sheet": "/", "items": ["00000000-0000-4000-8000-000000000000"],
                 "rationale": "stale", "ack": "fixture"}]


@fixture("N13-1", "NATIVE_EXCLUSION")
def n131(d, p, w):
    """native severity override (a rule set to ignore) in .kicad_pro"""
    def post(out):
        pro = json.loads((out / "p0.kicad_pro").read_text())
        pro["erc"] = {"rule_severities": {"no_connect_dangling": "ignore"}}
        (out / "p0.kicad_pro").write_text(json.dumps(pro, indent=2))
    return post


@fixture("N13-2", "NATIVE_EXCLUSION", {"ERC_UNWAIVED"})
def n132(d, p, w):
    """native ERC exclusion in .kicad_pro"""
    def post(out):
        add_dangling_nc(out)
        pro = json.loads((out / "p0.kicad_pro").read_text())
        pro["erc"] = {"erc_exclusions": [["no_connect_dangling|300990000|280670000|"
                                          "0b0b0b0b-0000-4000-8000-000000000011|"
                                          "00000000-0000-0000-0000-000000000000", ""]]}
        (out / "p0.kicad_pro").write_text(json.dumps(pro, indent=2))
    return post


@fixture("N14", "CLI_FAIL", {"REPORT_CORRUPT"})
def n14(d, p, w):
    """kicad-cli exits non-zero (truncated root schematic)"""
    def post(out):
        t = (out / "p0.kicad_sch").read_text()
        (out / "p0.kicad_sch").write_text(t[: len(t) // 2])
    return post


@fixture("N20b-1", "ANALOG_DRIVER", {"ERC_ERROR"})
def n20b1(d, p, w):
    """stub analog pin typed output"""
    part(d, "ui_branch", "XA1")[1]["sym"] = "FX_STUB_A_ANA"


@fixture("N20b-2", "ANALOG_DRIVER", {"ENDPOINT_EXTRA", "ERC_ERROR"})
def n20b2(d, p, w):
    """analog net with two output drivers"""
    part(d, "root", "R1")[0]["parts"].append({"ref": "U9", "sym": "FX_OPA", "value": "OPA",
                                             "pins": {1: "VSYS", 2: "GND", 3: "ID", 4: "AOUT"}})


@fixture("N13-3", "NATIVE_EXCLUSION")
def n133(d, p, w):
    """ERC rule downgraded below the KiCad default (pin_not_connected error -> warning)"""
    def post(out):
        pro = json.loads((out / "p0.kicad_pro").read_text())
        pro.setdefault("erc", {})["rule_severities"] = {"pin_not_connected": "warning"}
        (out / "p0.kicad_pro").write_text(json.dumps(pro, indent=2))
    return post


@fixture("N13-4", "NATIVE_EXCLUSION")
def n134(d, p, w):
    """DRC exclusion and a lowered DRC severity in the project file"""
    def post(out):
        pro = json.loads((out / "p0.kicad_pro").read_text())
        pro.setdefault("board", {})["design_settings"] = {
            "drc_exclusions": ["clearance|1|2|x|y"], "rule_severities": {"clearance": "warning"}}
        (out / "p0.kicad_pro").write_text(json.dumps(pro, indent=2))
    return post


@fixture("N13-5", "NATIVE_EXCLUSION")
def n135(d, p, w):
    """ERC pin_map weakened (an error cell set to OK)"""
    def post(out):
        ref = json.loads((TOOLS / "kicad_defaults" / "kicad-10.0.9.json").read_text())["erc_pin_map"]
        pm = copy.deepcopy(ref)
        i, j = next((i, j) for i, r in enumerate(pm) for j, v in enumerate(r) if v == 2)
        pm[i][j] = 0
        pro = json.loads((out / "p0.kicad_pro").read_text())
        pro.setdefault("erc", {})["pin_map"] = pm
        (out / "p0.kicad_pro").write_text(json.dumps(pro, indent=2))
    return post


@fixture("P0s", None, desc="stricter-only native overrides (lead ruling): a default-ignored ERC rule "
         "raised to warning, a warning rule raised to error, an unused pin-map cell raised, "
         "a DRC warning raised to error: must pass")
def p0s(d, p, w):
    def post(out):
        ref = json.loads((TOOLS / "kicad_defaults" / "kicad-10.0.9.json").read_text())
        erc = ref["erc_rule_severities"]
        ign = "four_way_junction" if erc.get("four_way_junction") == "ignore" else \
            next(k for k, v in erc.items() if v == "ignore")
        warn = "similar_labels" if erc.get("similar_labels") == "warning" else \
            next(k for k, v in erc.items() if v == "warning")
        drcw = next(k for k, v in ref["drc_rule_severities"].items() if v == "warning")
        pm = copy.deepcopy(ref["erc_pin_map"])
        oe = 10  # open_emitter: no fixture symbol uses it
        j = next(j for j, v in enumerate(pm[oe]) if v == 0)
        pm[oe][j] = 1
        pm[j][oe] = max(pm[j][oe], 1)
        pro = json.loads((out / "p0.kicad_pro").read_text())
        e = pro.setdefault("erc", {})
        e["rule_severities"] = {ign: "warning", warn: "error"}
        e["pin_map"] = pm
        pro.setdefault("board", {})["design_settings"] = {"rule_severities": {drcw: "error"}}
        (out / "p0.kicad_pro").write_text(json.dumps(pro, indent=2))
    return post


# ------------------------------------------------------- boundary additions
def drawn_b(d, p, rev="9r7"):
    """Stub B drawn by its owner in one commit with a revision bump: the
    placeholder becomes U94, the drawn sheet states owner/revision/sources,
    the manifest stub and U94's source entry move to the new revision."""
    s, _ = part(d, "energy_store", "XB1")
    s["parts"] = [{"ref": "U94", "sym": "FX_REG", "value": "REG",
                   "pins": {1: "VSYS", 2: "GND", 3: "V_BR"}}]
    # once drawn, the owner inventory names the source pin (REF:PIN)
    s["comments"] = ["Owner: #9", f"Owner_Rev: {rev}", "Sources: V_BR:U94:3"]
    p["stubs"]["B"].update(state="drawn", stub_rev=rev, sources={"V_BR": ["U94:3"]})
    vbr = next(n for n in p["nets"] if n["name"] == "V_BR")
    vbr["endpoints"].append("U94:3 VOUT")
    vbr["declared"] = [x for x in vbr["declared"] if not x.startswith("XB1:")]
    for src in vbr["expected_sources"]:
        if src["id"] == "U94":
            src.update({"state": "observed", "endpoint": "U94:3", "rev": rev})
    gnd = next(n for n in p["nets"] if n["name"] == "GND")
    gnd["declared"] = [x for x in gnd["declared"] if not x.startswith("XB1:")]
    # V_BR now has an observed driver: its PWR_FLAG goes, in sheet and manifest
    part(d, "root", "R1")[0]["flags"] = ["GND"]
    p["flags"]["pwr_flag"] = ["GND"]
    return s, vbr


def u94(vbr):
    return next(x for x in vbr["expected_sources"] if x["id"] == "U94")


@fixture("P1", None, desc="drawn transition with same-commit revision bump 9r6 -> 9r7 "
         "(sheet, manifest and source agree): must pass")
def p1(d, p, w):
    drawn_b(d, p)


@fixture("N35", "POWER_DECL", desc="drawn: observed U94 entry names the wrong owner")
def n35(d, p, w):
    _, vbr = drawn_b(d, p)
    u94(vbr)["owner"] = "#wrong"


@fixture("N36", "POWER_TRANSITION", desc="drawn: observed U94 entry keeps an obsolete revision")
def n36(d, p, w):
    _, vbr = drawn_b(d, p)
    u94(vbr)["rev"] = "obsolete"


@fixture("N37", "POWER_TRANSITION", desc="drawn: sheet Owner_Rev stale (9r6) while manifest bumped to 9r7")
def n37(d, p, w):
    s, _ = drawn_b(d, p)
    s["comments"][1] = "Owner_Rev: 9r6"


@fixture("N38", "POWER_DECL", desc="drawn: sheet Owner differs from the manifest stub owner")
def n38(d, p, w):
    s, _ = drawn_b(d, p)
    s["comments"][0] = "Owner: #8"


@fixture("N39", "POWER_DECL", desc="drawn: sheet source inventory omits U94")
def n39(d, p, w):
    s, _ = drawn_b(d, p)
    s["comments"][2] = "Sources: V_BR:U95"


@fixture("N40", "POWER_DECL", desc="drawn: observed stub-owned source placed off the owner's sheet")
def n40(d, p, w):
    s, _ = drawn_b(d, p)
    reg = s["parts"].pop()
    part(d, "root", "R1")[0]["parts"].append(reg)
    s["parts"] = [{"ref": "C94", "sym": "C", "value": "100n", "pins": {1: "VSYS", 2: "GND"}}]


@fixture("N41", "POWER_DECL", desc="placeholder Owner field differs from the manifest stub owner")
def n41(d, p, w):
    part(d, "energy_store", "XB1")[1]["fields"]["Owner"] = "#8"


@fixture("N42", "MANIFEST", desc="stub-owned source without owner/rev (both states must carry them)")
def n42(d, p, w):
    vbr = next(n for n in p["nets"] if n["name"] == "V_BR")
    del vbr["expected_sources"][0]["owner"]


# ------------------------------------------- source identity (round 3)
@fixture("N46", "SOURCE_ATTR", desc="drawn: U94 stays in the owner inventory but its source row has "
         "stub/owner/rev stripped (posing as a stable source)")
def n46(d, p, w):
    _, vbr = drawn_b(d, p)
    for k in ("stub", "owner", "rev"):
        u94(vbr).pop(k, None)


@fixture("N46-2", "SOURCE_ATTR", allowed=("POWER_DECL",),
         desc="drawn: stripped U94 row and its visible endpoint moved to the root sheet")
def n46_2(d, p, w):
    s, vbr = drawn_b(d, p)
    for k in ("stub", "owner", "rev"):
        u94(vbr).pop(k, None)
    reg = s["parts"].pop()
    part(d, "root", "R1")[0]["parts"].append(reg)
    s["parts"] = [{"ref": "C94", "sym": "C", "value": "100n", "pins": {1: "VSYS", 2: "GND"}}]


@fixture("N46-3", "SOURCE_ATTR", desc="drawn: U94 row keeps owner/rev but drops its stub")
def n46_3(d, p, w):
    _, vbr = drawn_b(d, p)
    u94(vbr).pop("stub")


@fixture("N47", "SOURCE_ENDPOINT", allowed=("ENDPOINT_MISMATCH", "ENDPOINT_EXTRA"),
         desc="drawn: a different component (U95) stands in for U94; the U94 row points at U95:3")
def n47(d, p, w):
    s, vbr = drawn_b(d, p)
    s["parts"][0]["ref"] = "U95"
    u94(vbr)["endpoint"] = "U95:3"


@fixture("N47-2", "SOURCE_ENDPOINT", desc="drawn: owner inventory declares U94:1, observed endpoint is U94:3")
def n47_2(d, p, w):
    s, _ = drawn_b(d, p)
    s["comments"][2] = "Sources: V_BR:U94:1"
    p["stubs"]["B"]["sources"] = {"V_BR": ["U94:1"]}


@fixture("N47-3", "SOURCE_ENDPOINT", desc="drawn: owner inventory names bare U94 (no pin) on sheet and manifest")
def n47_3(d, p, w):
    s, _ = drawn_b(d, p)
    s["comments"][2] = "Sources: V_BR:U94"
    p["stubs"]["B"]["sources"] = {"V_BR": ["U94"]}


# -------------------------------------- source identity (round 4 ruling)
def vbr_net(p):
    return next(n for n in p["nets"] if n["name"] == "V_BR")


@fixture("N48", "SOURCE_CLASS", desc="drawn: V_BR reclassified resistive, U94 row stripped and moved "
         "off the owner sheet (reviewer probe 1)")
def n48(d, p, w):
    s, vbr = drawn_b(d, p)
    for k in ("stub", "owner", "rev"):
        u94(vbr).pop(k, None)
    reg = s["parts"].pop()
    part(d, "root", "R1")[0]["parts"].append(reg)
    s["parts"] = [{"ref": "C94", "sym": "C", "value": "100n", "pins": {1: "VSYS", 2: "GND"}}]
    vbr["class"] = "resistive"


@fixture("N48-2", "SOURCE_CLASS", allowed=("ERC_ERROR",), desc="drawn: V_BR reclassified resistive, required source U94 absent "
         "(no part, no row) while the owner inventory still names V_BR:U94:3 (reviewer probe 2)")
def n48_2(d, p, w):
    s, vbr = drawn_b(d, p)
    s["parts"] = [{"ref": "C94", "sym": "C", "value": "100n", "pins": {1: "VSYS", 2: "GND"}}]
    vbr["endpoints"] = [e for e in vbr["endpoints"] if not e.startswith("U94:")]
    vbr["expected_sources"] = [x for x in vbr["expected_sources"] if x["id"] != "U94"]
    vbr["class"] = "resistive"


@fixture("N48-3", "SOURCE_CLASS", desc="placeholder: V_BR reclassified analog with expected_sources "
         "deleted while both stub inventories still name it")
def n48_3(d, p, w):
    vbr = vbr_net(p)
    vbr["class"] = "analog"
    del vbr["expected_sources"]


def dup_pin(d, p, order):
    s, _ = drawn_b(d, p)
    s["comments"][2] = "Sources: V_BR:" + ",".join(order)
    p["stubs"]["B"]["sources"] = {"V_BR": list(order)}


@fixture("N49", "SOURCE_ATTR", desc="drawn: inventory declares U94 twice with conflicting pins "
         "(U94:3 then U94:1)")
def n49(d, p, w):
    dup_pin(d, p, ["U94:3", "U94:1"])


@fixture("N49-2", "SOURCE_ATTR", desc="drawn: same conflict, reverse order (U94:1 then U94:3)")
def n49_2(d, p, w):
    dup_pin(d, p, ["U94:1", "U94:3"])


def dup_row(d, p, first):
    _, vbr = drawn_b(d, p)
    a = u94(vbr)
    b = dict(a, endpoint="U94:1")
    i = vbr["expected_sources"].index(a)
    vbr["expected_sources"][i:i + 1] = [a, b] if first == "U94:3" else [b, a]


@fixture("N50", "SOURCE_ATTR", desc="drawn: two expected_sources rows for U94 (endpoint U94:3 then U94:1)")
def n50(d, p, w):
    dup_row(d, p, "U94:3")


@fixture("N50-2", "SOURCE_ATTR", desc="drawn: two expected_sources rows for U94, reverse order")
def n50_2(d, p, w):
    dup_row(d, p, "U94:1")

@fixture("N47-4", "SOURCE_ENDPOINT", allowed=("POWER_OBSERVED",), desc="stable VSYS source row U1 aliased to endpoint C1:1")
def n47_4(d, p, w):
    vs = next(n for n in p["nets"] if n["name"] == "VSYS")
    vs["expected_sources"][0]["endpoint"] = "C1:1"

@fixture("N21", "PORT_UNDECLARED")
def n21(d, p, w):
    """stub pin on a wildcard (GND) net but missing from declared"""
    gnd = next(n for n in p["nets"] if n["name"] == "GND")
    gnd["declared"] = [x for x in gnd["declared"] if x != "XA1:2 GND"]


@fixture("N22", "POWER_DECL")
def n22(d, p, w):
    """manifest drops source U94 consistently but the owner's placeholder still lists it"""
    p["stubs"]["B"]["sources"] = {}
    vbr = next(n for n in p["nets"] if n["name"] == "V_BR")
    vbr["expected_sources"] = [s for s in vbr["expected_sources"] if s["id"] != "U94"]


@fixture("N23", "FLAG_SET", {"ERC_ERROR", "ERC_UNWAIVED"})
def n23(d, p, w):
    """duplicate PWR_FLAG on V_BR (second flag on the energy_store sheet)"""
    part(d, "energy_store", "XB1")[0]["flags"] = ["V_BR"]


@fixture("N24", "MANIFEST")
def n24(d, p, w):
    """unknown stub state in the manifest"""
    p["stubs"]["A"]["state"] = "half-drawn"


@fixture("N25", "DRIVER_COUNT", {"ENDPOINT_EXTRA", "ERC_ERROR", "ERC_UNWAIVED"})
def n25(d, p, w):
    """output driver added on the resistive ID node"""
    part(d, "root", "R1")[0]["parts"].append({"ref": "U9", "sym": "FX_OPA", "value": "OPA",
                                             "pins": {1: "VSYS", 2: "GND", 3: "AOUT", 4: "ID"}})


# ----------------------------------------------------------------- ERC report
def _rep(rep):
    return json.loads(rep.read_text())


def _put(rep, data):
    rep.write_text(json.dumps(data, indent=1))


@fixture("N15", "REPORT_CORRUPT", kind="erc_report")
def n15(rep: pathlib.Path):
    """ERC report truncated / not valid JSON"""
    t = rep.read_text()
    rep.write_text(t[: len(t) // 3])


@fixture("N15-2", "REPORT_INCOMPLETE", kind="erc_report")
def n152(rep):
    """ERC report with an empty sheets list"""
    d = _rep(rep)
    d["sheets"] = []
    _put(rep, d)


@fixture("N15-3", "REPORT_CORRUPT", kind="erc_report")
def n153(rep):
    """a sheet entry without its violations list"""
    d = _rep(rep)
    del d["sheets"][0]["violations"]
    _put(rep, d)


@fixture("N15-4", "REPORT_INCOMPLETE", kind="erc_report")
def n154(rep):
    """a hierarchy sheet missing from the report"""
    d = _rep(rep)
    d["sheets"] = d["sheets"][:-1]
    _put(rep, d)


@fixture("N15-5", "REPORT_CORRUPT", kind="erc_report")
def n155(rep):
    """report from a different KiCad version than the pinned image"""
    d = _rep(rep)
    d["kicad_version"] = "9.0.1"
    _put(rep, d)


@fixture("N15-6", "NATIVE_EXCLUSION", kind="erc_report")
def n156(rep):
    """report shows an extra ignored check (pin_not_connected)"""
    d = _rep(rep)
    d["ignored_checks"].append({"description": "x", "key": "pin_not_connected"})
    _put(rep, d)


# ----------------------------------------------------------- pipeline (gates.sh)
def _fake_boundary(behaviour):
    def fake(cmd, real):
        if any(str(c).endswith("boundary_check.py") for c in cmd):
            out = pathlib.Path(cmd[cmd.index("--json") + 1])
            if behaviour == "rc1_empty":
                out.write_text("[]\n")
                return 1, "fixture: boundary exits 1, reports nothing"
            if behaviour == "no_json":
                return 1, "fixture: boundary crashed before writing JSON"
        return real(cmd)
    return fake


@fixture("G1", "CHILD_FAIL", kind="pipe")
def g1(tmp):
    """boundary child exits 1 but reports []"""
    return _fake_boundary("rc1_empty"), None


@fixture("G2", "REPORT_CORRUPT", kind="pipe")
def g2(tmp):
    """boundary child writes no JSON"""
    return _fake_boundary("no_json"), None


@fixture("G3", "EXPORT_MISSING", kind="pipe")
def g3(tmp):
    """PDF export exits 0 but leaves no file"""
    def fake(cmd, real):
        if cmd[:4] == ["kicad-cli", "sch", "export", "pdf"]:
            return 0, "fixture: pdf export skipped"
        return real(cmd)
    return fake, None


@fixture("G4", "REPORT_CORRUPT", kind="pipe")
def g4(tmp):
    """stale passing boundary.json in a reused out dir; child then crashes"""
    def pre(out):
        out.mkdir(parents=True, exist_ok=True)
        (out / "boundary.json").write_text("[]\n")
    return _fake_boundary("no_json"), pre


# ----------------------------------------------------------------- BOM
def _raw_row(ref, **kw):
    r = {"Reference": ref, "Value": "10k", "Footprint": "thermostat:R_0402_1005Metric",
         "Manufacturer": "Yageo", "MPN": "RC0402FR-0710KL", "LCSC": "C25744", "JLC_Class": "basic",
         "Height_mm": "0.40", "Side": "top", "Mount": "SMT", "Ratings": "50 V 1/16 W",
         "Alternates": "none", "Hand_Class": "H1", "State": "verified", "DS_Rev": "2024-05",
         "Datasheet": "https://example.invalid/ds.pdf", "na_reason": "", "DNP": "", "EXCLUDE_FROM_BOM": "",
         "EXCLUDE_FROM_BOARD": ""}
    r.update(kw)
    return r


def _write_raw(path, rows, header=True):
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=bom_build.RAW_COLS)
        if header:
            w.writeheader()
        for r in rows:
            w.writerow(r)
    return path


# opts: complete=True simulates the finished fabrication schema
# (PENDING_SCHEMA emptied for this fixture only); prereq = failed gates;
# reason = text the summary header must contain
@fixture("B0", "FAB_CANDIDATE", kind="bom",
         desc="valid candidate: real MPNs, all verified, no stubs, --eligible, clean prerequisites, "
              "complete schema: the only way fab_candidate becomes true")
def b0(tmp):
    return [f"{_write_raw(tmp / 'm.csv', [_raw_row('R1'), _raw_row('R2')])}=main"], None, True, \
        {"complete": True}


@fixture("B3", None, kind="bom", desc="B0 census with the real (incomplete) fabrication schema: "
         "fab_candidate false, header says schema incomplete")
def b3(tmp):
    return [f"{_write_raw(tmp / 'm.csv', [_raw_row('R1'), _raw_row('R2')])}=main"], None, True, \
        {"reason": "fabrication schema incomplete"}


@fixture("B4", None, kind="bom", desc="DNP row with MPN n/a and an na_reason: accepted (DNP rule)")
def b4(tmp):
    rows = [_raw_row("R1"), _raw_row("R9", DNP="DNP", MPN="n/a", na_reason="optional strap, value set at bring-up")]
    return [f"{_write_raw(tmp / 'm.csv', rows)}=main"], None, False


@fixture("N43", "BOM_EVIDENCE", kind="bom",
         desc="fitted row State=verified with MPN n/a (even with an na_reason), otherwise a full candidate")
def n43(tmp):
    rows = [_raw_row("R1"), _raw_row("R2", MPN="n/a", na_reason="generic resistor")]
    return [f"{_write_raw(tmp / 'm.csv', rows)}=main"], None, True, {"complete": True}


@fixture("N43-2", "BOM_EVIDENCE", kind="bom", desc="fitted row State=verified with maker TBD")
def n432(tmp):
    rows = [_raw_row("R1"), _raw_row("R2", Manufacturer="TBD")]
    return [f"{_write_raw(tmp / 'm.csv', rows)}=main"], None, True, {"complete": True}


@fixture("N44", "BOM_NA", kind="bom", desc="n/a in a field without an na_reason")
def n44(tmp):
    rows = [_raw_row("R1"), _raw_row("R2", LCSC="n/a")]
    return [f"{_write_raw(tmp / 'm.csv', rows)}=main"], None, False


@fixture("N45", None, kind="bom", desc="complete-looking candidate (frozen, verified, complete schema) "
         "but a preceding gate failed: fab_candidate false, header names the gate")
def n45(tmp):
    return [f"{_write_raw(tmp / 'm.csv', [_raw_row('R1'), _raw_row('R2')])}=main"], None, True, \
        {"complete": True, "prereq": ["gates-main"], "reason": "prerequisite gate(s) failed: gates-main"}


@fixture("B1", None, kind="bom", desc="same census without --eligible: passes, fab_candidate false")
def b1(tmp):
    return [f"{_write_raw(tmp / 'm.csv', [_raw_row('R1'), _raw_row('R2')])}=main"], None, False


@fixture("B2", None, kind="bom", desc="--eligible but one provisional row: fab_candidate false")
def b2(tmp):
    rows = [_raw_row("R1"), _raw_row("R2", State="provisional")]
    return [f"{_write_raw(tmp / 'm.csv', rows)}=main"], None, True


@fixture("N16", "BOM_DUP", kind="bom")
def n16(tmp):
    """duplicate refdes across the BOMs (main and stub)"""
    stub = tmp / "stub.csv"
    with stub.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=bom_build.COLS)
        w.writeheader()
        w.writerow({"refdes": "R1", "board": "main", "population": "fitted", "manufacturer": "TBD",
                    "mpn": "TBD", "value": "TBD", "state": "provisional"})
    return [f"{_write_raw(tmp / 'm.csv', [_raw_row('R1')])}=main"], str(stub), False


@fixture("N26", "BOM_INPUT", kind="bom")
def n26(tmp):
    """schematic BOM input file missing"""
    return [f"{tmp / 'absent.csv'}=main"], None, True


@fixture("N27", "BOM_INPUT", kind="bom")
def n27(tmp):
    """header-only BOM (empty census)"""
    return [f"{_write_raw(tmp / 'm.csv', [])}=main"], None, True


@fixture("N28", "BOM_FIELD", kind="bom")
def n28(tmp):
    """fitted row with an empty MPN and ratings"""
    rows = [_raw_row("R1"), _raw_row("R2", MPN="", Ratings="")]
    return [f"{_write_raw(tmp / 'm.csv', rows)}=main"], None, True


@fixture("N29", "BOM_STUB", kind="bom")
def n29(tmp):
    """stub placeholder in the schematic BOM but no stub BOM given"""
    rows = [_raw_row("R1"), _raw_row("XA1", State="stub")]
    return [f"{_write_raw(tmp / 'm.csv', rows)}=main"], None, True


@fixture("N29-2", "BOM_INPUT", kind="bom")
def n292(tmp):
    """schematic BOM missing a required column (MPN)"""
    p = tmp / "m.csv"
    cols = [c for c in bom_build.RAW_COLS if c != "MPN"]
    with p.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerow(_raw_row("R1"))
    return [f"{p}=main"], None, True


# ----------------------------------------------------------------- library
@fixture("L0", None, kind="lib", desc="library baseline: fields, pads, provenance, pin tables, conventions")
def l0(lib: pathlib.Path):
    return None


@fixture("N17", "PADMAP", {"LANDPATTERN"}, kind="lib")
def n17(lib: pathlib.Path):
    """footprint pad/pin mismatch (pad 2 renumbered 3)"""
    sub_text(lib / "thermostat.pretty" / "FX_R0402.kicad_mod", '(pad "2"', '(pad "3"')


@fixture("N18-1", "MODEL_PATH", kind="lib")
def n181(lib: pathlib.Path):
    """3D path uses ${KICAD10_3DMODEL_DIR}"""
    sub_text(lib / "thermostat.pretty" / "FX_R0402.kicad_mod", "${KIPRJMOD}/../lib/3d/",
             "${KICAD10_3DMODEL_DIR}/Resistor_SMD.3dshapes/")


@fixture("N18-2", "MODEL_PATH", kind="lib")
def n182(lib: pathlib.Path):
    """3D model file missing (path does not resolve)"""
    (lib / "3d" / "FX_R0402.step").unlink()


@fixture("N30", "PROVENANCE", {"LANDPATTERN"}, kind="lib")
def n30(lib: pathlib.Path):
    """provenance.yaml deleted"""
    (lib / "provenance.yaml").unlink()


# LANDPATTERN (milestone 2): footprint vs the maker land_pattern record
@fixture("N51", "LANDPATTERN", kind="lib")
def n51(lib: pathlib.Path):
    """pad pitch changed in the footprint (SOT-23 pads 1/2 at +/-0.9 instead of 0.95)"""
    p = lib / "thermostat.pretty" / "FX_SOT23.kicad_mod"
    sub_text(p, "(at -0.95 1.1)", "(at -0.9 1.1)")
    sub_text(p, "(at 0.95 1.1)", "(at 0.9 1.1)")


@fixture("N51-2", "LANDPATTERN", kind="lib")
def n51_2(lib: pathlib.Path):
    """pad size changed in the footprint (0402 pad 2 widened 0.54 -> 0.6)"""
    p = lib / "thermostat.pretty" / "FX_R0402.kicad_mod"
    t = p.read_text()
    i = t.index('(pad "2"')
    j = t.index("(size 0.54 0.64)", i)
    p.write_text(t[:j] + "(size 0.6 0.64)" + t[j + len("(size 0.54 0.64)"):])


@fixture("N51-3", "LANDPATTERN", {"PADMAP"}, kind="lib")
def n51_3(lib: pathlib.Path):
    """footprint pad removed (SOT-23 pad 3)"""
    p = lib / "thermostat.pretty" / "FX_SOT23.kicad_mod"
    t = p.read_text()
    i = t.index('\t(pad "3"')
    j = t.index("\n", i) + 1
    p.write_text(t[:i] + t[j:])


@fixture("N51-4", "LANDPATTERN", kind="lib")
def n51_4(lib: pathlib.Path):
    """land_pattern record without the drawing revision"""
    p = lib / "provenance.yaml"
    st = yaml.safe_load(p.read_text())
    del st["footprints"]["FX_SOT23"]["land_pattern"]["rev"]
    p.write_text(yaml.safe_dump(st, sort_keys=False))


@fixture("N51-5", "LANDPATTERN", kind="lib")
def n51_5(lib: pathlib.Path):
    """footprint with no land_pattern record at all (required for product parts)"""
    p = lib / "provenance.yaml"
    st = yaml.safe_load(p.read_text())
    st["footprints"]["FX_R0402"] = {"source": "fixture", "licence": "fixture", "checked_by": "fixture"}
    p.write_text(yaml.safe_dump(st, sort_keys=False))


@fixture("N51-6", "LANDPATTERN", kind="lib")
def n51_6(lib: pathlib.Path):
    """pad renumbered in the record vs footprint (pins 1/2 swapped: wrong pin-1 orientation)"""
    sub_text(lib / "provenance.yaml", "{num: 1, at: [-0.95, 1.1]", "{num: 1, at: [0.95, 1.1]")
    sub_text(lib / "provenance.yaml", "{num: 2, at: [0.95, 1.1]", "{num: 2, at: [-0.95, 1.1]")


# LANDPATTERN layers / shape / rotation / mask / paste / provenance (2a-1 review F2)
def _fx_pad_line(lib, num, fp="FX_SOT23"):
    p = lib / "thermostat.pretty" / f"{fp}.kicad_mod"
    t = p.read_text()
    i = t.index(f'(pad "{num}"')
    return p, t, i, t.index("\n", i)


def _fx_edit_pad(lib, num, old, new, fp="FX_SOT23"):
    p, t, i, j = _fx_pad_line(lib, num, fp)
    line = t[i:j]
    if old not in line:
        raise RuntimeError(f"fixture anchor {old!r} not in pad {num} of {fp}")
    p.write_text(t[:i] + line.replace(old, new, 1) + t[j:])


@fixture("N52", "LANDPATTERN", kind="lib")
def n52(lib: pathlib.Path):
    """numbered pad 3 on F.Paste only (no copper): paste-only pad is not a land"""
    _fx_edit_pad(lib, 3, '(layers "F.Cu" "F.Mask" "F.Paste")', '(layers "F.Paste")')


@fixture("N52-2", "LANDPATTERN", kind="lib")
def n52_2(lib: pathlib.Path):
    """pad 3 rotated 45 deg"""
    _fx_edit_pad(lib, 3, "(at 0 -1.1)", "(at 0 -1.1 45)")


@fixture("N52-3", "LANDPATTERN", kind="lib")
def n52_3(lib: pathlib.Path):
    """pad 1 shape changed roundrect -> rect (same extent)"""
    _fx_edit_pad(lib, 1, "smd roundrect", "smd rect")


@fixture("N52-4", "LANDPATTERN", kind="lib")
def n52_4(lib: pathlib.Path):
    """pad 2 solder-mask opening widened (margin 0 -> 0.05): wrong aperture"""
    _fx_edit_pad(lib, 2, "(solder_mask_margin 0)", "(solder_mask_margin 0.05)")


@fixture("N52-5", "LANDPATTERN", kind="lib")
def n52_5(lib: pathlib.Path):
    """pad 1 mask margin removed (implicit board default)"""
    _fx_edit_pad(lib, 1, " (solder_mask_margin 0)", "")


@fixture("N52-6", "LANDPATTERN", kind="lib")
def n52_6(lib: pathlib.Path):
    """pad 2 paste aperture shrunk (paste margin 0 -> -0.05)"""
    _fx_edit_pad(lib, 2, "(solder_paste_margin 0)", "(solder_paste_margin -0.05)")


@fixture("N52-7", "LANDPATTERN", kind="lib")
def n52_7(lib: pathlib.Path):
    """land_pattern cites a document not in datasheets.yaml"""
    sub_text(lib / "provenance.yaml", "drawing: FX-SOT23\n      rev: A\n      document: fixture",
             "drawing: FX-SOT23\n      rev: A\n      document: no-such-doc")


@fixture("N52-8", "LANDPATTERN", kind="lib")
def n52_8(lib: pathlib.Path):
    """land_pattern page is not a page number (0)"""
    sub_text(lib / "provenance.yaml", "page: 1\n      corner_r: 0.15", "page: 0\n      corner_r: 0.15")


@fixture("N52-9", "LANDPATTERN", kind="lib")
def n52_9(lib: pathlib.Path):
    """paste withheld on pad 3 (record paste: hold, footprint has no F.Paste) with no PASTE hold record"""
    sub_text(lib / "provenance.yaml", "{num: 3, at: [0, -1.1], size: [0.6, 0.7]}",
             "{num: 3, at: [0, -1.1], size: [0.6, 0.7], paste: hold}")
    _fx_edit_pad(lib, 3, '(layers "F.Cu" "F.Mask" "F.Paste")', '(layers "F.Cu" "F.Mask")')
    _fx_edit_pad(lib, 3, " (solder_paste_margin 0)", "")


def _fx_hold(lib):
    sub_text(lib / "provenance.yaml", "{num: 3, at: [0, -1.1], size: [0.6, 0.7]}",
             "{num: 3, at: [0, -1.1], size: [0.6, 0.7], paste: hold}")
    _fx_edit_pad(lib, 3, '(layers "F.Cu" "F.Mask" "F.Paste")', '(layers "F.Cu" "F.Mask")')
    _fx_edit_pad(lib, 3, " (solder_paste_margin 0)", "")
    sub_text(lib / "provenance.yaml", "  FX_SOT23:\n    source: fixture\n",
             "  FX_SOT23:\n    source: fixture\n    holds: [{id: PASTE-X, what: fixture, owner: fixture, "
             "until: fixture}]\n")


@fixture("L1", None, kind="lib", desc="owned paste hold in a generated (not frozen) library passes")
def l1(lib: pathlib.Path):
    _fx_hold(lib)


@fixture("N52-10", "LIB_HOLD", kind="lib")
def n52_10(lib: pathlib.Path):
    """the same owned paste hold in a frozen library (open hold blocks freeze/fab)"""
    _fx_hold(lib)
    return {"frozen": True}


# PIN_NAME (2a-1 review F3): YAML coercion of pin names
@fixture("N53", "PIN_NAME", {"PIN_TABLE"}, kind="lib")
def n53(lib: pathlib.Path):
    """native symbol pin named True (what ON became under YAML 1.1)"""
    sym = lib / "thermostat.kicad_sym"
    t = sym.read_text()
    i = t.index('(symbol "FX_Q"')
    j = t.index('(name "G"', i)
    sym.write_text(t[:j] + '(name "True"' + t[j + len('(name "G"'):])


@fixture("N53-2", "SYMGEN_REJECT", kind="lib")
def n53_2(lib: pathlib.Path):
    """symgen refuses a non-string pin name (unquoted 1.5 -> float)"""
    y = lib / "symbols" / "fx.yaml"
    sub_text(y, "    - [1, G, input, L]", "    - [1, 1.5, input, L]")
    return {"symgen": True}


@fixture("L2", None, kind="lib", desc="strictyaml keeps ON/off/yes/No/y as strings; safe_load would not")
def l2(lib: pathlib.Path):
    sys.path.insert(0, str(TOOLS))
    import strictyaml
    txt = "[ON, off, yes, No, y, true, False, 08, 1.5]"
    got = strictyaml.load(txt)
    want = ["ON", "off", "yes", "No", "y", True, False]
    if got[:7] != want or not all(isinstance(v, str) for v in got[:5]):
        raise RuntimeError(f"strictyaml coerced {got}")
    if yaml.safe_load("[ON]") != [True]:
        raise RuntimeError("PyYAML safe_load no longer coerces ON: the fixture lost its meaning")


@fixture("L3", None, kind="native", desc="product native symbol TPS22918DBVR pin 3 is named ON; no bool/number pin names")
def l3(_):
    return None


@fixture("N31", "PIN_TABLE", kind="lib")
def n31(lib: pathlib.Path):
    """critical part's datasheet pin table disagrees with the symbol (G/S swapped)"""
    sub_text(lib / "provenance.yaml", '[["1", G, input], ["2", S, passive]',
             '[["1", S, passive], ["2", G, input]')


@fixture("N32", "CONVENTION", kind="lib")
def n32(lib: pathlib.Path):
    """diode symbol with K/A swapped (pin 1 = A): breaks pad 1 = cathode"""
    sym = lib / "thermostat.kicad_sym"
    t = sym.read_text()
    i = t.index('(symbol "FX_D"')
    j = t.index('(symbol "FX_Q"')
    blk = t[i:j].replace('(name "K"', '(name "@@"').replace('(name "A"', '(name "K"') \
        .replace('(name "@@"', '(name "A"')
    if blk == t[i:j]:
        raise RuntimeError("fixture anchor: FX_D pin names not found")
    sym.write_text(t[:i] + blk + t[j:])


# ----------------------------------------------------------------- generator
@fixture("N33", "LAYOUT_OVERLAP", kind="gen")
def n33(d):
    """two blocks placed at the same explicit position"""
    root = d["sheets"][0]
    parts = root.pop("parts")
    root["blocks"] = [{"name": "a", "at": [30, 40], "parts": parts[:3]},
                      {"name": "b", "at": [30, 40], "parts": parts[3:]}]


@fixture("N34", "LAYOUT_OVERFLOW", kind="gen")
def n34(d):
    """content larger than paper_max A4 (no silent paper upsizing)"""
    d["paper_max"] = "A4"
    d["sheets"][0]["parts"] += [{"ref": f"R{100 + i}", "sym": "R", "value": "1k",
                                 "pins": {1: "VSYS", 2: f"N{i}"}} for i in range(400)]


@fixture("G0", None, kind="gen", desc="P0 design generates within paper_max with no overlap")
def g0(d):
    return None


# ----------------------------------------------------------------- runner
def load_p0():
    return (yaml.safe_load((TESTS / "p0" / "design.yaml").read_text()),
            yaml.safe_load((TESTS / "p0" / "ports.yaml").read_text()),
            yaml.safe_load((TESTS / "p0" / "waivers.yaml").read_text()))


def gen_p0(d, p, w, tmp):
    src = tmp / "src"
    src.mkdir(exist_ok=True)
    d["lib"] = str((tmp / "fixture_lib" / "thermostat.kicad_sym").resolve())
    (src / "design.yaml").write_text(yaml.safe_dump(d, sort_keys=False))
    (src / "ports.yaml").write_text(yaml.safe_dump(p, sort_keys=False))
    (src / "waivers.yaml").write_text(yaml.safe_dump(w, sort_keys=False))
    proj = tmp / "proj"
    schgen.build(src / "design.yaml", proj)
    return src, proj


def run_sch(fx, tmp: pathlib.Path):
    d, p, w = load_p0()
    post = fx["fn"](d, p, w)
    src, proj = gen_p0(d, p, w, tmp)
    if post:
        post(proj)
    return gates.run(proj / "p0.kicad_sch", src / "ports.yaml", src / "waivers.yaml", tmp / "gates")


def run_erc_report(fx, tmp):
    base = run_sch({"fn": p0}, tmp)
    if base:
        return [{"code": "BASELINE_FAIL", "msg": str(base)}]
    rep = tmp / "gates" / "erc.json"
    fx["fn"](rep)
    return [{"code": c, "msg": m} for c, m in erc_gate.gate(rep, TESTS / "p0" / "waivers.yaml",
                                                            tmp / "proj" / "p0.kicad_sch", 0)]


def run_pipe(fx, tmp):
    """Full P0 pipeline with exports, gates.sh replaced by a faulty child."""
    fake, pre = fx["fn"](tmp)
    d, p, w = load_p0()
    src, proj = gen_p0(d, p, w, tmp)
    out = tmp / "gates"
    if pre:
        pre(out)
    real = gates.sh
    gates.sh = lambda cmd: fake(cmd, real)
    try:
        return gates.run(proj / "p0.kicad_sch", src / "ports.yaml", src / "waivers.yaml", out, True)
    finally:
        gates.sh = real


def run_bom(fx, tmp):
    spec = fx["fn"](tmp)
    raws, stub, eligible = spec[:3]
    opts = spec[3] if len(spec) > 3 else {}
    saved = list(bom_build.PENDING_SCHEMA)
    if opts.get("complete"):
        bom_build.PENDING_SCHEMA[:] = []
    try:
        f, summary = bom_build.build(raws, stub, tmp / "bom", eligible, opts.get("prereq", ()))
    finally:
        bom_build.PENDING_SCHEMA[:] = saved
    f = list(f)
    if opts.get("reason") and opts["reason"] not in summary.get("header", ""):
        f.append({"code": "REASON_MISSING", "msg": f"header {summary.get('header')!r} lacks {opts['reason']!r}"})
    if summary.get("fab_candidate"):
        # pseudo-code so the only positive case is asserted explicitly
        f.append({"code": "FAB_CANDIDATE", "msg": "summary fab_candidate=true"})
    return f


def run_lib(fx, tmp):
    """libfix copy -> symgen -> fixture mutation -> lib_check.  A fixture may
    return {"symgen": True} (mutated the YAML: re-run symgen, a refusal is
    SYMGEN_REJECT) or {"frozen": True} (check as a frozen library)."""
    root = tmp / "libfix"
    shutil.copytree(TESTS / "libfix", root)
    gen = lambda: subprocess.run([sys.executable, str(TOOLS / "symgen.py"), str(root / "lib")],  # noqa: E731
                                 capture_output=True, text=True)
    r = gen()
    if r.returncode:
        raise RuntimeError(f"baseline symgen failed: {r.stderr[-300:]}")
    opts = fx["fn"](root / "lib") or {}
    if opts.get("symgen"):
        r = gen()
        if r.returncode:
            return [{"code": "SYMGEN_REJECT", "msg": (r.stderr or r.stdout).strip()[-300:]}]
    return lib_check.check(root / "lib", [root / "proj"], True, require_lp=True,
                           frozen=bool(opts.get("frozen")))


def run_native(fx, tmp):
    """Independent assertions on the committed product symbol library (not
    via YAML): pin names read straight from thermostat.kicad_sym."""
    from kisexp import find, find_all, parse
    lib = TOOLS.parent / "lib" / "thermostat.kicad_sym"
    tree = parse(lib.read_text())
    out = []
    syms = {str(s[1]): s for s in find_all(tree, "symbol")}
    pins = lib_check.sym_pins(syms["TPS22918DBVR"]) if "TPS22918DBVR" in syms else {}
    if pins.get("3", ("",))[0] != "ON":
        out.append({"code": "PIN_NAME", "msg": f"TPS22918DBVR pin 3 = {pins.get('3')}, datasheet name ON"})
    for name, s in syms.items():
        if find(s, "power") is not None:
            continue
        tpl = lib_check.props(s).get("Sym_Template", "")
        if tpl in lib_check.TWO_PIN or tpl in ("conn", "tp"):
            continue
        for num, (nm, _t) in lib_check.sym_pins(s).items():
            if lib_check.PIN_NAME_BAD.match(nm):
                out.append({"code": "PIN_NAME", "msg": f"{name} pin {num}: {nm!r}"})
    return out


def run_gen(fx, tmp):
    d, p, w = load_p0()
    fx["fn"](d)
    try:
        gen_p0(d, p, w, tmp)
    except schgen.GenError as e:
        return [{"code": e.code, "msg": str(e)}]
    return []


RUNNERS = {"sch": run_sch, "erc_report": run_erc_report, "pipe": run_pipe, "bom": run_bom,
           "lib": run_lib, "gen": run_gen, "native": run_native}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory(prefix="elec-sch-fx-") as td:
        td = pathlib.Path(td)
        flib = td / "fixture_lib"
        shutil.copytree(TESTS / "fixture_lib", flib)
        subprocess.run([sys.executable, str(TOOLS / "symgen.py"), str(flib)], check=True,
                       capture_output=True)
        for fx in FIX:
            if a.only and fx["id"] not in a.only:
                continue
            tmp = td / re.sub(r"\W", "_", fx["id"])
            tmp.mkdir()
            if fx["kind"] in ("sch", "erc_report", "pipe", "gen"):
                shutil.copytree(flib, tmp / "fixture_lib")
            try:
                f = RUNNERS[fx["kind"]](fx, tmp)
            except Exception as e:  # a crash is a fixture failure, never a pass
                f = [{"code": "HARNESS_ERROR", "msg": f"{type(e).__name__}: {e}"}]
            codes = sorted({x["code"] for x in f})
            if fx["expect"] is None:
                ok = not f
            else:
                ok = fx["expect"] in codes and set(codes) <= fx["allowed"]
            results.append({"id": fx["id"], "kind": fx["kind"], "desc": fx["desc"],
                            "expect": fx["expect"] or "pass", "codes": codes, "ok": ok, "findings": f})
            print(f"{'PASS' if ok else 'FAIL'} {fx['id']:7} expect={fx['expect'] or 'pass':18} got={codes}")
            if not ok:
                for x in f[:6]:
                    print(f"      {x['code']}: {str(x.get('msg'))[:200]}")
    (out / "fixtures.json").write_text(json.dumps(results, indent=1) + "\n")
    lines = ["| Fixture | Kind | Description | Expected | Emitted codes | Result |",
             "|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} | {r['kind']} | {r['desc']} | `{r['expect']}` | "
                     f"{', '.join(f'`{c}`' for c in r['codes']) or '—'} | {'pass' if r['ok'] else '**FAIL**'} |")
    (out / "fixtures.md").write_text("\n".join(lines) + "\n")
    bad = [r["id"] for r in results if not r["ok"]]
    print(f"fixtures: {len(results) - len(bad)}/{len(results)} ok" + (f"; FAILED {bad}" if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()