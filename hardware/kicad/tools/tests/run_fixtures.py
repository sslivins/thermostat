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
import time

import yaml

TESTS = pathlib.Path(__file__).resolve().parent
TOOLS = TESTS.parent
sys.path.insert(0, str(TOOLS))
import bom_build  # noqa: E402
import erc_gate  # noqa: E402
import gates  # noqa: E402
import lib_check  # noqa: E402
import schgen  # noqa: E402
import shard  # noqa: E402  (tests/shard.py)

FIX = []


def fixture(fid, expect, allowed=(), kind="sch", desc="", reason=None):
    """reason: a substring that must appear in at least one finding with the
    expected code, so a fixture cannot pass on an unrelated finding."""
    def deco(fn):
        FIX.append({"id": fid, "expect": expect, "allowed": set(allowed) | ({expect} if expect else set()),
                    "kind": kind, "fn": fn, "desc": desc or (fn.__doc__ or "").strip(),
                    "reason": reason})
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
             "  FX_SOT23:\n    source: fixture\n    holds: [{id: PASTE-X, what: fixture, owner: hw-electronics, "
             "until: phase 2 layout}]\n")
    sub_text(lib / "holds.yaml", "holds: []",
             "holds:\n  - {id: PASTE-X, footprint: FX_SOT23, status: open, owner: hw-electronics, "
             "until: phase 2 layout}")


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


@fixture("N57", "SYMGEN_REJECT", kind="lib")
def n57(lib: pathlib.Path):
    """darray: only common_is flipped (K -> A), pins unchanged: symgen
    refuses the contradiction instead of drawing a reversed glyph"""
    sub_text(lib / "symbols" / "fx.yaml", "  common_is: K\n", "  common_is: A\n")
    return {"symgen": True}


@fixture("N57-2", "SYMGEN_REJECT", kind="lib")
def n57_2(lib: pathlib.Path):
    """darray: arms named with the same role as the common pin (K1/K2 on a K common)"""
    sub_text(lib / "symbols" / "fx.yaml", "  arms: [[1, A1], [2, A2]]", "  arms: [[1, K1], [2, K2]]")
    return {"symgen": True}


@fixture("N57-3", "SYMGEN_REJECT", kind="lib")
def n57_3(lib: pathlib.Path):
    """darray: common_is removed and the common pin given a non-role name"""
    y = lib / "symbols" / "fx.yaml"
    sub_text(y, "  common_is: K\n", "")
    sub_text(y, "  common: [3, K]", "  common: [3, COM]")
    return {"symgen": True}


def _mirror_triangles(lib, symname, only=None):
    """native edit (as in the GUI after freeze): rotate every closed
    triangle of symname (or only the one with index `only`) 180 deg about
    its own centre, reversing the glyph"""
    from kisexp import dumps, find, find_all, parse
    p = lib / "thermostat.kicad_sym"
    tree = parse(p.read_text())
    sym = next(s for s in find_all(tree, "symbol") if str(s[1]) == symname)
    hit = 0
    for u in find_all(sym, "symbol"):
        for pl in find_all(u, "polyline"):
            xys = find_all(find(pl, "pts") or [], "xy")
            if len(xys) == 4 and xys[0][1:] == xys[3][1:]:
                hit += 1
                if only is not None and hit - 1 != only:
                    continue
                for k in (1, 2):
                    vs = [float(x[k]) for x in xys]
                    c = (min(vs) + max(vs)) / 2
                    for x in xys:
                        x[k] = f"{2 * c - float(x[k]):.4f}"
    assert hit and (only is None or only < hit), f"{symname}: no triangle to mirror"
    p.write_text(dumps(tree) + "\n")


@fixture("N57-4", "POLARITY", kind="lib")
def n57_4(lib: pathlib.Path):
    """darray glyph reversed natively (pins and pin table untouched)"""
    _mirror_triangles(lib, "FX_DA")


@fixture("N57-5", "POLARITY", kind="lib")
def n57_5(lib: pathlib.Path):
    """two-pin diode glyph reversed natively; CONVENTION (pins only) cannot see it"""
    _mirror_triangles(lib, "FX_D")


@fixture("N57-6", "POLARITY", kind="lib")
def n57_6(lib: pathlib.Path):
    """darray: ONE arm reversed natively (mixed directions must not be skipped; be1286c F4)"""
    _mirror_triangles(lib, "FX_DA", only=1)


@fixture("N57-7", "POLARITY", kind="prodlib", reason="AZ23C12")
def n57_7(lib: pathlib.Path):
    """product AZ23C12 (common anode): only arm 1 reversed natively"""
    _mirror_triangles(lib, "AZ23C12", only=0)


@fixture("N57-8", "POLARITY", kind="prodlib", reason="BAT54C")
def n57_8(lib: pathlib.Path):
    """product BAT54C (common cathode): only arm 2 reversed natively"""
    _mirror_triangles(lib, "BAT54C", only=1)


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


@fixture("N32", "CONVENTION", allowed=("POLARITY",), kind="lib")
def n32(lib: pathlib.Path):
    """diode symbol with K/A swapped (pin 1 = A): breaks pad 1 = cathode"""
    sym = lib / "thermostat.kicad_sym"
    t = sym.read_text()
    i = t.index('(symbol "FX_D"')
    j = t.index('(symbol "FX_DA"')
    blk = t[i:j].replace('(name "K"', '(name "@@"').replace('(name "A"', '(name "K"') \
        .replace('(name "@@"', '(name "A"')
    if blk == t[i:j]:
        raise RuntimeError("fixture anchor: FX_D pin names not found")
    sym.write_text(t[:i] + blk + t[j:])


# --------------------------------------------- product library, non-regenerated
# (29c43d4 review F2) undeclared fab-layer artwork, keep-outs, page range, and
# the plotted-Gerber cross-check.  Mutations go straight into the committed
# .kicad_mod / provenance.yaml copy; fpgen is not re-run.
def _fp(lib, name):
    return lib / "thermostat.pretty" / f"{name}.kicad_mod"


def _add_art(lib, name, sexpr):
    p = _fp(lib, name)
    sub_text(p, "\t(embedded_fonts no)", f"\t{sexpr}\n\t(embedded_fonts no)")


def _line(layer, a=(-3.0, 0.0), b=(3.0, 0.0), w=0.2):
    return (f'(fp_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) '
            f'(stroke (width {w}) (type solid)) (layer "{layer}"))')


def _rec(lib, fp, key, old, new):
    """edit `key: old` inside footprint fp's provenance record"""
    p = lib / "provenance.yaml"
    t = p.read_text()
    i = t.index(f"\n  {fp}:\n")
    j = t.index(f"{key}: {old}", i)
    p.write_text(t[:j] + f"{key}: {new}" + t[j + len(f"{key}: {old}"):])


def _pad_block(t, num, layer=None, start=0):
    """(i, j) of the pad block `(pad "num" ...)` (multi-line, tab-indented);
    for unnumbered pads, the first one whose layers include `layer`"""
    i = start
    while True:
        i = t.index(f'\t(pad "{num}"', i)
        j = t.index("\n\t)\n", i) + 4
        if layer is None or f'"{layer}"' in t[i:j]:
            return i, j
        i = j


@fixture("P-L0", None, kind="prodlib", desc="baseline: committed product library, LANDPATTERN required, 0 findings")
def pl0(lib):
    return None


@fixture("N54", "LANDPATTERN", kind="prodlib", reason="undeclared artwork")
def n54(lib):
    """F.Cu line across the TPSI3050 (DWZ0008A) isolation barrier, pin 4 side to pin 5 side"""
    _add_art(lib, "TI_DWZ0008A", _line("F.Cu", (-5.0, 0.0), (5.0, 0.0)))


@fixture("N54-2", "LANDPATTERN", kind="prodlib", reason="undeclared artwork")
def n54_2(lib):
    """inner-layer (In1.Cu) line across the TPSI3050 barrier"""
    _add_art(lib, "TI_DWZ0008A", _line("In1.Cu", (-5.0, 0.0), (5.0, 0.0)))


@fixture("N54-3", "LANDPATTERN", kind="prodlib", reason="undeclared artwork")
def n54_3(lib):
    """F.Mask line on DSE0006A (an undeclared mask opening)"""
    _add_art(lib, "TI_DSE0006A", _line("F.Mask", (-0.3, 0.0), (0.3, 0.0), 0.1))


@fixture("N54-4", "LANDPATTERN", kind="prodlib", reason="F.Paste")
def n54_4(lib):
    """DDA0008B exposed-pad paste window drawn oval instead of the R0.05 roundrect"""
    p = _fp(lib, "TI_DDA0008B")
    t = p.read_text()
    i, j = _pad_block(t, "", "F.Paste")
    p.write_text(t[:i] + t[i:j].replace("smd roundrect", "smd oval").replace(
        "\t\t(roundrect_rratio 0.0185)\n", "") + t[j:])


@fixture("N54-5", "LANDPATTERN", kind="prodlib", reason="beyond")
def n54_5(lib):
    """land_pattern page 99999 (outside the document's page count)"""
    _rec(lib, "TI_DSE0006A", "page", "25", "99999")


@fixture("N54-6", "LANDPATTERN", kind="prodlib", reason="keep-out")
def n54_6(lib):
    """declared TPSI3050 isolation keep-out removed from the footprint"""
    p = _fp(lib, "TI_DWZ0008A")
    t = p.read_text()
    i = t.index("\t(zone")
    j = t.index("\t(embedded_fonts no)", i)
    p.write_text(t[:i] + t[j:])


@fixture("N54-7", "LANDPATTERN", kind="prodlib", reason="not a keep-out")
def n54_7(lib):
    """the TPSI3050 barrier zone turned into a copper zone (keepout block removed)"""
    p = _fp(lib, "TI_DWZ0008A")
    t = p.read_text()
    i = t.index("\t\t(keepout")
    j = t.index("\t\t)\n", i) + 4
    p.write_text(t[:i] + t[j:])


@fixture("N54-8", "LANDPATTERN", kind="prodlib", reason="undeclared artwork")
def n54_8(lib):
    """Edge.Cuts line inside a footprint"""
    _add_art(lib, "TI_DSE0006A", _line("Edge.Cuts", (-0.7, 0.9), (0.7, 0.9), 0.05))


@fixture("N54-9", "LANDPATTERN", kind="prodlib")
def n54_9(lib):
    """DWZ pad 1 also on B.Cu"""
    p = _fp(lib, "TI_DWZ0008A")
    t = p.read_text()
    i, j = _pad_block(t, "1")
    p.write_text(t[:i] + t[i:j].replace('(layers "F.Cu" "F.Mask" "F.Paste")',
                                        '(layers "F.Cu" "B.Cu" "F.Mask" "F.Paste")') + t[j:])


@fixture("N54-10", "LANDPATTERN", kind="prodlib", reason="corner radius")
def n54_10(lib):
    """DSE pad 1 corner radius reverted (rratio 0.2857 -> 0.1: copper r 0.035, not 0.1)"""
    p = _fp(lib, "TI_DSE0006A")
    t = p.read_text()
    i, j = _pad_block(t, "1")
    p.write_text(t[:i] + t[i:j].replace("(roundrect_rratio 0.2857)", "(roundrect_rratio 0.1)") + t[j:])


