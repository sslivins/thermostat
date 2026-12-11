# Power calculations (Gate 2a, option E)

These are calculations, not measurements. They supersede the linear VA
estimate in parts-selection §3.4, §3.7 and §3.9.4. Results are cited in
`docs/parts-selection.md` §3.9.9–3.9.12.

Run on builder.mi with `python:3.12-slim` (Python 3.12.16, stdlib only):

    docker run --rm -v $PWD:/w -w /w python:3.12-slim python va_mitigations.py > va_mitigations.out.md
    docker run --rm -v $PWD:/w -w /w python:3.12-slim python va_lowline.py    > va_lowline.out.md
    docker run --rm -v $PWD:/w -w /w python:3.12-slim python holdup_e.py      > holdup_e.out.md

| File | What it does |
|---|---|
| `va.py` | Time-domain model of the capacitor-input bridge. Sinusoidal source (0.5 Ω, plus 5 Ω at low line); 2 × 0.8 V diodes; R_S; C_bulk; constant-power load P/η. `sim()` returns input VA and V_bus min over the last 10 of 40 cycles. Calibrated against Gate 1: 1.946 W gives 4.26 VA worst and 14.98 V at low line. |
| `va_mitigations.py` | VA per firmware control. Worst corner over 24/30 VAC, 50/60 Hz, C ±20 %, R_S ±5 %, η 0.80. The one-return column is a 10 s window at 30 VAC. Its last column is V_bus at 17.5 VAC, 50 Hz, C −20 %, R_S nominal (use `va_lowline` for the guaranteed corner). |
| `va_lowline.py` | V_bus min at 17.5 VAC: C −20 %, R_S +5 %, 5 Ω source, worst of 50/60 Hz. Also covers the C_bulk / R_S hardware variants. |
| `holdup_e.py` | Gate 1 power-arch §3.2 hold-up method, re-run for D and E with the real panel, plus TPS61094 boost current-limit checks. |

Rail-term assumptions (W):
- CPU 0.198, sensors 0.033, TPSI3050 0.082, logic 0.010, charging 0.170.
- Panel VDD + CTP 0.247.
- LED: mA × 5.8 / 0.85.
- RGB stream 0.08 [estimate].
- TX: datasheet row × 3.3 V (ESP32-S31 pre-release v0.6, Tables 5-5…5-8).