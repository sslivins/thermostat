#!/usr/bin/env bash
# Re-import the demo fixture footprints from the stock KiCad library inside
# the pinned image (kicad/kicad 10.0.9 digest, see .github/workflows/kicad.yml).
# The (model ...) block is removed: the image ships no 3D files, and a model
# path into ${KICAD10_3DMODEL_DIR} is forbidden by lib_check MODEL_PATH.
# Nothing else is changed; provenance.yaml records the source path and the
# SHA-256 of each stock file.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)/thermostat.pretty"
S=/usr/share/kicad/footprints
mkdir -p "$D"
for x in Resistor_SMD/R_0402_1005Metric Capacitor_SMD/C_0402_1005Metric \
         Capacitor_SMD/CP_Elec_6.3x5.4 Diode_SMD/D_SOD-123 Diode_SMD/D_SMA \
         LED_SMD/LED_0603_1608Metric Package_TO_SOT_SMD/SOT-23-5 \
         Connector_PinHeader_2.54mm/PinHeader_1x02_P2.54mm_Vertical \
         TestPoint/TestPoint_Pad_D1.0mm; do
  lib=${x%%/*}; fp=${x##*/}
  python3 - "$S/$lib.pretty/$fp.kicad_mod" "$D/$fp.kicad_mod" <<'EOF'
import sys
t = open(sys.argv[1]).read()
i = t.find("\t(model ")
if i >= 0:
    depth, j = 0, i + 1
    while True:
        c = t[j]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                break
        j += 1
    t = t[:i] + t[j + 1:].lstrip("\n")
open(sys.argv[2], "w").write(t)
EOF
  echo "$lib.pretty/$fp.kicad_mod sha256=$(sha256sum "$S/$lib.pretty/$fp.kicad_mod" | cut -d' ' -f1)"
done