@fixture("N54-11", "LANDPATTERN", kind="prodlib", reason="not declared")
def n54_11(lib):
    """an extra keep-out zone the record does not declare"""
    p = _fp(lib, "TI_DWZ0008A")
    t = p.read_text()
    i = t.index("\t(zone")
    j = t.index("\t(embedded_fonts no)", i)
    z = t[i:j].replace("TPSI3050 isolation barrier", "rogue")
    p.write_text(t[:j] + z + t[j:])


@fixture("P-L1", None, kind="prodlib", desc="baseline plot: DWZ0008A, DDA0008B, DNH0008A, DSE0006A Gerbers match their records")
def pl1(lib):
    return {"plot": ["TI_DWZ0008A", "TI_DDA0008B", "TI_DNH0008A", "TI_DSE0006A"]}


@fixture("N55", "LP_PLOT", kind="prodlib")
def n55(lib):
    """plotted: F.Cu line across the TPSI3050 barrier appears in the Gerber"""
    _add_art(lib, "TI_DWZ0008A", _line("F.Cu", (-5.0, 0.0), (5.0, 0.0)))
    return {"plot": ["TI_DWZ0008A"]}


@fixture("N55-2", "LP_PLOT", kind="prodlib")
def n55_2(lib):
    """plotted: DDA0008B EP paste aperture oval instead of roundrect"""
    n54_4(lib)
    return {"plot": ["TI_DDA0008B"]}


# ------------------------------------------- batch 2b: npth, paste none, circle, row/array grids
TC = "TagConnect_TC2030-IDC-NL"
A121 = "Acconeer_A121_fcCSP50"
S31 = "Espressif_ESP32-S31-WROOM-1U"


def _npth_block(t, n=0):
    i = -1
    for _ in range(n + 1):
        i = t.index('\t(pad "" np_thru_hole', i + 1)
    return i, t.index("\n\t)\n", i) + 4


@fixture("P-L2", None, kind="prodlib", desc="baseline plot: S31-1U module, A121 ball array, TC2030 pads + NPTH drill file match their records")
def pl2(lib):
    return {"plot": [S31, A121, TC]}


@fixture("N58", "LANDPATTERN", kind="prodlib", reason="np_thru_hole")
def n58(lib):
    """TC2030 alignment hole given a copper ring (pad 1.5 over drill 0.991)"""
    p = _fp(lib, TC)
    t = p.read_text()
    i, j = _npth_block(t)
    p.write_text(t[:i] + t[i:j].replace("(size 0.991 0.991)", "(size 1.5 1.5)") + t[j:])


@fixture("N58-2", "LANDPATTERN", kind="prodlib", reason="thru_hole")
def n58_2(lib):
    """TC2030 alignment hole turned into a plated hole"""
    p = _fp(lib, TC)
    t = p.read_text()
    i, j = _npth_block(t)
    p.write_text(t[:i] + t[i:j].replace("np_thru_hole", "thru_hole") + t[j:])


@fixture("N58-3", "LANDPATTERN", kind="prodlib", reason="NPTH hole")
def n58_3(lib):
    """record NPTH diameter 0.991 -> 1.1 for one hole; footprint unchanged"""
    _rec(lib, TC, "npth", "0.991", "1.1")


@fixture("N58-4", "LP_PLOT", kind="prodlib", reason="NPTH")
def n58_4(lib):
    """plotted: TC2030 NPTH drilled 1.2 (pad and drill) against the record's 0.991"""
    p = _fp(lib, TC)
    t = p.read_text()
    i, j = _npth_block(t)
    p.write_text(t[:i] + t[i:j].replace("(size 0.991 0.991)", "(size 1.2 1.2)")
                 .replace("(drill 0.991)", "(drill 1.2)") + t[j:])
    return {"plot": [TC]}


_TC_NOTE = '{document: tc2030nl, page: 1, rev: "B (12/05/19)", note: "TC2030-IDC-NL-FP note 3: no solder paste on the contact pads"}'


@fixture("N58-5", "LANDPATTERN", kind="prodlib", reason="paste_note")
def n58_5(lib):
    """TC2030 paste none with the typed citation replaced by a blank string"""
    _rec(lib, TC, "paste_note", _TC_NOTE, '""')


@fixture("N58-10", "LANDPATTERN", kind="prodlib", reason="paste_note")
def n58_10(lib):
    """A121 stencil removed: paste land -> none with a bare paste_note: true (be1286c F2)"""
    _rec(lib, A121, "paste", "land", "none\n      paste_note: true")


@fixture("N58-11", "LANDPATTERN", kind="prodlib", reason="paste_note")
def n58_11(lib):
    """A121 paste none with a mapping that cites nothing ({note: ...} only)"""
    _rec(lib, A121, "paste", "land", 'none\n      paste_note: {note: "no paste"}')


@fixture("N58-12", "LANDPATTERN", kind="prodlib", reason="paste_note")
def n58_12(lib):
    """TC2030 paste_note blank revision"""
    _rec(lib, TC, "paste_note", _TC_NOTE, _TC_NOTE.replace('rev: "B (12/05/19)"', 'rev: " "'))


@fixture("N58-13", "LANDPATTERN", kind="prodlib", reason="paste_note document")
def n58_13(lib):
    """TC2030 paste_note cites a document not in datasheets.yaml"""
    _rec(lib, TC, "paste_note", _TC_NOTE, _TC_NOTE.replace("document: tc2030nl", "document: nosuchdoc"))


@fixture("N58-14", "LANDPATTERN", kind="prodlib", reason="paste_note page")
def n58_14(lib):
    """TC2030 paste_note page beyond the document's 3 pages"""
    _rec(lib, TC, "paste_note", _TC_NOTE, _TC_NOTE.replace("page: 1,", "page: 9,"))


@fixture("N58-15", "LANDPATTERN", kind="prodlib", reason="paste_note")
def n58_15(lib):
    """TC2030 paste_note page given as a string"""
    _rec(lib, TC, "paste_note", _TC_NOTE, _TC_NOTE.replace("page: 1,", 'page: "1",'))


# ----------------------------------------------------------------- recorded land deviation (LIB-DEV)
@fixture("P-L3", None, kind="prodlib", desc="baseline: ERJP08 IPC-7351B deviation with its owned hold; ST DPAK")
def p_l3(lib):
    return None


@fixture("N59", "LANDPATTERN", kind="prodlib", reason="no owned hold")
def n59(lib):
    """ERJP08 deviation kept, its LIB-DEV hold removed (the deviation would no longer block fab)"""
    _rec(lib, "Panasonic_ERJP08", "- {id", "LIB-DEV-ERJP08", "LIB-DEV-ERJP08-DONE")


@fixture("N59-2", "LANDPATTERN", kind="prodlib", reason="deviation must be")
def n59_2(lib):
    """ERJP08 deviation without its calculation"""
    _rec(lib, "Panasonic_ERJP08", "        calc", ">-", ">-\n        calcx: >-")


@fixture("N59-3", "LANDPATTERN", kind="prodlib", reason="deviation must be")
def n59_3(lib):
    """ERJP08 deviation id not in the LIB-DEV series (a deviation must be visibly flagged)"""
    _rec(lib, "Panasonic_ERJP08", "        id", "LIB-DEV-ERJP08", "IPC-ERJP08")


@fixture("N59-4", "LANDPATTERN", allowed=("PIN1_CUE",), kind="prodlib", reason="pad 1")
def n59_4(lib):
    """ST DPAK: K and G lead lands swapped in the footprint only (pin 1 at -y)"""
    p = lib / "thermostat.pretty" / "ST_DPAK.kicad_mod"
    t = p.read_text()
    a, b = '(pad "1" smd', '(pad "3" smd'
    assert a in t and b in t
    p.write_text(t.replace(a, "@@").replace(b, a).replace("@@", b))


# --------------------------------------- 31d91a0 review F1: paste_note binding
@fixture("N58-16", "LANDPATTERN", kind="prodlib", reason="not this footprint's land document")
def n58_16(lib):
    """the review probe: TC2030's complete, valid Tag-Connect citation copied into A121 with
    paste none (would delete all 50 A121 paste apertures)"""
    _rec(lib, A121, "paste", "land", f"none\n      paste_note: {_TC_NOTE}")


@fixture("N58-17", "LANDPATTERN", kind="prodlib", reason="paste_note revision")
def n58_17(lib):
    """TC2030 paste_note with a wrong but non-blank revision (C)"""
    _rec(lib, TC, "paste_note", _TC_NOTE, _TC_NOTE.replace('rev: "B (12/05/19)"', 'rev: "C (01/01/20)"'))


@fixture("N58-18", "LANDPATTERN", kind="prodlib", reason="not the revision registered")
def n58_18(lib):
    """TC2030 land rev and paste_note rev both changed to C: consistent, but not the revision of
    the hash-registered document"""
    _rec(lib, TC, "paste_note", _TC_NOTE, _TC_NOTE.replace('rev: "B (12/05/19)"', 'rev: "C (01/01/20)"'))
    _rec(lib, TC, "rev", '"B (12/05/19)"', '"C (01/01/20)"')


@fixture("N58-19", "LANDPATTERN", kind="prodlib", reason="no approved no-paste instruction")
def n58_19(lib):
    """A121 paste none with a self-consistent citation of its own document, page and revision:
    no approved no-paste instruction is registered for A121"""
    note = '{document: a121, page: 32, rev: "A121 datasheet v1.8 (2025-02-03)", note: "fixture"}'
    _rec(lib, A121, "paste", "land", f"none\n      paste_note: {note}")


@fixture("N58-20", "LANDPATTERN", kind="prodlib", reason="paste_note document tc2030nl has no valid page count")
def n58_20(lib):
    """datasheets.yaml tc2030nl page count removed: the citation's page cannot be range-checked"""
    sub_text(lib / "datasheets.yaml", "pages: 3, sha256: 46073f8d", "sha256: 46073f8d")


# ------------------------------- 31d91a0 review F2: deviation registry and holds
ERJ = "Panasonic_ERJP08"


def _drop_deviation(lib):
    """delete the ERJP08 deviation record and its LIB-DEV hold together"""
    p = lib / "provenance.yaml"
    t = p.read_text()
    i = t.index(f"\n  {ERJ}:\n")
    k = t.index("\n  ST_DPAK:\n", i)
    s = t[i:k]
    a, b = s.index("      deviation:\n"), s.index("      pads:\n")
    s = s[:a] + s[b:]
    a = s.index("    holds:\n")
    s = s[:a].rstrip("\n")
    p.write_text(t[:i] + s + t[k:])


def _registry(lib, fn):
    p = lib / "holds.yaml"
    d = yaml.safe_load(p.read_text())
    fn(d)
    p.write_text(yaml.safe_dump(d, sort_keys=False))


def _lp(lib, fp):
    import strictyaml
    return strictyaml.load((lib / "provenance.yaml").read_text())["footprints"][fp]["land_pattern"]


