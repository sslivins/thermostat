#!/usr/bin/env python3
"""Print a short summary of mechanical/out/*/<cand>_report.json (no FreeCAD needed)."""
import json
import os
import sys

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
ok_all = True
for c in sorted(d for d in os.listdir(out) if os.path.isdir(os.path.join(out, d))):
    r = json.load(open(os.path.join(out, c, f"{c}_report.json")))
    p, ch = r["params"], r["checks"]
    ok_all &= r["pass"]
    print(f"{c}: FreeCAD {r['freecad']} rev {r['source_rev']} pass={r['pass']} face={p['face']:.0f} "
          f"depth={p['depth']:.1f} chin={p['chin_h']:.1f} panel_cy={p['panel_cy']:.2f} z_mb0={p['z_mb0']:.1f} lip={p['lip']:.2f}")
    for x in ch["interference"]:
        print("   INTERFERENCE", x)
    for x in ch["rules"]:
        print(f"   {'ok  ' if x['pass'] else 'FAIL'} {x['rule']}: {x['value']} ({x['limit']})")
    print("   parametric smoke:", ch["parametric_smoke"])
    print("   STEP round trip:", ch["step_roundtrip"])
    print("   detector control:", ch["detector_control"])
    print("   antenna keepout to metal (mm):", ch["antenna_metal_distance_mm"])
    for n in ch["nest"]:
        print(f"   nest {'covered' if n['covered'] else 'NOT covered'}: {n['item']} {n['size_mm']} margin {n['margin_mm']}")
sys.exit(0 if ok_all else 1)
