"""Schematic gate pipeline shared by CI and the fixtures.  Fail-closed.

    python3 gates.py <root.kicad_sch> [--ports P] --waivers W --out DIR [--exports]

Runs ERC (kicad-cli) -> erc_gate, then boundary_check (if --ports); with
--exports also writes the schematic PDF, netlist and raw per-refdes BOM.

Every output this run is responsible for is deleted first, so a reused
output directory can never supply a stale pass.  Each child result must be
consistent: a non-zero child exit needs at least one reported finding and
a zero exit needs none (CHILD_FAIL otherwise); a missing or unreadable
child report is REPORT_CORRUPT; an export that is missing, empty or not of
its format is EXPORT_MISSING.  Writes DIR/findings.json, DIR/gates.log.
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import erc_gate  # noqa: E402
from kisexp import parse  # noqa: E402

BOM_FIELDS = ("Reference,Value,Footprint,Manufacturer,MPN,LCSC,JLC_Class,Height_mm,Side,"
              "Mount,Ratings,Alternates,Hand_Class,State,DS_Rev,Datasheet,na_reason,${DNP},"
              "${EXCLUDE_FROM_BOM},${EXCLUDE_FROM_BOARD},BOM_Qty_Per_Refdes,LIB_PENDING")


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def outputs(sch: pathlib.Path, out: pathlib.Path):
    s = sch.stem
    return {"erc": out / "erc.json", "boundary": out / "boundary.json",
            "pdf": out / f"{s}.pdf", "net": out / f"{s}.net", "bom": out / f"{s}-bom-raw.csv",
            "findings": out / "findings.json", "log": out / "gates.log"}


def check_export(kind, p: pathlib.Path):
    """None if p is a plausible export of its kind, else a reason."""
    if not p.exists() or p.stat().st_size == 0:
        return "missing or empty"
    try:
        if kind == "pdf":
            return None if p.read_bytes()[:5] == b"%PDF-" else "not a PDF"
        if kind == "net":
            t = parse(p.read_text())
            return None if t and t[0] == "export" else "not a kicadsexpr netlist"
        if kind == "bom":
            with p.open(newline="") as fh:
                hdr = next(csv.reader(fh), [])
            return None if "Reference" in hdr and "MPN" in hdr else f"header {hdr[:4]}"
    except (OSError, ValueError, IndexError, UnicodeDecodeError) as e:
        return f"unreadable: {e}"
    return None


def child_json(path: pathlib.Path, rc: int, gate: str, findings):
    try:
        data = json.loads(path.read_text())
        if not isinstance(data, list) or any(not isinstance(x, dict) or "code" not in x for x in data):
            raise ValueError("not a list of {code,msg}")
    except (OSError, ValueError) as e:
        findings.append({"gate": gate, "code": "REPORT_CORRUPT", "msg": f"{path.name}: {e} (child rc={rc})"})
        return
    for x in data:
        findings.append({"gate": gate, **x})
    if rc != 0 and not data:
        findings.append({"gate": gate, "code": "CHILD_FAIL", "msg": f"child exited {rc} but reported no finding"})
    if rc == 0 and data:
        findings.append({"gate": gate, "code": "CHILD_FAIL", "msg": f"child exited 0 with {len(data)} finding(s)"})


def run(sch: pathlib.Path, ports, waivers, out: pathlib.Path, exports=False):
    sch = pathlib.Path(sch)
    out.mkdir(parents=True, exist_ok=True)
    o = outputs(sch, out)
    for p in o.values():
        if p.exists():
            p.unlink()
    findings, log = [], []
    if not sch.exists():
        findings.append({"gate": "erc", "code": "CLI_FAIL", "msg": f"{sch} does not exist"})
    rc, txt = sh(["kicad-cli", "sch", "erc", "--format", "json", "--severity-all",
                      "-o", str(o["erc"]), str(sch)])
    log.append(f"$ kicad-cli sch erc -> rc={rc}\n{txt}")
    for c, m in erc_gate.gate(o["erc"], pathlib.Path(waivers), sch, rc):
        findings.append({"gate": "erc", "code": c, "msg": m})
    if ports:
        rc2, txt2 = sh([sys.executable, str(HERE / "boundary_check.py"), str(sch), str(ports),
                            "--json", str(o["boundary"])])
        log.append(f"$ boundary_check -> rc={rc2}\n{txt2}")
        child_json(o["boundary"], rc2, "boundary", findings)
    if exports:
        for kind, cmd in (
            ("pdf", ["kicad-cli", "sch", "export", "pdf", "-o", str(o["pdf"]), str(sch)]),
            ("net", ["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr",
                     "-o", str(o["net"]), str(sch)]),
            ("bom", ["kicad-cli", "sch", "export", "bom", "--fields", BOM_FIELDS,
                     "--labels", BOM_FIELDS.replace("${", "").replace("}", ""),
                     "--group-by", "", "--ref-range-delimiter", "", "-o", str(o["bom"]), str(sch)]),
        ):
            rc3, txt3 = sh(cmd)
            log.append(f"$ {' '.join(cmd[:4])} -> rc={rc3}\n{txt3}")
            if rc3 != 0:
                findings.append({"gate": "export", "code": "CLI_FAIL", "msg": f"{kind} export rc={rc3}"})
            why = check_export(kind, o[kind])
            if why:
                findings.append({"gate": "export", "code": "EXPORT_MISSING", "msg": f"{o[kind].name}: {why}"})
    o["findings"].write_text(json.dumps(findings, indent=1) + "\n")
    o["log"].write_text("\n".join(log))
    return findings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sch")
    ap.add_argument("--ports")
    ap.add_argument("--waivers", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--exports", action="store_true")
    a = ap.parse_args()
    f = run(pathlib.Path(a.sch), a.ports, a.waivers, pathlib.Path(a.out), a.exports)
    for x in f:
        print(f"[{x['gate']}] {x['code']}: {x['msg']}")
    print(f"gates: {len(f)} finding(s) for {a.sch}")
    sys.exit(1 if f else 0)


if __name__ == "__main__":
    main()
