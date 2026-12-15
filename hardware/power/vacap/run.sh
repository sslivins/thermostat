#!/bin/sh
# Issue #12 VA-cap study. Reproduce on builder.mi (stdlib Python 3.12 in Docker, --rm):
#   git archive 8d29cda hardware/power | tar -x -C /tmp/r11e        # #8 models, hw/cr3-radar (rev 11e on fa5ceb3)
#   docker run --rm --name elec-vacap-run -v "$PWD":/w -v /tmp/r11e:/r11e:ro -w /w python:3.12-slim sh run.sh
set -e
export R11E="${R11E:-/r11e/hardware/power}"
python3 --version
python3 zsr_load.py > zsr_load.out.md
python3 cap.py > cap.out.md
python3 impact.py > impact.out.md
python3 budget.py > budget.out.md
sha256sum zsr_load.py cap.py impact.py budget.py zsr_load.out.md cap.out.md impact.out.md budget.out.md