# fbb4b40 review 1 (lead ruling): a clear is authorised by a #10 comment
# fetched through the GitHub API.  Fixtures use recorded responses
# (tests/hold_api/<id>.json, real API responses trimmed to the fields
# lib_check reads); a valid clear substitutes the CLEAR-HOLD line into the
# body of a recorded response.
HOLD_API = TESTS / "hold_api"
CLEAR_ID = 990000001       # the synthesised authorising comment
RULING_ID = 7744469298     # real: the lead's hold ruling, no CLEAR-HOLD line
LEAD_CLEAR = {"issue": 10, "comment": CLEAR_ID}


def _recorded(cid):
    return json.loads((HOLD_API / f"{cid}.json").read_text())


def _clear_comment(hid, dig, login="sslivins", issue=10, cid=CLEAR_ID):
    c = _recorded(RULING_ID)
    c.update({"id": cid, "issue_url": f"https://api.github.com/repos/sslivins/thermostat/issues/{issue}",
              "body": f"lead clears the hold after review\n\nCLEAR-HOLD: {hid} land_sha256={dig}\n"})
    c["user"] = {"login": login}
    return c


def _clear(lib, cleared_by=LEAD_CLEAR, drop=True, note="fixture: lead cleared the deviation", comment=None):
    """the recorded clearing path (fbb4b40 review 1, lead ruling): the
    deviation and its hold leave provenance.yaml and the registry entry goes
    to status cleared with cleared_by (the authorising #10 comment) and the
    land digest.  cleared_by=None omits the key.  Returns the fixture
    options: the recorded comments the fetcher serves (default: a valid
    CLEAR-HOLD for LIB-DEV-ERJP08 at the current land)."""
    import fpgen
    if drop:
        _drop_deviation(lib)
    dig = fpgen.land_digest(_lp(lib, ERJ))

    def f(d):
        for e in d["holds"]:
            if e["id"] == "LIB-DEV-ERJP08":
                e["status"] = "cleared"
                if cleared_by is not None:
                    e["cleared_by"] = cleared_by
                e["land_sha256"] = dig
                e["note"] = note
    _registry(lib, f)
    return {"comments": {CLEAR_ID: comment if comment is not None else _clear_comment("LIB-DEV-ERJP08", dig),
                         RULING_ID: _recorded(RULING_ID)}}


def _erj_digest(lib):
    import fpgen
    return fpgen.land_digest(_lp(lib, ERJ))


@fixture("N63", "LANDPATTERN", kind="prodlib", reason="GitHub API lookup failed")
def n63(lib):
    """fbb4b40 review 1 probe: cleared_by a comment id that does not exist (the API 404s)"""
    return _clear(lib, cleared_by={"issue": 10, "comment": 1})


@fixture("N63-2", "LANDPATTERN", kind="prodlib", reason="is not in hold_authorisers.yaml")
def n63_2(lib):
    """a correct CLEAR-HOLD line on #10, by an author not on the allowlist"""
    o = _clear(lib)
    o["comments"][CLEAR_ID] = _clear_comment("LIB-DEV-ERJP08", _erj_digest(lib), login="not-the-lead")
    return o


@fixture("N63-3", "LANDPATTERN", kind="prodlib", reason="has no line 'CLEAR-HOLD: LIB-DEV-ERJP08")
def n63_3(lib):
    """the authorising comment clears another hold id (MM-HOLE) with the ERJP08 digest"""
    o = _clear(lib)
    o["comments"][CLEAR_ID] = _clear_comment("MM-HOLE", _erj_digest(lib))
    return o


@fixture("N63-4", "LANDPATTERN", kind="prodlib", reason="has no line 'CLEAR-HOLD: LIB-DEV-ERJP08")
def n63_4(lib):
    """the authorising comment names LIB-DEV-ERJP08 with a different land digest"""
    o = _clear(lib)
    o["comments"][CLEAR_ID] = _clear_comment("LIB-DEV-ERJP08", "0" * 64)
    return o


@fixture("N63-5", "LANDPATTERN", kind="prodlib", reason="holds are never deleted")
def n63_5(lib):
    """fbb4b40 review 1 probe: the J2 MM-HOLE deleted from BOTH provenance.yaml and holds.yaml"""
    p = lib / "provenance.yaml"
    t = p.read_text()
    i = t.index("\n  MillMax_0914-2_J2_1x09:\n")
    j = t.index("      - {id: MM-HOLE,", i)
    p.write_text(t[:j] + t[t.index("\n", j) + 1:])
    _registry(lib, lambda d: d.__setitem__("holds", [e for e in d["holds"] if not (
        e["id"] == "MM-HOLE" and e["footprint"] == "MillMax_0914-2_J2_1x09")]))


@fixture("N63-6", "LANDPATTERN", kind="prodlib", reason="holds are never deleted")
def n63_6(lib):
    """the ERJP08 deviation, its hold and its registry entry all deleted together"""
    _drop_deviation(lib)
    _registry(lib, lambda d: d.__setitem__("holds", [e for e in d["holds"] if e["id"] != "LIB-DEV-ERJP08"]))


@fixture("N63-7", "LANDPATTERN", kind="prodlib", reason="has no line 'CLEAR-HOLD")
def n63_7(lib):
    """fbb4b40 review 1 probe: cleared_by a real lead comment that does not clear it (the recorded
    hold ruling 7744469298, which keeps the holds open)"""
    return _clear(lib, cleared_by={"issue": 10, "comment": RULING_ID})


@fixture("N63-8", "LANDPATTERN", kind="prodlib", reason="is not on sslivins/thermostat#10")
def n63_8(lib):
    """a correct CLEAR-HOLD line by the lead, but the comment is on #8"""
    o = _clear(lib)
    o["comments"][CLEAR_ID] = _clear_comment("LIB-DEV-ERJP08", _erj_digest(lib), issue=8)
    return o


@fixture("N63-9", "LANDPATTERN", kind="prodlib", reason="GitHub API lookup failed")
def n63_9(lib):
    """the API is unreachable: the clear fails, never passes"""
    o = _clear(lib)
    o["fetch_error"] = True
    return o


@fixture("N63-10", "LANDPATTERN", kind="prodlib", reason="no hold baseline")
def n63_10(lib):
    """no baseline supplied (merge base unavailable): the registry check fails closed"""
    return {"baseline": None}


@fixture("N63-11", "LANDPATTERN", kind="prodlib", reason="holds are never deleted")
def n63_11(lib):
    """git baseline: a temporary repo whose origin/main has no registry; branch commit 1 registers
    MM-HOLE on J2 and branch commit 2 deletes it; git_hold_baseline must still report it"""
    import subprocess
    repo = lib.parent / "gitrepo"
    rl = repo / "hardware" / "kicad" / "lib"
    rl.mkdir(parents=True)
    hy = rl / "holds.yaml"
    full = (lib / "holds.yaml").read_text()

    def g(*a):
        subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)
    g("init", "-q", "-b", "main")
    g("config", "user.email", "fx@example.invalid")
    g("config", "user.name", "fixture")
    (repo / "README").write_text("main\n")
    g("add", "-A")
    g("commit", "-q", "-m", "main")
    g("update-ref", "refs/remotes/origin/main", "HEAD")
    g("checkout", "-q", "-b", "hw/x")
    hy.write_text(full)
    g("add", "-A")
    g("commit", "-q", "-m", "register")
    d = yaml.safe_load(full)
    d["holds"] = [e for e in d["holds"] if not (e["id"] == "MM-HOLE" and e["footprint"] == "MillMax_0914-2_J2_1x09")]
    hy.write_text(yaml.safe_dump(d, sort_keys=False))
    g("commit", "-q", "-am", "drop")
    bl, err = lib_check.git_hold_baseline(rl)
    if err or ["MM-HOLE", "MillMax_0914-2_J2_1x09"] not in [list(k) for k in bl["keys"]]:
        return {"findings": [{"code": "HARNESS_ERROR", "msg": f"branch-history baseline lost MM-HOLE: {err or bl}"}]}
    (lib / "holds.yaml").write_text(hy.read_text())
    p = lib / "provenance.yaml"
    t = p.read_text()
    i = t.index("\n  MillMax_0914-2_J2_1x09:\n")
    j = t.index("      - {id: MM-HOLE,", i)
    p.write_text(t[:j] + t[t.index("\n", j) + 1:])
    return {"baseline": bl["keys"]}


# 81af588 review 1: a doc id names files; it cannot leave the cache directory
@fixture("N73", "LANDPATTERN", kind="prodlib", reason="it is used as a file name")
def n73(lib):
    """a datasheets.yaml id that is a path ("../../evil") is a schema error"""
    p = lib / "datasheets.yaml"
    t = p.read_text()
    i = t.index("\n  tps3840: {")
    p.write_text(t[:i] + "\n  \"../../evil\": {url: \"https://example.invalid/a.pdf\", doc: \"R1\", pages: 1, "
                 "sha256: \"" + "0" * 64 + "\"}" + t[i:])


# 1cf360b review 2: one strict datasheets.yaml schema (tools/ds_schema.py)
@fixture("N69", "LANDPATTERN", kind="prodlib", reason="why must say")
def n69(lib):
    """#14 ruling (option b): an accepted extra text hash without a reason
    why the copies differ is a schema error"""
    p = lib / "datasheets.yaml"
    t = p.read_text()
    i = t.index("why: ", t.index("  tps3840: {"))
    j = t.index('"}]', i)
    p.write_text(t[:i] + 'why: "x' + t[j:])


@fixture("N69-2", "LANDPATTERN", kind="prodlib", reason="text_sha256_also")
def n69_2(lib):
    """text_sha256_also on a stable-bytes doc (no bytes_vary) is rejected"""
    p = lib / "datasheets.yaml"
    t = p.read_text()
    i = t.index("  sht4x: {")
    j = t.index("}\n", i)
    p.write_text(t[:j] + ', text_sha256_also: [{text_sha256: ' + "a" * 64
                 + ', why: "two copies differ", ruling: "#10 7752472985"}]' + t[j:])


@fixture("N67", "LANDPATTERN", kind="prodlib", reason="bytes_vary must be a YAML boolean")
def n67(lib):
    """review probe: tps3840 bytes_vary: true quoted as "true" (was accepted by lib_check and
    silently skipped by ds_text)"""
    p = lib / "datasheets.yaml"
    t = p.read_text()
    i = t.index("  tps3840: {")
    j = t.index("bytes_vary: true", i)
    p.write_text(t[:j] + 'bytes_vary: "true"' + t[j + len("bytes_vary: true"):])


@fixture("N67-2", "LANDPATTERN", kind="prodlib", reason="pages must be a positive integer")
def n67_2(lib):
    """a page count written as a string"""
    p = lib / "datasheets.yaml"
    t = p.read_text()
    i = t.index("  tps3840: {")
    j = t.index("pages: 51", i)
    p.write_text(t[:j] + 'pages: "51"' + t[j + len("pages: 51"):])


@fixture("N67-3", "LANDPATTERN", kind="prodlib", reason="only apply with bytes_vary: true")
def n67_3(lib):
    """a text hash on a byte-stable entry (bytes_vary absent): ambiguous binding"""
    p = lib / "datasheets.yaml"
    t = p.read_text()
    i = t.index("  vishay28950: {")
    j = t.index("}\n", i)
    p.write_text(t[:j] + ", text_sha256: " + "a" * 64 + t[j:])


