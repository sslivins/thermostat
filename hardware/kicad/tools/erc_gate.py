"""ERC gate (plan §6.2).  Fail-closed.

    python3 erc_gate.py <erc.json> <waivers.yaml> <root.kicad_sch> [--rc N] [--json out]

Codes:
  CLI_FAIL          kicad-cli exited non-zero
  REPORT_CORRUPT    report missing, unparsable, or not the ERC v1 schema
                    (required keys, types, KiCad version, severities)
  REPORT_INCOMPLETE report sheet set != the project's sheet hierarchy
  NATIVE_EXCLUSION  any native exclusion or weakening in .kicad_pro: ERC or
                    DRC exclusions; a rule severity below KiCad's built-in
                    default (error->warning, anything->ignore); an unknown
                    rule key; a pin-map cell below default; report
                    ignored_checks != the effective ignore set (defaults
                    minus rules the project raised); a violation reported
                    with severity "exclusion"

Override policy (lead ruling, #10): native ERC/DRC severity or pin-map
overrides that make a check STRICTER than KiCad's default are allowed
(warning->error, ignore->warning/error, pin-map OK->warning->error).  Any
weakening is rejected.  Every exception to a check lives in waivers.yaml.
  ERC_ERROR         any error (never waivable)
  ERC_UNWAIVED      a warning without exactly one matching waiver
  WAIVER_STALE      a waiver matching nothing; WAIVER_INVALID: malformed

Defaults come from tools/kicad_defaults/kicad-<ver>.json, derived from the
tagged KiCad sources (see extract.py there).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

import yaml

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from kisexp import find, find_all, parse  # noqa: E402

KICAD_VERSION = os.environ.get("KICAD_EXPECT_VERSION", "10.0.9")
RANK = {"ignore": 0, "warning": 1, "error": 2}
WAIVER_KEYS = {"rule", "sheet", "items", "rationale", "ack"}


def defaults(ver=KICAD_VERSION):
    return json.loads((HERE / "kicad_defaults" / f"kicad-{ver}.json").read_text())


def default_ignored(d):
    return {k for k, v in d["erc_rule_severities"].items() if v == "ignore"}


def effective_ignored(pro: dict, d: dict):
    """Default-ignored ERC rules, minus those the project raised to warning/error."""
    sev = ((pro.get("erc", {}) or {}).get("rule_severities", {}) or {}) if isinstance(pro, dict) else {}
    eff = dict(d["erc_rule_severities"])
    for k, v in sev.items():
        if k in eff and v in RANK and RANK[v] >= RANK[eff[k]]:
            eff[k] = v  # only raises take effect here; lowerings are findings anyway
    return {k for k, v in eff.items() if v == "ignore"}


def hierarchy(root_sch: pathlib.Path):
    """Expected report uuid_paths, walking (sheet ...) blocks recursively."""
    paths = set()

    def walk(f: pathlib.Path, prefix: str, depth=0):
        if depth > 16:
            raise ValueError("sheet recursion too deep")
        tree = parse(f.read_text())
        u = str(find(tree, "uuid")[1])
        here = f"{prefix}/{u}" if depth == 0 else prefix
        paths.add(here)
        for sh in find_all(tree, "sheet"):
            su = str(find(sh, "uuid")[1])
            fname = next(str(p[2]) for p in find_all(sh, "property") if str(p[1]) == "Sheetfile")
            walk(f.parent / fname, f"{here}/{su}", depth + 1)
    walk(root_sch, "")
    return paths


def project_overrides(pro: dict, d: dict):
    out = []
    erc = pro.get("erc", {}) or {}
    if erc.get("erc_exclusions"):
        out.append(f"{len(erc['erc_exclusions'])} native ERC exclusion(s)")
    out += sev_overrides(erc.get("rule_severities", {}) or {}, d["erc_rule_severities"], "ERC")
    pm = erc.get("pin_map")
    if pm is not None:
        ref = d["erc_pin_map"]
        if (not isinstance(pm, list) or len(pm) != len(ref)
                or any(not isinstance(r, list) or len(r) != len(ref) for r in pm)):
            out.append("ERC pin_map malformed")
        else:
            low = [(i, j, pm[i][j], ref[i][j]) for i in range(len(ref)) for j in range(len(ref))
                   if not isinstance(pm[i][j], int) or pm[i][j] > 2 or pm[i][j] < ref[i][j]]
            if low:
                out.append(f"ERC pin_map weakened at {len(low)} cell(s), first {low[:3]}")
    ds = ((pro.get("board", {}) or {}).get("design_settings", {}) or {})
    if ds.get("drc_exclusions"):
        out.append(f"{len(ds['drc_exclusions'])} native DRC exclusion(s)")
    out += sev_overrides(ds.get("rule_severities", {}) or {}, d["drc_rule_severities"], "DRC")
    return out


def sev_overrides(saved: dict, ref: dict, kind: str):
    out = []
    for k, v in saved.items():
        if kind == "DRC" and k == "hole_near_hole":
            k = "hole_to_hole"  # KiCad's legacy alias
        if k not in ref:
            out.append(f"{kind} severity for unknown rule {k!r}")
        elif v not in RANK:
            out.append(f"{kind} severity {k}={v!r} not a known level")
        elif RANK[v] < RANK[ref[k]]:
            out.append(f"{kind} rule {k} lowered {ref[k]} -> {v}")
    return out


def load_waivers(p: pathlib.Path, out):
    if not p.exists():
        out.append(("WAIVER_INVALID", f"{p} missing (an empty list must be committed)"))
        return []
    try:
        d = yaml.safe_load(p.read_text())
    except yaml.YAMLError as e:
        out.append(("WAIVER_INVALID", f"{p}: {e}"))
        return []
    if not isinstance(d, dict) or d.get("schema") != 1 or not isinstance(d.get("erc"), list):
        out.append(("WAIVER_INVALID", f"{p}: need schema: 1 and an erc: list"))
        return []
    good = []
    for k, w in enumerate(d["erc"]):
        if (not isinstance(w, dict) or set(w) - WAIVER_KEYS or not WAIVER_KEYS <= set(w)
                or not str(w.get("rationale", "")).strip() or not str(w.get("ack", "")).strip()
                or not isinstance(w.get("items"), list) or not w["items"]):
            out.append(("WAIVER_INVALID", f"waiver #{k}: needs exactly {sorted(WAIVER_KEYS)}, "
                        "non-empty items, rationale and ack"))
            good.append(None)
        else:
            good.append(w)
    return good


def validate_report(rep, d, out):
    """Minimum ERC v1 schema; returns sheets or None."""
    if not isinstance(rep, dict):
        out.append(("REPORT_CORRUPT", "report is not a JSON object"))
        return None
    bad = []
    if rep.get("$schema") != "https://schemas.kicad.org/erc.v1.json":
        bad.append(f"$schema={rep.get('$schema')!r}")
    if str(rep.get("kicad_version")) != KICAD_VERSION:
        bad.append(f"kicad_version={rep.get('kicad_version')!r} (expected {KICAD_VERSION})")
    if not {"error", "warning", "exclusion"} <= set(rep.get("included_severities") or []):
        bad.append(f"included_severities={rep.get('included_severities')!r} (need --severity-all)")
    if not isinstance(rep.get("ignored_checks"), list):
        bad.append("ignored_checks missing")
    sheets = rep.get("sheets")
    if not isinstance(sheets, list):
        bad.append("sheets missing")
        sheets = None
    else:
        for i, sh in enumerate(sheets):
            if (not isinstance(sh, dict) or not isinstance(sh.get("path"), str)
                    or not isinstance(sh.get("uuid_path"), str)
                    or not isinstance(sh.get("violations"), list)):
                bad.append(f"sheet #{i} lacks path/uuid_path/violations")
                continue
            for j, v in enumerate(sh["violations"]):
                if (not isinstance(v, dict) or not isinstance(v.get("type"), str)
                        or v.get("severity") not in ("error", "warning", "exclusion")
                        or not isinstance(v.get("items"), list)
                        or any(not isinstance(it, dict) or not it.get("uuid") for it in v["items"])):
                    bad.append(f"sheet #{i} violation #{j} malformed")
    if bad:
        out.append(("REPORT_CORRUPT", "; ".join(bad)))
        return None
    return sheets


def gate(report_p, waivers_p, root_sch, rc):
    out = []
    d = defaults()
    if rc not in (None, 0):
        out.append(("CLI_FAIL", f"kicad-cli sch erc exited {rc}"))
    try:
        rep = json.loads(pathlib.Path(report_p).read_text())
    except (OSError, ValueError) as e:
        out.append(("REPORT_CORRUPT", f"{report_p}: {type(e).__name__}: {e}"))
        return out
    sheets = validate_report(rep, d, out)
    if sheets is None:
        return out
    try:
        want = hierarchy(pathlib.Path(root_sch))
    except (OSError, ValueError, StopIteration, TypeError, IndexError) as e:
        out.append(("REPORT_INCOMPLETE", f"cannot read sheet hierarchy of {root_sch}: {e}"))
        want = None
    got = [sh["uuid_path"] for sh in sheets]
    if want is not None and (set(got) != want or len(got) != len(set(got))):
        out.append(("REPORT_INCOMPLETE", f"report sheets {sorted(got)} != hierarchy {sorted(want)}"))
    pro_p = pathlib.Path(root_sch).with_suffix(".kicad_pro")
    try:
        pro = json.loads(pro_p.read_text())
        if not isinstance(pro, dict):
            raise ValueError("not an object")
    except (OSError, ValueError) as e:
        out.append(("REPORT_CORRUPT", f"{pro_p}: {e}"))
        pro = {}
    for m in project_overrides(pro, d):
        out.append(("NATIVE_EXCLUSION", m))
    # the report's ignored set must be exactly the effective one: KiCad
    # defaults minus any rule the project raised (stricter is allowed);
    # anything else ignored is a weakening
    ignored = {c.get("key") for c in rep["ignored_checks"] if isinstance(c, dict)}
    want = effective_ignored(pro, d)
    if ignored != want:
        out.append(("NATIVE_EXCLUSION", f"report ignored checks differ from the effective set: "
                    f"+{sorted(ignored - want)} -{sorted(want - ignored)}"))

    waivers = load_waivers(pathlib.Path(waivers_p), out)
    used = [0] * len(waivers)
    for sh in sheets:
        for v in sh["violations"]:
            sevv = v["severity"]
            items = sorted(str(i["uuid"]) for i in v["items"])
            desc = f"{sh['path']} {v['type']}: {v.get('description')} " + \
                "; ".join(str(i.get("description", "")) for i in v["items"])
            if sevv == "exclusion":
                out.append(("NATIVE_EXCLUSION", f"excluded violation in report: {desc}"))
                continue
            if sevv == "error":
                out.append(("ERC_ERROR", desc))
                continue
            hit = [k for k, w in enumerate(waivers)
                   if w and w["rule"] == v["type"] and w["sheet"] == sh["path"]
                   and sorted(str(x) for x in w["items"]) == items]
            if len(hit) == 1:
                used[hit[0]] += 1
            else:
                out.append(("ERC_UNWAIVED", desc))
    for k, w in enumerate(waivers):
        if w is None:
            continue
        if used[k] == 0:
            out.append(("WAIVER_STALE", f"waiver {w['rule']} on {w['sheet']} matches nothing"))
        elif used[k] > 1:
            out.append(("ERC_UNWAIVED", f"waiver {w['rule']} matched {used[k]} violations (need 1:1)"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("waivers")
    ap.add_argument("root_sch")
    ap.add_argument("--rc", type=int)
    ap.add_argument("--json")
    a = ap.parse_args()
    out = gate(pathlib.Path(a.report), pathlib.Path(a.waivers), pathlib.Path(a.root_sch), a.rc)
    for c, m in out:
        print(f"{c}: {m}")
    print(f"erc_gate: {len(out)} finding(s)")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps([{"code": c, "msg": m} for c, m in out], indent=1) + "\n")
    sys.exit(1 if out else 0)


if __name__ == "__main__":
    main()
