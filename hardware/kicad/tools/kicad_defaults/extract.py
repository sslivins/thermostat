"""Extract KiCad's built-in ERC/DRC defaults from the tagged source files.

    python3 extract.py <src_dir> <tag> > kicad-<tag>.json

<src_dir> holds these files fetched from
https://gitlab.com/kicad/code/kicad/-/raw/<tag>/<path>:
  eeschema/erc/erc_item.cpp, eeschema/erc/erc_settings.cpp,
  pcbnew/drc/drc_item.cpp, pcbnew/board_design_settings.cpp

KiCad keeps these defaults in code (the project template carries empty
maps), so erc_gate.py compares a project's saved settings against this
table: any severity or pin-map entry *below* its default, any unknown
rule key, and any exclusion is a native override.  The output records
the SHA-256 of every source file it was derived from.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys

FILES = {
    "erc_item": "eeschema/erc/erc_item.cpp",
    "erc_settings": "eeschema/erc/erc_settings.cpp",
    "drc_item": "pcbnew/drc/drc_item.cpp",
    "board_design_settings": "pcbnew/board_design_settings.cpp",
}
SEV = {"RPT_SEVERITY_ERROR": "error", "RPT_SEVERITY_WARNING": "warning",
       "RPT_SEVERITY_IGNORE": "ignore", "RPT_SEVERITY_UNDEFINED": None}
PIN = {"OK": 0, "WAR": 1, "ERR": 2}


def items(text, cls, prefix):
    """Emulate <cls>::GetItemsWithSeverities(): the allItemTypes list up to
    heading_internal, as [(code, key)] in KiCad's save order."""
    defs = {}
    pat = re.compile(cls + r" " + cls + r"::(\w+)\(\s*(" + prefix + r"\w+)\s*,(.*?)\);", re.S)
    for var, code, rest in pat.findall(text):
        m = re.search(r"wxT\(\s*\"([^\"]*)\"\s*\)\s*$", rest.strip())
        defs[var] = (code, m.group(1) if m else "")
    lst = re.search(cls + r"::allItemTypes\(\s*\{(.*?)\}\s*\)", text, re.S).group(1)
    order = []
    for var in re.findall(cls + r"::(\w+)", lst):
        if var == "heading_internal":
            break
        if var in defs and defs[var][1]:
            order.append(defs[var])
    return order


def overrides(text, member):
    pat = re.compile(re.escape(member) + r"\[\s*(\w+)\s*\]\s*=\s*(RPT_SEVERITY_\w+)\s*;")
    return {c: SEV[s] for c, s in pat.findall(text) if c not in ("errorCode", "i")}


def main(src, tag):
    src = pathlib.Path(src)
    txt = {k: (src / pathlib.Path(v).name).read_text() for k, v in FILES.items()}
    erc_keys = items(txt["erc_item"], "ERC_ITEM", "ERCE_")
    drc_keys = items(txt["drc_item"], "DRC_ITEM", "DRCE_")
    erc_ovr = overrides(txt["erc_settings"], "m_ERCSeverities")
    drc_ovr = overrides(txt["board_design_settings"], "m_DRCSeverities")
    # KiCad writes ret[key] = severity[code] in list order (later wins).
    erc, drc = {}, {}
    for code, key in erc_keys:
        erc[key] = erc_ovr.get(code, "error")
    for code, key in drc_keys:
        drc[key] = drc_ovr.get(code, "error")
    m = re.search(r"m_defaultPinMap\[[^\]]+\]\[[^\]]+\]\s*=\s*\{(.*?)\n\};", txt["erc_settings"], re.S)
    rows = []
    for line in m.group(1).splitlines():
        line = re.sub(r"/\*.*?\*/", "", line)
        cells = re.findall(r"\b(OK|WAR|ERR)\b", line)
        if cells:
            rows.append([PIN[c] for c in cells])
    if len(rows) != 12 or any(len(r) != 12 for r in rows):
        sys.exit(f"pin map parse failed: {len(rows)} rows")
    out = {
        "kicad_tag": tag,
        "sources": {k: {"url": f"https://gitlab.com/kicad/code/kicad/-/raw/{tag}/{v}",
                        "sha256": hashlib.sha256((src / pathlib.Path(v).name).read_bytes()).hexdigest()}
                    for k, v in FILES.items()},
        "erc_rule_severities": dict(sorted(erc.items())),
        "erc_pin_map": rows,
        "pin_map_levels": {"0": "OK", "1": "WARNING", "2": "PP_ERROR", "3": "UNCONNECTED"},
        "drc_rule_severities": dict(sorted(drc.items())),
    }
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
