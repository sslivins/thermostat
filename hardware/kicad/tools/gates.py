"""Schematic gate pipeline shared by CI (ci.sh) and the fixtures.

    python3 gates.py <project.kicad_sch> --ports P --waivers W --out DIR [--exports]

Runs ERC (kicad-cli) -> erc_gate, then boundary_check; with --exports
also writes the schematic PDF, netlist and the raw per-refdes BOM.
Writes DIR/findings.json and exits 1 if any finding.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import erc_gate  # noqa: E402

BOM_FIELDS = ("Reference,Value,Footprint,Manufacturer,MPN,LCSC,JLC_Class,Height_mm,Side,"
              "Mount,Ratings,Alternates,Hand_Class,State,DS_Rev,Datasheet,${DNP},"
              "${EXCLUDE_FROM_BOM},${EXCLUDE_FROM_BOARD}")


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def run(sch: pathlib.Path, ports, waivers, out: pathlib.Path, exports=False):
    out.mkdir(parents=True, exist_ok=True)
    findings = []
    log = []
    erc = out / "erc.json"
    rc, txt = sh(["kicad-cli", "sch", "erc", "--format", "json", "--severity-all",
                  "-o", str(erc), str(sch)])
    log.append(f"$ kicad-cli sch erc -> rc={rc}\n{txt}")
    pro = sch.with_suffix(".kicad_pro")
    for c, m in erc_gate.gate(erc, pathlib.Path(waivers), pro, rc):
        findings.append({"gate": "erc", "code": c, "msg": m})
    if ports:
        bj = out / "boundary.json"
        rc2, txt2 = sh([sys.executable, str(HERE / "boundary_check.py"), str(sch), str(ports),
                        "--json", str(bj)])
        log.append(f"$ boundary_check -> rc={rc2}\n{txt2}")
        try:
            for x in json.loads(bj.read_text()):
                findings.append({"gate": "boundary", **x})
        except (OSError, ValueError) as e:
            findings.append({"gate": "boundary", "code": "REPORT_CORRUPT", "msg": str(e)})
    if exports:
        for cmd in (
            ["kicad-cli", "sch", "export", "pdf", "-o", str(out / f"{sch.stem}.pdf"), str(sch)],
            ["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr",
             "-o", str(out / f"{sch.stem}.net"), str(sch)],
            ["kicad-cli", "sch", "export", "bom", "--fields", BOM_FIELDS,
             "--labels", BOM_FIELDS.replace("${", "").replace("}", ""),
             "--group-by", "", "--ref-range-delimiter", "",
             "-o", str(out / f"{sch.stem}-bom-raw.csv"), str(sch)],
        ):
            rc3, txt3 = sh(cmd)
            log.append(f"$ {' '.join(cmd[:4])} -> rc={rc3}\n{txt3}")
            if rc3 != 0:
                findings.append({"gate": "export", "code": "CLI_FAIL", "msg": f"{cmd[1:4]} rc={rc3}"})
    (out / "findings.json").write_text(json.dumps(findings, indent=1) + "\n")
    (out / "gates.log").write_text("\n".join(log))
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
