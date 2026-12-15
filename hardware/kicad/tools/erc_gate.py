"""ERC gate (plan §6.2).

    python3 erc_gate.py <erc.json> <waivers.yaml> <project.kicad_pro> [--rc N]

Fails (exit 1) on: any ERC error (ERC_ERROR); a warning without a
one-to-one waiver (ERC_UNWAIVED); a waiver matching nothing
(WAIVER_STALE); any native exclusion or severity override
(NATIVE_EXCLUSION); a missing or unparsable report (REPORT_CORRUPT); a
non-zero kicad-cli exit (CLI_FAIL).  ``ignored_checks`` in the report must
equal KiCad 10.0.9's built-in defaults; anything else is an override.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import yaml

# KiCad 10.0.9 built-in ignored ERC checks (observed on a project with no
# rule_severities, 2026-12-14).  A project override that ignores more
# rules shows up here and fails NATIVE_EXCLUSION.
DEFAULT_IGNORED = {"single_global_label", "four_way_junction",
                   "simulation_model_issue", "footprint_filter"}


def load_waivers(p):
    if not p.exists():
        return []
    d = yaml.safe_load(p.read_text()) or {}
    return d.get("erc", []) or []


def gate(report_p, waivers_p, pro_p, rc):
    out = []
    if rc not in (None, 0):
        out.append(("CLI_FAIL", f"kicad-cli sch erc exited {rc}"))
    try:
        rep = json.loads(report_p.read_text())
        sheets = rep["sheets"]
        ignored = {c["key"] for c in rep.get("ignored_checks", [])}
    except (OSError, ValueError, KeyError, TypeError) as e:
        out.append(("REPORT_CORRUPT", f"{report_p}: {type(e).__name__}: {e}"))
        return out
    if ignored != DEFAULT_IGNORED:
        out.append(("NATIVE_EXCLUSION", f"ignored checks differ from KiCad defaults: "
                    f"+{sorted(ignored - DEFAULT_IGNORED)} -{sorted(DEFAULT_IGNORED - ignored)}"))
    try:
        pro = json.loads(pro_p.read_text())
    except (OSError, ValueError) as e:
        out.append(("REPORT_CORRUPT", f"{pro_p}: {e}"))
        pro = {}
    erc = pro.get("erc", {}) or {}
    if erc.get("erc_exclusions"):
        out.append(("NATIVE_EXCLUSION", f"{len(erc['erc_exclusions'])} native ERC exclusion(s) in .kicad_pro"))
    sev = erc.get("rule_severities", {}) or {}
    bad = {k: v for k, v in sev.items() if v == "ignore" and k not in DEFAULT_IGNORED}
    if bad:
        out.append(("NATIVE_EXCLUSION", f"rule severities set to ignore: {sorted(bad)}"))

    waivers = load_waivers(waivers_p)
    used = [0] * len(waivers)
    for sh in sheets:
        for v in sh.get("violations", []):
            sevv = v.get("severity")
            items = sorted(i.get("uuid", "") for i in v.get("items", []))
            desc = f"{sh.get('path')} {v.get('type')}: {v.get('description')} " + \
                "; ".join(i.get("description", "") for i in v.get("items", []))
            if sevv == "exclusion":
                out.append(("NATIVE_EXCLUSION", f"excluded violation in report: {desc}"))
                continue
            if sevv == "error":
                out.append(("ERC_ERROR", desc))
                continue
            hit = [k for k, w in enumerate(waivers)
                   if w.get("rule") == v.get("type") and w.get("sheet") == sh.get("path")
                   and sorted(w.get("items", [])) == items]
            if len(hit) == 1 and waivers[hit[0]].get("rationale") and waivers[hit[0]].get("ack"):
                used[hit[0]] += 1
            else:
                out.append(("ERC_UNWAIVED", desc))
    for k, w in enumerate(waivers):
        if used[k] == 0:
            out.append(("WAIVER_STALE", f"waiver {w.get('rule')} on {w.get('sheet')} matches nothing"))
        elif used[k] > 1:
            out.append(("ERC_UNWAIVED", f"waiver {w.get('rule')} matched {used[k]} violations (need 1:1)"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("waivers")
    ap.add_argument("pro")
    ap.add_argument("--rc", type=int)
    ap.add_argument("--json")
    a = ap.parse_args()
    out = gate(pathlib.Path(a.report), pathlib.Path(a.waivers), pathlib.Path(a.pro), a.rc)
    for c, m in out:
        print(f"{c}: {m}")
    print(f"erc_gate: {len(out)} finding(s)")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps([{"code": c, "msg": m} for c, m in out], indent=1) + "\n")
    sys.exit(1 if out else 0)


if __name__ == "__main__":
    main()