# 1cf360b review 1 (lead ruling): the consignment policy (critical.yaml
# consigned:) is merge-base protected like the hold registry; a change needs
# an authorised 'POLICY-CHANGE: <MPN> <field>=<value>' #10 comment.
SQD = "SQD40P10-40L_GE3"


def _consigned(lib, fn):
    p = lib / "critical.yaml"
    d = yaml.safe_load(p.read_text())
    fn(d["consigned"])
    p.write_text(yaml.safe_dump(d, sort_keys=False))


def _policy_comment(line, login="sslivins", issue=10, cid=CLEAR_ID):
    c = _recorded(RULING_ID)
    c.update({"id": cid, "issue_url": f"https://api.github.com/repos/sslivins/thermostat/issues/{issue}",
              "body": f"lead changes the consignment policy\n\n{line}\n"})
    c["user"] = {"login": login}
    return c


def _lcsc_distributor(lib, comment=None):
    def f(g):
        g[SQD]["distributor"] = "LCSC"
        g[SQD]["changes"] = [{"issue": 10, "comment": CLEAR_ID}]
    _consigned(lib, f)
    return {"comments": {CLEAR_ID: comment if comment is not None
                         else _policy_comment(f"POLICY-CHANGE: {SQD} distributor=LCSC")}}


@fixture("N68", "CONSIGN_POLICY", kind="prodlib", reason="entries are never deleted")
def n68(lib):
    """review probe: the SQD40P10 governed entry deleted (with the symbol's Supply fields, the JLC
    row came out clean)"""
    _consigned(lib, lambda g: g.pop(SQD))


@fixture("N68-2", "CONSIGN_POLICY", kind="prodlib", reason="distributor 'LCSC' differs from the reference")
def n68_2(lib):
    """review probe: distributor changed to LCSC with no authorising comment"""
    _consigned(lib, lambda g: g[SQD].__setitem__("distributor", "LCSC"))


@fixture("N68-3", "CONSIGN_POLICY", kind="prodlib", reason="is not active or removed")
def n68_3(lib):
    """status quoted "true" (a string that reads like a boolean)"""
    sub_text(lib / "critical.yaml", "    status: active\n", '    status: "true"\n')


@fixture("N68-4", "CONSIGN_POLICY", kind="prodlib", reason="must be non-empty strings")
def n68_4(lib):
    """distributor written as a YAML boolean true"""
    p = lib / "critical.yaml"
    t = p.read_text()
    i = t.index("    distributor:", t.index(f"  {SQD}:"))
    p.write_text(t[:i] + "    distributor: true" + t[t.index("\n", i):])


@fixture("N68-5", "CONSIGN_POLICY", kind="prodlib", reason="is not in hold_authorisers.yaml")
def n68_5(lib):
    """the right POLICY-CHANGE line, by an author not on the allowlist"""
    return _lcsc_distributor(lib, _policy_comment(f"POLICY-CHANGE: {SQD} distributor=LCSC", login="not-the-lead"))


@fixture("N68-6", "CONSIGN_POLICY", kind="prodlib", reason="GitHub API lookup failed")
def n68_6(lib):
    """an authorised change, but the API is unreachable: fails"""
    o = _lcsc_distributor(lib)
    o["fetch_error"] = True
    return o


@fixture("N68-7", "CONSIGN_POLICY", kind="prodlib", reason="differs from the reference")
def n68_7(lib):
    """the comment authorises a different value (Mouser) than the one written (LCSC)"""
    return _lcsc_distributor(lib, _policy_comment(f"POLICY-CHANGE: {SQD} distributor=Mouser"))


@fixture("N68-8", "CONSIGN_POLICY", kind="prodlib", reason="is not on sslivins/thermostat#10")
def n68_8(lib):
    """an authorised line on another issue"""
    return _lcsc_distributor(lib, _policy_comment(f"POLICY-CHANGE: {SQD} distributor=LCSC", issue=8))


@fixture("N68-9", "CONSIGN_POLICY", kind="prodlib", reason="no policy baseline")
def n68_9(lib):
    """no policy baseline supplied (merge base unavailable): fails closed"""
    return {"policy_baseline": None}


@fixture("N68-10", "CONSIGN_POLICY", kind="prodlib", reason="entries are never deleted")
def n68_10(lib):
    """git baseline: origin/main has no consigned entry; branch commit 1 adds SQD40P10 and branch
    commit 2 deletes it; git_policy_baseline must still report it"""
    import subprocess
    repo = lib.parent / "gitrepo"
    rl = repo / "hardware" / "kicad" / "lib"
    rl.mkdir(parents=True)
    cy = rl / "critical.yaml"
    full = (lib / "critical.yaml").read_text()

    def g(*a):
        subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)
    g("init", "-q", "-b", "main")
    g("config", "user.email", "fx@example.invalid")
    g("config", "user.name", "fixture")
    (repo / "README").write_text("main\n")
    g("add", "-A")
    g("commit", "-q", "-m", "main")
    g("update-ref", "refs/remotes/origin/main", "HEAD")
    g("checkout", "-q", "-b", "hw/x")
    cy.write_text(full)
    g("add", "-A")
    g("commit", "-q", "-m", "add")
    d = yaml.safe_load(full)
    d["consigned"].pop(SQD)
    cy.write_text(yaml.safe_dump(d, sort_keys=False))
    g("commit", "-q", "-am", "drop")
    bl, err = lib_check.git_policy_baseline(rl)
    if err or SQD not in (bl or {}):
        return {"findings": [{"code": "HARNESS_ERROR", "msg": f"branch-history baseline lost {SQD}: {err or bl}"}]}
    (lib / "critical.yaml").write_text(cy.read_text())
    return {"policy_baseline": bl}


@fixture("P-L8", None, kind="prodlib")
def pl8(lib):
    """an authorised POLICY-CHANGE (distributor=LCSC by sslivins on #10, via the recorded API
    response): the change is accepted, 0 findings"""
    return _lcsc_distributor(lib)


@fixture("P-L9", None, kind="prodlib")
def pl9(lib):
    """an authorised removal: status removed with its POLICY-CHANGE line; the entry stays listed"""
    def f(g):
        g[SQD]["status"] = "removed"
        g[SQD]["changes"] = [{"issue": 10, "comment": CLEAR_ID}]
    _consigned(lib, f)
    return {"comments": {CLEAR_ID: _policy_comment(f"POLICY-CHANGE: {SQD} status=removed")}}


# ------------------------------------------- 738580e review 1: approvers come from the merge base
AUTH_ID = 990000002        # a synthesised AUTHORISER-CHANGE comment


def _add_approver(lib, who="mallory", cid=None):
    p = lib / "hold_authorisers.yaml"
    t = p.read_text().rstrip("\n") + f"\n  - {who}\n"
    if cid is not None:
        t += f"changes:\n  - {{issue: 10, comment: {cid}}}\n"
    p.write_text(t)


def _auth_comment(line, login="sslivins", issue=10, cid=AUTH_ID):
    c = _policy_comment(line, login=login, issue=issue, cid=cid)
    c["body"] = f"lead changes the approver list\n\n{line}\n"
    return c


@fixture("N70", "AUTHORISERS", {"CONSIGN_POLICY"}, kind="prodlib", reason="without an authorised 'AUTHORISER-CHANGE: add mallory'")
def n70(lib):
    """the PR adds itself (mallory) as an approver, then authorises its own POLICY-CHANGE:
    the head-side approver edit is ignored (and reported)"""
    _add_approver(lib)
    return _lcsc_distributor(lib, _policy_comment(f"POLICY-CHANGE: {SQD} distributor=LCSC", login="mallory"))


@fixture("N70-2", "CONSIGN_POLICY", {"AUTHORISERS"}, kind="prodlib", reason="is not in hold_authorisers.yaml")
def n70_2(lib):
    """same as N70: the policy change by the self-added approver is still unauthorised"""
    return n70(lib)


@fixture("N70-3", "LANDPATTERN", {"AUTHORISERS"}, kind="prodlib", reason="is not in hold_authorisers.yaml")
def n70_3(lib):
    """the PR adds mallory as an approver plus mallory's own AUTHORISER-CHANGE comment, then
    clears LIB-DEV-ERJP08 by a CLEAR-HOLD comment from mallory: the hold stays open"""
    _add_approver(lib, cid=AUTH_ID)
    o = _clear(lib)
    o["comments"][CLEAR_ID] = _clear_comment("LIB-DEV-ERJP08", _erj_digest(lib), login="mallory")
    o["comments"][AUTH_ID] = _auth_comment("AUTHORISER-CHANGE: add mallory", login="mallory")
    return o


@fixture("N70-4", "AUTHORISERS", {"LANDPATTERN"}, kind="prodlib", reason="is not a merge-base approver")
def n70_4(lib):
    """as N70-3: the AUTHORISER-CHANGE comment by mallory is itself rejected"""
    return n70_3(lib)


@fixture("N70-5", "AUTHORISERS", kind="prodlib", reason="no approver baseline")
def n70_5(lib):
    """no merge-base approver list supplied: fails closed"""
    return {"authoriser_baseline": None}


def _auth_repo(lib, base_has_file):
    """a temporary repo: origin/main with or without hold_authorisers.yaml
    (sslivins); branch commit 1 writes a candidate list naming mallory"""
    import subprocess
    repo = lib.parent / "authrepo"
    rl = repo / "hardware" / "kicad" / "lib"
    rl.mkdir(parents=True)

    def g(*a):
        subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)
    g("init", "-q", "-b", "main")
    g("config", "user.email", "fx@example.invalid")
    g("config", "user.name", "fixture")
    (repo / "README").write_text("main\n")
    if base_has_file:
        (rl / "hold_authorisers.yaml").write_text("schema: 1\nauthorisers:\n  - sslivins\n")
    g("add", "-A")
    g("commit", "-q", "-m", "main")
    g("update-ref", "refs/remotes/origin/main", "HEAD")
    g("checkout", "-q", "-b", "hw/x")
    (rl / "hold_authorisers.yaml").write_text("schema: 1\nauthorisers:\n  - mallory\n")
    g("add", "-A")
    g("commit", "-q", "-m", "candidate allowlist")
    return lib_check.git_authoriser_baseline(rl)


@fixture("N72", "AUTHORISERS", {"CONSIGN_POLICY"}, kind="prodlib", reason="no approver baseline")
def n72(lib):
    """ffc7e9c review 1: git baseline, origin/main WITHOUT hold_authorisers.yaml and the branch's
    first commit naming mallory: the candidate list is not a trust root, the baseline fails closed
    and mallory's POLICY-CHANGE is refused"""
    bl, err = _auth_repo(lib, False)
    if bl is not None or "absent at the merge base" not in (err or ""):
        return {"findings": [{"code": "HARNESS_ERROR", "msg": f"branch allowlist was trusted: {bl} / {err}"}]}
    o = _lcsc_distributor(lib, _policy_comment(f"POLICY-CHANGE: {SQD} distributor=LCSC", login="mallory"))
    o["authoriser_baseline"] = bl
    return o


@fixture("N72-2", "CONSIGN_POLICY", {"AUTHORISERS"}, kind="prodlib", reason="is not in hold_authorisers.yaml")
def n72_2(lib):
    """the same history with the file on origin/main (sslivins): the baseline is the merge base's
    list, not the branch's mallory list, so mallory's POLICY-CHANGE is still refused"""
    bl, err = _auth_repo(lib, True)
    if err or bl != ["sslivins"]:
        return {"findings": [{"code": "HARNESS_ERROR", "msg": f"baseline is not the merge base's list: {bl} / {err}"}]}
    o = _lcsc_distributor(lib, _policy_comment(f"POLICY-CHANGE: {SQD} distributor=LCSC", login="mallory"))
    o["authoriser_baseline"] = bl
    return o

@fixture("P-L11", None, kind="prodlib")
def pl11(lib):
    """an authorised approver change: sslivins (a merge-base approver) posts
    'AUTHORISER-CHANGE: add mallory' on #10; mallory's POLICY-CHANGE then counts: 0 findings"""
    _add_approver(lib, cid=AUTH_ID)
    o = _lcsc_distributor(lib, _policy_comment(f"POLICY-CHANGE: {SQD} distributor=LCSC", login="mallory"))
    o["comments"][AUTH_ID] = _auth_comment("AUTHORISER-CHANGE: add mallory")
    return o


# ------------------------------------------- 738580e review 3: keep-out rule areas under KiCad DRC
SHT = "Sensirion_SHT4x_DFN4"


@fixture("P-L10", None, kind="prodlib", desc="baseline keep-out DRC: SHT4x area flags a track on F/In1/In2/B.Cu; TPSI3050 barrier on all four; TC2030 on F.Cu only; the bare footprints trip nothing")
def pl10(lib):
    return {"plot": [SHT, "TI_DWZ0008A", TC]}


@fixture("N71", "LP_PLOT", kind="prodlib", reason="In1.Cu: a track across it is NOT flagged")
def n71(lib):
    """the SHT4x rule area narrowed to F.Cu in the footprint: DRC no longer flags inner layers"""
    sub_text(_fp(lib, SHT), '(layers "*.Cu")', '(layers "F.Cu")')
    return {"plot": [SHT]}


@fixture("N71-2", "LP_PLOT", kind="prodlib", reason="B.Cu: a track across it is NOT flagged")
def n71_2(lib):
    """the SHT4x rule area narrowed to F.Cu in the footprint: DRC no longer flags the back layer"""
    n71(lib)
    return {"plot": [SHT]}


@fixture("N59-5", "LANDPATTERN", kind="prodlib", reason="open deviation not recorded on the footprint")
def n59_5(lib):
    """the review probe: ERJP08 deviation AND its LIB-DEV hold deleted together, footprint unchanged"""
    _drop_deviation(lib)


@fixture("N59-6", "LANDPATTERN", kind="prodlib", reason="not registered as open")
def n59_6(lib):
    """ERJP08 deviation kept on the footprint but dropped from the independent registry"""
    _registry(lib, lambda d: d.__setitem__("holds", [e for e in d["holds"] if e["id"] != "LIB-DEV-ERJP08"]))


@fixture("N59-7", "LANDPATTERN", kind="prodlib", reason="entry must be")
def n59_7(lib):
    """2f0dbd5 review 1 probe: moved to cleared on a document assertion alone (Panasonic ERJP08
    p2 rating table), no cleared_by; IPC land unchanged"""
    return _clear(lib, cleared_by=None, note="erjp08 p2 confirms the land")


@fixture("N59-8", "LANDPATTERN", kind="prodlib", reason="cleared_by must be")
def n59_8(lib):
    """2f0dbd5 review 1 probe: cleared_by names a document (ST DS2118 p8 DPAK land), not a lead comment"""
    return _clear(lib, cleared_by={"issue": 10, "comment": "ts820 p8"})


@fixture("N59-13", "LANDPATTERN", kind="prodlib", reason="cleared_by must be")
def n59_13(lib):
    """cleared_by cites a comment on another issue (#8), not the task issue #10"""
    return _clear(lib, cleared_by={"issue": 8, "comment": 7741076488})


@fixture("N59-14", "LANDPATTERN", kind="prodlib", reason="cleared but the footprint still carries")
def n59_14(lib):
    """cleared with a valid lead comment, but the deviation and hold are still on the footprint"""
    return _clear(lib, drop=False)


@fixture("N59-15", "LANDPATTERN", kind="prodlib", reason="the land is now")
def n59_15(lib):
    """cleared by the lead, then the land changed (span 2.90 -> 3.00)"""
    o = _clear(lib)
    _rec(lib, ERJ, "span", "2.90", "3.00")
    return o


@fixture("N59-16", "LANDPATTERN", kind="prodlib", reason="open hold not on the footprint")
def n59_16(lib):
    """an ordinary fabrication hold (MM-HOLE on the J2 row) deleted from provenance.yaml while open"""
    p = lib / "provenance.yaml"
    t = p.read_text()
    i = t.index("\n  MillMax_0914-2_J2_1x09:\n")
    j = t.index("      - {id: MM-HOLE,", i)
    k = t.index("\n", j) + 1
    p.write_text(t[:j] + t[k:])


@fixture("N59-17", "LANDPATTERN", kind="prodlib", reason="not registered as open in holds.yaml")
def n59_17(lib):
    """a new hold on a footprint that the registry does not list"""
    p = lib / "provenance.yaml"
    t = p.read_text()
    i = t.index("\n  MillMax_0914-2_J2_1x09:\n")
    j = t.index("      - {id: J2-VIEW,", i)
    p.write_text(t[:j] + '      - {id: J2-NEW, what: fixture, owner: hw-electronics, until: "phase 2 layout"}\n' + t[j:])


@fixture("N59-18", "LANDPATTERN", kind="prodlib", reason="differ from the registry")
def n59_18(lib):
    """MM-HOLE on the J2 row moved to 'phase 2 layout' in provenance only (registry: fabrication readiness)"""
    p = lib / "provenance.yaml"
    t = p.read_text()
    i = t.index("\n  MillMax_0914-2_J2_1x09:\n")
    j = t.index("      - {id: MM-HOLE,", i)
    k = t.index("\n", j)
    p.write_text(t[:j] + t[j:k].replace('until: "fabrication readiness"', 'until: "phase 2 layout"') + t[k:])


@fixture("N59-9", "LANDPATTERN", kind="prodlib", reason="holds must be")
def n59_9(lib):
    """LIB-DEV hold owner given as the YAML boolean true"""
    _rec(lib, ERJ, "owner", "hw-electronics", "true")


@fixture("N59-10", "LANDPATTERN", kind="prodlib", reason="until")
def n59_10(lib):
    """LIB-DEV hold until 'someday' (not a named gate)"""
    _rec(lib, ERJ, "until", '"fabrication readiness"', '"someday"')


@fixture("N59-11", "LANDPATTERN", kind="prodlib", reason="deviation must be")
def n59_11(lib):
    """deviation, hold and registry id LIB-DEVICE (not LIB-DEV-<ID>)"""
    p = lib / "provenance.yaml"
    p.write_text(p.read_text().replace("LIB-DEV-ERJP08", "LIB-DEVICE"))
    p = lib / "holds.yaml"
    p.write_text(p.read_text().replace("LIB-DEV-ERJP08", "LIB-DEVICE"))


@fixture("N59-12", "LANDPATTERN", kind="prodlib", reason="deviated land changed")
def n59_12(lib):
    """the deviated land changed (pad centres 2.90 -> 3.00) under the open deviation"""
    _rec(lib, ERJ, "span", "2.90", "3.00")


@fixture("P-L4", None, kind="prodlib", desc="the clearing path: deviation and hold removed, registry entry status cleared, cleared_by a #10 comment by an authoriser carrying CLEAR-HOLD with the current land digest (recorded API response)")
def p_l4(lib):
    return _clear(lib)


# ------------------------------------------- 31d91a0 review F4: pin-1 cue
@fixture("N60", "PIN1_CUE", kind="prodlib", reason="ST_DPAK")
def n60(lib):
    """the 31d91a0 ST_DPAK cue: F.Fab chamfer mirrored back to the -x -y corner (pin 1 is at +x +y)"""
    p = _fp(lib, "ST_DPAK")
    t = p.read_text()
    pat = re.compile(r'\(start (\S+) (\S+)\)\n\t\t\(end (\S+) (\S+)\)(\n\t\t\(stroke\n[^)]*\)\n[^)]*\)\n\t\t\)\n'
                     r'\t\t\(layer "F\.Fab"\))')
    hits = [m for m in pat.finditer(t) if float(m[1]) != float(m[3]) and float(m[2]) != float(m[4])]
    assert hits, "no diagonal F.Fab chamfer in ST_DPAK"
    for m in reversed(hits):
        xs = [str(-float(v)) for v in m.groups()[:4]]
        t = t[:m.start()] + f"(start {xs[0]} {xs[1]})\n\t\t(end {xs[2]} {xs[3]}){m[5]}" + t[m.end():]
    p.write_text(t)


# ------------------------------------------- plated through-hole lands (THT)
MM = "MillMax_0914-2-15-20-77-14-11-0"


def _mm_sub(lib, old, new):
    p = _fp(lib, MM)
    t = p.read_text()
    assert old in t, old
    p.write_text(t.replace(old, new, 1))


@fixture("P-L5", None, kind="prodlib", desc="baseline plot: Mill-Max 0914-2 plated land: F/B copper and mask and the PTH drill file match the record")
def pl5(lib):
    return {"plot": [MM]}


@fixture("N61", "LANDPATTERN", kind="prodlib", reason="PTH")
def n61(lib):
    """0914-2 finished hole 0.85 -> 0.60 in the footprint only (smaller than the maker's .029 min)"""
    _mm_sub(lib, "(drill 0.85)", "(drill 0.6)")


@fixture("N61-2", "LP_PLOT", kind="prodlib", reason="PTH")
def n61_2(lib):
    """plotted: 0914-2 drilled 0.6 against the record's 0.85"""
    _mm_sub(lib, "(drill 0.85)", "(drill 0.6)")
    return {"plot": [MM]}


@fixture("N61-3", "LANDPATTERN", kind="prodlib", reason="thru_hole")
def n61_3(lib):
    """0914-2 plated pad on F.Cu only (no back copper or mask): not a representable plated land"""
    _mm_sub(lib, '(layers "*.Cu" "*.Mask")', '(layers "F.Cu" "F.Mask")')


@fixture("N61-4", "LANDPATTERN", kind="prodlib", reason="thru_hole")
def n61_4(lib):
    """0914-2 oval (slotted) drill"""
    _mm_sub(lib, "(drill 0.85)", "(drill oval 0.85 1.2)")


@fixture("N61-5", "LANDPATTERN", kind="prodlib", reason="attr")
def n61_5(lib):
    """0914-2 placement attribute smd (would go into the SMT placement file)"""
    _mm_sub(lib, "(attr through_hole)", "(attr smd)")


@fixture("N61-6", "LANDPATTERN", kind="prodlib", reason="paste")
def n61_6(lib):
    """record: a paste key on the plated land (THT is not stencil printed)"""
    _rec(lib, MM, "drill", "0.85}", "0.85, paste: land}")


@fixture("N61-7", "LANDPATTERN", kind="prodlib", reason="annular ring")
def n61_7(lib):
    """record: drill 1.5 in a 1.40 land (no annular ring)"""
    _rec(lib, MM, "drill", "0.85", "1.5")


@fixture("N61-8", "LANDPATTERN", kind="prodlib", reason="not in")
def n61_8(lib):
    """0914-2 copper ring 1.40 -> 1.10 in the footprint only"""
    _mm_sub(lib, "(size 1.4 1.4)", "(size 1.1 1.1)")


@fixture("N61-9", "LANDPATTERN", kind="prodlib", reason="attr None")
def n61_9(lib):
    """TC2030 (all-SMD) loses its placement attribute: it would drop out of the SMT placement file"""
    p = _fp(lib, TC)
    t = p.read_text()
    assert "\t(attr smd)\n" in t
    p.write_text(t.replace("\t(attr smd)\n", "", 1))


@fixture("N61-10", "LANDPATTERN", kind="prodlib", reason="more than one placement class")
def n61_10(lib):
    """2f0dbd5 review 2 probe: 0914-2 attr 'through_hole smd' (KiCad reads the last class)"""
    _mm_sub(lib, "(attr through_hole)", "(attr through_hole smd)")


@fixture("N61-11", "LP_PLOT", kind="prodlib", reason="placement file")
def n61_11(lib):
    """plotted: 0914-2 attr 'through_hole smd' lands it in the SMD-only placement file"""
    _mm_sub(lib, "(attr through_hole)", "(attr through_hole smd)")
    return {"plot": [MM]}


@fixture("N61-12", "LANDPATTERN", kind="prodlib", reason="allowlisted bare test pad")
def n61_12(lib):
    """2f0dbd5 review 2 probe: ST_DPAK attr 'exclude_from_pos_files' (a placed part out of the placement file)"""
    p = _fp(lib, "ST_DPAK")
    t = p.read_text()
    assert "\t(attr smd)\n" in t
    p.write_text(t.replace("\t(attr smd)\n", "\t(attr exclude_from_pos_files)\n", 1))


@fixture("N61-13", "LP_PLOT", kind="prodlib", reason="missing from")
def n61_13(lib):
    """plotted: ST_DPAK 'smd exclude_from_pos_files' drops out of the pick-and-place output"""
    p = _fp(lib, "ST_DPAK")
    t = p.read_text()
    p.write_text(t.replace("\t(attr smd)\n", "\t(attr smd exclude_from_pos_files)\n", 1))
    return {"plot": ["ST_DPAK"]}


@fixture("N61-14", "LANDPATTERN", kind="prodlib", reason="not allowed")
def n61_14(lib):
    """TC2030 attr 'smd board_only' (an unlisted token)"""
    p = _fp(lib, TC)
    t = p.read_text()
    p.write_text(t.replace("\t(attr smd)\n", "\t(attr smd board_only)\n", 1))


@fixture("N61-15", "LANDPATTERN", kind="prodlib", reason="keep_end_layers")
def n61_15(lib):
    """2f0dbd5 review 3 probe: 0914-2 'remove_unused_layers yes' + 'keep_end_layers yes' (In1/In2 lands gone)"""
    p = _fp(lib, MM)
    t = p.read_text()
    p.write_text(t.replace("(remove_unused_layers no)", "(remove_unused_layers yes)\n\t\t(keep_end_layers yes)"))


@fixture("N61-16", "LANDPATTERN", kind="prodlib", reason="In.Cu")
def n61_16(lib):
    """0914-2 'remove_unused_layers yes' alone: the inner lands the record declares are missing"""
    p = _fp(lib, MM)
    t = p.read_text()
    p.write_text(t.replace("(remove_unused_layers no)", "(remove_unused_layers yes)"))


@fixture("N61-17", "LP_PLOT", kind="prodlib", reason="In1.Cu: expected")
def n61_17(lib):
    """four-layer plot regression: 0914-2 with unused inner layers removed plots no In1.Cu/In2.Cu lands"""
    p = _fp(lib, MM)
    t = p.read_text()
    p.write_text(t.replace("(remove_unused_layers no)", "(remove_unused_layers yes)\n\t\t(keep_end_layers yes)"))
    return {"plot": [MM]}


@fixture("N61-18", "LANDPATTERN", kind="prodlib", reason="inner")
def n61_18(lib):
    """record: an 'inner' key on the plated land (only inner lands present is representable)"""
    _rec(lib, MM, "drill", "0.85}", "0.85, inner: none}")


@fixture("P-L6", None, kind="prodlib", desc="baseline plot: 0914-2 J2 nine-contact row, four-layer board: F/In1/In2/B copper, masks, PTH drills and the THT placement rows match")
def pl6(lib):
    return {"plot": ["MillMax_0914-2_J2_1x09", "ST_DPAK"]}


# ------------------------------- fbb4b40 review 2: one bare-pad exemption rule
PROBE = "TestPoint_Pad_Probe"


def _probe(layers='"F.Cu" "F.Mask"', size="1.5 1.5", attr="smd exclude_from_pos_files exclude_from_bom"):
    return (f'(footprint "{PROBE}"\n\t(version 20260206)\n\t(generator "fixture")\n\t(layer "F.Cu")\n'
            f'\t(property "Reference" "TP**"\n\t\t(at 0 -2 0)\n\t\t(layer "F.SilkS")\n\t)\n'
            f'\t(attr {attr})\n'
            f'\t(pad "1" smd circle\n\t\t(at 0 0)\n\t\t(size {size})\n\t\t(layers {layers})\n\t)\n)\n')


def _probe_static(text):
    from kisexp import parse
    return [{"code": "LANDPATTERN", "msg": m} for m in lib_check.placement_attr(PROBE, parse(text), True)]


def _probe_plot(text, tmp):
    """the pinned kicad-cli pos export (all and --smd-only) through
    lp_plot.placement, the same code path the product plot uses"""
    import lp_plot
    from kisexp import parse
    tmp.mkdir(parents=True, exist_ok=True)
    brd = tmp / f"{PROBE}.kicad_pcb"
    brd.write_text(lp_plot.board_text(text))
    f = []
    rep = lp_plot.placement(PROBE, brd, tmp, {"mount": "SMD"}, lambda m: f.append({"code": "LP_PLOT", "msg": m}),
                            parse(text))
    if not f and rep.get("all") is None:
        f.append({"code": "HARNESS_ERROR", "msg": f"no pos export ran: {rep}"})
    return f, rep


@fixture("N62", "LANDPATTERN", kind="prodlib", reason="no F.Mask opening")
def n62(lib):
    """fbb4b40 review 2 probe: allowlisted one-pad TestPoint_Pad with both exclusions but no mask opening"""
    return {"findings": _probe_static(_probe(layers='"F.Cu"'))}


@fixture("N62-2", "LP_PLOT", kind="prodlib", reason="missing from")
def n62_2(lib):
    """plotted: the same unmasked pad; not exempt, so its zero pos rows are a missing part"""
    f, _ = _probe_plot(_probe(layers='"F.Cu"'), lib.parent / "probe")
    return {"findings": f}


@fixture("N62-3", "LANDPATTERN", kind="prodlib", reason="no copper geometry")
def n62_3(lib):
    """allowlisted pad with zero size (no copper/mask geometry) and both exclusions"""
    return {"findings": _probe_static(_probe(size="0 0"))}


@fixture("N62-4", "LANDPATTERN", kind="prodlib", reason="paste")
def n62_4(lib):
    """allowlisted pad with a paste aperture and both exclusions"""
    return {"findings": _probe_static(_probe(layers='"F.Cu" "F.Paste" "F.Mask"'))}


def _closed(text, where="pad"):
    """e9a27b4 review 3: a 1.0 mm pad with F.Mask but a -0.50 mm local mask
    margin (aperture 0); on the pad, or inherited from the footprint"""
    if where == "pad":
        return text.replace("\t\t(layers", "\t\t(solder_mask_margin -0.5)\n\t\t(layers", 1)
    return text.replace("\t(attr", "\t(solder_mask_margin -0.5)\n\t(attr", 1)


@fixture("N62-5", "LANDPATTERN", kind="prodlib", reason="is closed")
def n62_5(lib):
    """e9a27b4 review 3: allowlisted 1.0 mm pad, F.Cu + F.Mask, pad solder_mask_margin -0.50 (closed aperture), both exclusions"""
    return {"findings": _probe_static(_closed(_probe(size="1.0 1.0")))}


@fixture("N62-6", "LANDPATTERN", kind="prodlib", reason="is closed")
def n62_6(lib):
    """the same closed aperture inherited from a footprint-level solder_mask_margin -0.50"""
    return {"findings": _probe_static(_closed(_probe(size="1.0 1.0"), "fp"))}


@fixture("N62-7", "LP_PLOT", kind="prodlib", reason="missing from")
def n62_7(lib):
    """plotted: the closed-aperture pad is not exempt, so its zero pos rows are a missing part (same predicate in both checks)"""
    f, _ = _probe_plot(_closed(_probe(size="1.0 1.0")), lib.parent / "probe")
    return {"findings": f}


# ------------------------------------------ e9a27b4 review 4: pin-1 land chamfer
STM = "ST_UFQFPN48_A0B9"


def _stm_pad1(lib, old, new):
    p = _fp(lib, STM)
    t = p.read_text()
    i = t.index('(pad "1" ')
    j = t.index("\n\t)\n", i)
    assert old in t[i:j], t[i:j]
    p.write_text(t[:i] + t[i:j].replace(old, new) + t[j:])


@fixture("N65", "LANDPATTERN", kind="prodlib", reason="F.Cu chamfer at (-3.375, -2.75) 0.55 x 0.3 r None per")
def n65(lib):
    """STM32 land 1 drawn without its pin-1 chamfer (plain rect) against the record's chamfer"""
    _stm_pad1(lib, "\t\t(chamfer_ratio 0.3333)\n\t\t(chamfer bottom_right)\n", "")


@fixture("N65-2", "LANDPATTERN", kind="prodlib", reason="F.Cu chamfer at (-3.375, -2.75) 0.55 x 0.3 r None per")
def n65_2(lib):
    """STM32 land 1 chamfer on the wrong corner (top_left)"""
    _stm_pad1(lib, "(chamfer bottom_right)", "(chamfer top_left)")


@fixture("N65-3", "LP_PLOT", kind="prodlib")
def n65_3(lib):
    """plotted: STM32 land 1 chamfer on the wrong corner reaches the copper, mask and paste Gerbers"""
    n65_2(lib)
    return {"plot": [STM]}


@fixture("N65-4", "LP_PLOT", kind="prodlib")
def n65_4(lib):
    """plotted: STM32 land 1 chamfer removed"""
    n65(lib)
    return {"plot": [STM]}


# ---------------------------------- ruling 7746880999: bytes_vary text-hash binding
_DS = "ref31: {url: \"https://www.ti.com/lit/ds/symlink/ref31.pdf\", doc: \"SBVS046E (Apr 2026)\""


@fixture("N66", "LANDPATTERN", kind="prodlib", reason="needs text_sha256")
def n66(lib):
    """a bytes_vary datasheet with its text hash removed (nothing binds the copy we read)"""
    p = lib / "datasheets.yaml"
    t = p.read_text()
    i = t.index(_DS)
    j = t.index("\n", i)
    line = re.sub(r", text_sha256: [0-9a-f]{64}", "", t[i:j])
    assert line != t[i:j]
    p.write_text(t[:i] + line + t[j:])


@fixture("N66-2", "LANDPATTERN", kind="prodlib", reason="needs rev equal")
def n66_2(lib):
    """a bytes_vary datasheet whose rev letter disagrees with its printed revision"""
    sub_text(lib / "datasheets.yaml", 'rev: "SBVS046E (Apr 2026)"', 'rev: "SBVS046D (Apr 2026)"')


@fixture("N66-3", "LANDPATTERN", kind="prodlib", reason="text_tool must be")
def n66_3(lib):
    """the pinned text tool removed: text hashes are not reproducible"""
    sub_text(lib / "datasheets.yaml", 'text_tool: "pdftotext 25.03.0"\n', "")


@fixture("P-L7", None, kind="prodlib", desc="fbb4b40 review 2: a valid bare test pad (F.Cu + F.Mask, no paste) with both exclusions passes the static rule, and the pinned pos export's zero rows (all and SMD-only) are the valid result")
def pl7(lib):
    text = _probe()
    f = _probe_static(text)
    g, rep = _probe_plot(text, lib.parent / "probe")
    if not g and (rep.get("all"), rep.get("smd_only"), rep.get("exempt_zero_rows")) != (0, 0, True):
        g.append({"code": "HARNESS_ERROR", "msg": f"expected zero rows under the exemption, got {rep}"})
    return {"findings": f + g}

@fixture("N58-6", "LANDPATTERN", kind="prodlib", reason="unequal")
def n58_6(lib):
    """A121 ball land drawn as a 0.3 x 0.35 'circle'"""
    p = _fp(lib, A121)
    t = p.read_text()
    i, j = _pad_block(t, "A2")
    p.write_text(t[:i] + t[i:j].replace("(size 0.3 0.3)", "(size 0.3 0.35)") + t[j:])


@fixture("N58-7", "LANDPATTERN", kind="prodlib", reason="outside rows")
def n58_7(lib):
    """A121 record lists ball A11 on a 10-column array"""
    _rec(lib, A121, "pins", "[A2,", "[A11,")


@fixture("N58-8", "LANDPATTERN", kind="prodlib", reason="row grid needs pins")
def n58_8(lib):
    """S31 left pad row n 14 with 14 pin numbers -> n 13 (pins length mismatch)"""
    _rec(lib, S31, "n", "14", "13")


@fixture("N58-9", "LANDPATTERN", kind="prodlib")
def n58_9(lib):
    """A121 ball A2 moved 0.1 mm off its grid position in the footprint"""
    p = _fp(lib, A121)
    t = p.read_text()
    i, j = _pad_block(t, "A2")
    k = t.index("(at ", i)
    e = t.index(")", k)
    x, y = t[k + 4:e].split()[:2]
    p.write_text(t[:k] + f"(at {float(x) + 0.1:g} {y})" + t[e + 1:])


# ------------------------------------------- critical list / pin tables (F3)
@fixture("N56", "PIN_TABLE", {"PADMAP"}, kind="lib", reason="more than once")
def n56(lib):
    """native symbol FX_Q has pin number 2 twice (pin 3 renumbered 2)"""
    sym = lib / "thermostat.kicad_sym"
    t = sym.read_text()
    i = t.index('(symbol "FX_Q"')
    j = t.index('(number "3"', i)
    sym.write_text(t[:j] + '(number "2"' + t[j + len('(number "3"'):])


@fixture("N56-2", "PIN_TABLE", kind="lib", reason="pin_table has pin number")
def n56_2(lib):
    """FX_Q datasheet pin_table lists pin 1 twice (conflicting names G/S)"""
    sub_text(lib / "provenance.yaml", '["2", S, passive]', '["1", S, passive]')


@fixture("N56-3", "PIN_TABLE", kind="lib", reason="critical flag False")
def n56_3(lib):
    """per-symbol critical flag removed from FX_Q (critical.yaml still lists it)"""
    sub_text(lib / "provenance.yaml", "    critical: true\n", "")


@fixture("N56-4", "PIN_TABLE", kind="lib", reason="critical flag False")
def n56_4(lib):
    """critical flag AND pin_table removed from FX_Q: the list still demands the table"""
    sub_text(lib / "provenance.yaml", "    critical: true\n", "")
    sub_text(lib / "provenance.yaml", '    pin_table: [["1", G, input], ["2", S, passive], ["3", D, passive]]\n', "")


@fixture("N56-5", "PIN_TABLE", kind="lib", reason="not in the library")
def n56_5(lib):
    """critical.yaml lists a symbol that is not drawn (and not pending)"""
    sub_text(lib / "critical.yaml", "critical: [FX_Q, FX_DA]", "critical: [FX_Q, FX_DA, FX_ABSENT]")


@fixture("N56-6", "PIN_TABLE", kind="lib", reason="frozen library")
def n56_6(lib):
    """a pending critical part in a frozen library"""
    sub_text(lib / "critical.yaml", "pending: []", 'pending: [{name: FX_LATER, why: "fixture"}]')
    return {"frozen": True}


@fixture("L4", None, kind="lib", desc="a pending critical part in a generated (not frozen) library passes")
def l4(lib):
    sub_text(lib / "critical.yaml", "pending: []", 'pending: [{name: FX_LATER, why: "fixture"}]')


@fixture("N56-7", "PIN_TABLE", kind="lib", reason="critical.yaml missing")
def n56_7(lib):
    """critical.yaml deleted"""
    (lib / "critical.yaml").unlink()


@fixture("N56-8", "PIN_TABLE", kind="lib", reason="drawn but still pending")
def n56_8(lib):
    """FX_Q drawn and listed but also still pending"""
    sub_text(lib / "critical.yaml", "pending: []", 'pending: [{name: FX_Q, why: "fixture"}]')


@fixture("N56-9", "PIN_TABLE", kind="lib", reason="critical flag True")
def n56_9(lib):
    """FX_D flagged critical but not on the independent list"""
    sub_text(lib / "provenance.yaml", "  FX_D: {source: fixture, licence: fixture, checked_by: fixture}",
             "  FX_D: {source: fixture, licence: fixture, checked_by: fixture, critical: true}")

# ------------------------------------------------ jlc_fetch (29c43d4 review F4)
# A failed query is never an empty list.  The opener is injected; no network.
def _jlc():
    sys.path.insert(0, str(TOOLS.parent.parent / "bom" / "tools"))
    import jlc_fetch
    return jlc_fetch


class _Resp:
    def __init__(self, status, body):
        self.status, self._b = status, body if isinstance(body, bytes) else json.dumps(body).encode()

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _opener(status=200, body=None, exc=None):
    def op(req, timeout=None):
        if exc is not None:
            raise exc
        return _Resp(status, body)
    return op


_ROW = {"componentModelEn": "FX123", "componentCode": "C1", "componentBrandEn": "Fixture",
        "componentLibraryType": "base", "stockCount": 5, "componentPrices": [], "lcscGoodsUrl": ""}
_ENV = lambda rows: {"code": 200, "success": True,  # noqa: E731
                     "data": {"componentPageInfo": {"list": rows, "total": len(rows or [])}}}
_RAW = lambda cpi: {"code": 200, "success": True, "data": {"componentPageInfo": cpi}}  # noqa: E731
_other = lambda i: dict(_ROW, componentModelEn=f"FX123-{i}", componentCode=f"C9{i:03d}")  # noqa: E731


def _pager(*pages, total=26):
    """opener serving page n of the request body's currentPage, with a
    total (default 26: one full page of 25 plus one row)"""
    tot = total

    def op(req, timeout=None):
        n = json.loads(req.data)["currentPage"]
        rows = pages[n - 1] if n <= len(pages) else []
        return _Resp(200, {"code": 200, "success": True,
                           "data": {"componentPageInfo": {"list": rows, "total": tot}}})
    return op


def _moving(n_moves):
    """a live search that grows from 26 to 51 hits after page 1 of the
    first n_moves reads; each read that sees the move restarts.  Once
    stable, the exact row is on page 3 of 51."""
    st = {"reads": 0}

    def op(req, timeout=None):
        n = json.loads(req.data)["currentPage"]
        if n == 1:
            st["reads"] += 1
        moving = st["reads"] <= n_moves
        if moving:
            tot = 26 if n == 1 else 51
            rows = [_other(i) for i in range(25)] if n == 1 else [_other(25 + i) for i in range(25)]
        else:
            tot = 51
            rows = ([_other(i) for i in range(25)] if n == 1 else
                    [_other(25 + i) for i in range(25)] if n == 2 else [_ROW])
        return _Resp(200, {"code": 200, "success": True,
                           "data": {"componentPageInfo": {"list": rows, "total": tot}}})
    return op


def _raw_page2(body):
    """page 1 valid (25 rows, total 26); page 2 returns body verbatim"""
    def op(req, timeout=None):
        if json.loads(req.data)["currentPage"] == 1:
            return _Resp(200, {"code": 200, "success": True,
                               "data": {"componentPageInfo": {"list": [_other(i) for i in range(25)], "total": 26}}})
        return _Resp(200, body)
    return op


def _fetch_expect(op, want):
    """want: 'error' | 'empty' | 'rows'"""
    m = _jlc()
    m.PAGE_WAIT = m.RETRY_WAIT = 0  # fixtures do not sleep
    got = m.fetch_one("FX123", op)
    kind = ("error" if isinstance(got, dict) and set(got) == {"error"} and got["error"]
            else "empty" if got == [] else "rows" if isinstance(got, list) and got else f"other {got!r}")
    return [] if kind == want else [{"code": "FETCH_CLASS", "msg": f"expected {want}, got {kind}: {got!r}"}]


def _http_err(code, reason):
    import urllib.error
    return urllib.error.HTTPError("https://jlcpcb.com/x", code, reason, {}, None)


FETCH_CASES = [
    ("F0", "valid envelope with an exact row", _opener(body=_ENV([_ROW])), "rows"),
    ("F0-2", "valid envelope, no rows (list [])", _opener(body=_ENV([])), "empty"),
    ("F0-3", "valid envelope, list null (zero hits)", _opener(body=_ENV(None)), "empty"),
    ("F0-4", "valid envelope, rows only for other MPNs", _opener(body=_ENV([dict(_ROW, componentModelEn="FX1234")])), "empty"),
    ("F1", "HTTP 429 rate limit", _opener(exc=_http_err(429, "Too Many Requests")), "error"),
    ("F1-2", "HTTP 403", _opener(exc=_http_err(403, "Forbidden")), "error"),
    ("F1-3", "timeout", _opener(exc=TimeoutError("timed out")), "error"),
    ("F1-4", "URLError (DNS)", _opener(exc=__import__("urllib.error").error.URLError("no host")), "error"),
    ("F1-5", "HTTP 200 with an HTML body (captcha)", _opener(body=b"<html>captcha</html>"), "error"),
    ("F1-6", "JSON without data.componentPageInfo", _opener(body={"code": 200, "data": None}), "error"),
    ("F1-7", "envelope code 429", _opener(body={"code": 429, "message": "busy", "data": None}), "error"),
    ("F1-8", "envelope success false", _opener(body={"code": 200, "success": False, "data": {"componentPageInfo": {"list": []}}}), "error"),
    ("F1-9", "status 204 from the opener", _opener(status=204, body=_ENV([])), "error"),
    ("F1-10", "row stockCount is a string", _opener(body=_ENV([dict(_ROW, stockCount="5")])), "error"),
    # keyword search is paged: the exact row may be on page 2+ (SMBJ45CA, Bourns)
    ("F2", "exact row only on page 2 of 2", _pager([_other(i) for i in range(25)], [_ROW]), "rows"),
    ("F2-2", "full first page without a total", _opener(body=_RAW({"list": [_other(i) for i in range(25)]})), "error"),
    ("F2-3", "total beyond the page cap", _pager([_other(i) for i in range(25)], total=25 * 41), "error"),
    ("F2-4", "page 2 empty although total says 26", _pager([_other(i) for i in range(25)], []), "error"),
    ("F2-5", "page 2 repeats page 1 (shifted search)", _pager([_other(i) for i in range(25)], [_other(0)]), "error"),
    # the live result moves while paging (reviewer: 26 -> 51, MPN on page 3)
    ("F3", "total 26 -> 51 on page 2; the restart reads 51 stably, row on page 3", _moving(1), "rows"),
    ("F3-2", "total changes on every attempt", _moving(99), "error"),
    ("F3-3", "page 2 has no total", _raw_page2({"code": 200, "success": True, "data": {"componentPageInfo": {"list": [_ROW]}}}), "error"),
    ("F3-4", "page 2 is an HTML body", _raw_page2(b"<html>busy</html>"), "error"),
    ("F3-5", "page 2 list is a string", _raw_page2({"code": 200, "success": True, "data": {"componentPageInfo": {"list": "x", "total": 26}}}), "error"),
    ("F3-6", "page 2 row without componentCode", _raw_page2({"code": 200, "success": True, "data": {"componentPageInfo": {"list": [{"componentModelEn": "FX123"}], "total": 26}}}), "error"),
    ("F3-7", "page 2 envelope code 500", _raw_page2({"code": 500, "message": "err", "data": None}), "error"),
    # ambiguous envelopes are not proof of absence (be1286c review F1): only an
    # explicit total 0 with no rows is "not listed"
    ("F4", "componentPageInfo {} (no list, no total)", _opener(body=_RAW({})), "error"),
    ("F4-2", "row with an LCSC code but no model", _opener(body=_ENV([{"componentCode": "C7", "stockCount": 1}])), "error"),
    ("F4-3", "row with a blank model", _opener(body=_ENV([dict(_ROW, componentModelEn="  ")])), "error"),
    ("F4-4", "short first page, no total", _opener(body=_RAW({"list": [_other(1), _other(2)]})), "error"),
    ("F4-5", "short first page, no total, duplicate ids", _opener(body=_RAW({"list": [_other(1), _other(1)]})), "error"),
    ("F4-6", "short page with total, duplicate ids", _opener(body=_RAW({"list": [_other(1), _other(1)], "total": 2})), "error"),
    ("F4-7", "total 0 but rows present", _opener(body=_RAW({"list": [_other(1)], "total": 0})), "error"),
    ("F4-8", "list null but total 3", _opener(body=_RAW({"list": None, "total": 3})), "error"),
    ("F4-9", "total 0 with no list key", _opener(body=_RAW({"total": 0})), "error"),
    ("F4-10", "list null without a total", _opener(body=_RAW({"list": None})), "error"),
    ("F4-11", "the live zero-hit envelope (total 0, list null, pages 0)", _opener(body=_RAW({"total": 0, "list": None, "pages": 0, "pageNum": 1})), "empty"),
]
for _fid, _d, _op, _want in FETCH_CASES:
    def _mk(op=_op, want=_want):
        return lambda _x: _fetch_expect(op, want)
    fixture(_fid, None, kind="fetch", desc=f"jlc_fetch: {_d} -> {_want}")(_mk())

# ----------------------------------------------------------------- Excellon drill parser (be1286c F3)
_DRL = ("M48\n; DRILL file KiCad 10.0.9\n; FORMAT={-:-/ absolute / metric / decimal}\n"
        "; #@! TF.FileFunction,NonPlated,1,2,NPTH\nFMAT,2\nMETRIC\nT1C0.991\n%\nG90\nG05\nT1\n"
        "X97.46Y-100.0\n@EXTRA@M30\n")


def _drl_expect(text, want_unknown):
    import lp_plot
    g = lp_plot.parse_excellon(text)
    bad = bool(g["unknown"])
    if bad == want_unknown and (want_unknown or len(g["flash"]) == 1):
        return []
    return [{"code": "DRILL_CLASS", "msg": f"expected {'rejected' if want_unknown else 'accepted'}: {g}"}]


DRILL_CASES = [
    ("D0", "KiCad's decimal NPTH file, one hole", _DRL.replace("@EXTRA@", ""), False),
    ("D1", "an inline G85 slot after a matching hole", _DRL.replace("@EXTRA@", "X97.46Y-100.0G85X98.0Y-100.0\n"), True),
    ("D2", "a modal (partial) coordinate X only", _DRL.replace("@EXTRA@", "X98.0\n"), True),
    ("D3", "a routed move G00", _DRL.replace("@EXTRA@", "G00X98.0Y-100.0\n"), True),
    ("D4", "INCH units header", _DRL.replace("@EXTRA@", "").replace("METRIC\n", "INCH\n"), True),
    ("D5", "no M30 end of program", _DRL.replace("@EXTRA@", "").replace("M30\n", ""), True),
    ("D6", "a tool selected that the header does not define", _DRL.replace("@EXTRA@", "T2\nX98.0Y-100.0\n"), True),
    ("D7", "a record after M30", _DRL.replace("@EXTRA@", "") + "X98.0Y-100.0\n", True),
]
for _fid, _d, _txt, _bad in DRILL_CASES:
    def _mkd(txt=_txt, bad=_bad):
        return lambda _x: _drl_expect(txt, bad)
    fixture(_fid, None, kind="fetch", desc=f"lp_plot Excellon: {_d} -> {'rejected' if _bad else 'accepted'}")(_mkd())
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
    baseline = sorted(lib_check.registry_keys((root / "lib" / "holds.yaml").read_text()))
    pbase = _policy(root / "lib")
    abase = _approvers(root / "lib")
    opts = fx["fn"](root / "lib") or {}
    if opts.get("symgen"):
        r = gen()
        if r.returncode:
            return [{"code": "SYMGEN_REJECT", "msg": (r.stderr or r.stdout).strip()[-300:]}]
    return lib_check.check(root / "lib", [root / "proj"], True, require_lp=True,
                           frozen=bool(opts.get("frozen")), **_hold_args(opts, baseline, pbase, abase))


def _approvers(lib):
    """the pristine (pre-mutation) approver list stands in for the merge base"""
    s = lib_check.load_authorisers(lib)
    return sorted(s) if s else None


def _policy(lib):
    p = lib / "critical.yaml"
    return lib_check.policy_states(p.read_text()) if p.exists() else {}


def _hold_args(opts, baseline, pbase, abase):
    """the hold baseline (the pristine registry, taken before the mutation,
    unless the fixture overrides it) and a fetcher serving recorded API
    responses (a missing id raises, as a 404 would)"""
    rec = {str(k): v for k, v in (opts.get("comments") or {}).items()}

    def fetch(cid):
        if opts.get("fetch_error"):
            raise OSError("fixture: api.github.com unreachable")
        return rec[str(cid)]
    return {"hold_baseline": opts["baseline"] if "baseline" in opts else baseline, "hold_fetch": fetch,
            "policy_baseline": opts["policy_baseline"] if "policy_baseline" in opts else pbase,
            "authoriser_baseline": opts["authoriser_baseline"] if "authoriser_baseline" in opts else abase}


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


def run_fetch(fx, tmp):
    return fx["fn"](tmp)


def run_prodlib(fx, tmp):
    """The committed product library, copied and mutated directly (the
    non-regenerated path: fpgen is NOT re-run, so a hand edit to a
    .kicad_mod or a record must be caught by the checkers themselves).
    Options: {"frozen": True}; {"plot": [names]} runs lp_plot on those
    footprints instead of lib_check."""
    lib = tmp / "lib"
    shutil.copytree(TOOLS.parent / "lib", lib)
    baseline = sorted(lib_check.registry_keys((lib / "holds.yaml").read_text()))
    pbase = _policy(lib)
    abase = _approvers(lib)
    opts = fx["fn"](lib) or {}
    if "findings" in opts:
        return opts["findings"]
    if opts.get("plot"):
        import lp_plot
        f, _rep = lp_plot.run(lib, tmp / "lp", opts["plot"])
        return f
    return lib_check.check(lib, [], True, require_lp=True, frozen=bool(opts.get("frozen")),
                           **_hold_args(opts, baseline, pbase, abase))


RUNNERS = {"sch": run_sch, "erc_report": run_erc_report, "pipe": run_pipe, "bom": run_bom,
           "lib": run_lib, "gen": run_gen, "native": run_native, "prodlib": run_prodlib,
           "fetch": run_fetch}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--shard", help="K/N: run every N-th fixture from the K-th (1-based; tests/shard.py)")
    ap.add_argument("--commit", help="the revision under test, recorded in shard.json")
    ap.add_argument("--list", action="store_true", help="print the registered fixture ids and exit")
    a = ap.parse_args()
    if a.list:
        print("\n".join(fx["id"] for fx in FIX))
        return
    if not a.out:
        ap.error("--out is required")
    sh = shard.parse(a.shard)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ids = [fx["id"] for fx in FIX]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        raise SystemExit(f"duplicate fixture ids: {dup}")
    (out / "shard.json").write_text(json.dumps(shard.header("lib", a.commit, sh, ids), indent=1) + "\n")
    results = []
    with tempfile.TemporaryDirectory(prefix="elec-sch-fx-") as td:
        td = pathlib.Path(td)
        flib = td / "fixture_lib"
        shutil.copytree(TESTS / "fixture_lib", flib)
        subprocess.run([sys.executable, str(TOOLS / "symgen.py"), str(flib)], check=True,
                       capture_output=True)
        for n, fx in enumerate(FIX):
            if a.only and fx["id"] not in a.only:
                continue
            if not shard.mine(n, sh):
                continue
            t0 = time.monotonic()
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
                if ok and fx.get("reason"):
                    ok = any(x["code"] == fx["expect"] and fx["reason"] in str(x.get("msg"))
                             for x in f)
            results.append({"id": fx["id"], "kind": fx["kind"], "desc": fx["desc"],
                            "expect": fx["expect"] or "pass", "codes": codes, "ok": ok, "findings": f,
                            "seconds": round(time.monotonic() - t0, 1)})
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