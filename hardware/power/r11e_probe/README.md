# Rev 11e probes (H-VA-FAULT, #8): CALCULATIONS, NOT MEASUREMENTS

These are exploratory probes for rev 11e, not the operative model. Item 3 is blocked on a lead ruling (State D vs the
250 cd/m² luminance floor), so `va_rev11e.py` and the rev11e CI job are not written yet.

How they ran: on builder.mi, base commit bb3d319, with `hardware/` copied to `/w/hardware`. Each probe ran in its own
`--rm` container named `hw-elec-r11e-*`:

```
docker run --rm -e R10ONSET=0.007 [-e PCAP=..] [-e KS=..] -v ~/r11e_w:/w -w /w python:3.12.8-slim \
  sh -c "pip -q install numpy==2.1.3 numba==0.61.0; python pN.py"
```

The model P_CAP is 1.28 W: va_rev11b and va_rev11c set PCAP=1.28 by default. p6a ran with PCAP=1.232 (rework.py's
default) by mistake, so its absolute values are not the model's. Its with/without-aux difference is the useful part.

## p3: τ scale (R_F × C_F) → gated S1 → trip divider → I_th → DP at the rev 11d worst point

The DP point: 33 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, φ_AC 0.625π, burst 95 ms. No aux billing.

| τ scale | τ min / nom / max (ms) | S1 gated (mA) | R97 / R98 | trip min / max (mA) | I_th (mA) | DP (VA) |
|---|---|---|---|---|---|---|
| 0.68 | 20.24 / 20.54 / 20.84 | 584.24 | 10.0 k / 10.0 k | 615.62 / 634.47 | 637.67 | 5.1653 |
| 1.0 (rev 11d) | 29.76 / 30.20 / 30.64 | 523.33 | 14.9 k / 12.1 k | 551.36 / 569.09 | 572.30 | 4.8436 |
| 1.3 | 38.69 / 39.26 / 39.83 | 490.88 | 23.7 k / 17.2 k | 517.14 / 534.28 | 537.49 | 4.7208 |
| **1.5 (R_F 302 k → 453 k)** | 44.64 / 45.30 / 45.96 | **476.02** | **16.4 k / 11.3 k** | **501.53 / 518.40** | **521.60** | **4.6875** |
| 1.7 | 50.59 / 51.34 / 52.09 | 464.56 | 15.4 k / 10.2 k | 489.75 / 506.41 | 509.62 | 4.6842 |

## p6 / p7 / p8: normal states from 1 s with the aux currents billed at datasheet maximum

Bulk-side aux is a v-dependent current added to the bulk load. Line-side aux is an instantaneous current added to
the terminal current:

- Z152 feed (BAV70 → 22 k → BZX84C4V7 at V_Z min 4.4 V);
- crest detector (261 k + 32.4 k);
- counter clock feed (1 M).

Runs: 6 supplies × 4 C/R_S corners × 2 or 4 burst phases, 400 steps per cycle, windows from 1 s.

| Probe | P_CAP | Bulk aux at 46.67 V | State D (S3) | Margin to 3.25 |
|---|---|---|---|---|
| p6a, no aux | 1.232 (wrong P_CAP, see above) | — | 3.0837 | +166.3 |
| p6a, aux with Q150 47 k → 100 k, Q162 220 k / 1 M | 1.232 | 65.6 mW | 3.2016 | +48.4 |
| p7, Q150 gate 100 k series | 1.28 | 65.6 mW | 3.2931 | **−43.1** |
| p7, Q150 gate 120 µA current sinks | 1.28 | 44 mW | 3.2664 | **−16.4** |
| p8, sinks + Q162 470 k / 1 M | 1.28 | 39.5 mW | 3.2612 | **−11.2** |
| p8 | 1.24 | 39.5 mW | 3.1857 | +64.3 |
| p8 | 1.20 | 39.5 mW | 3.1101 | +139.9 |

Line-side aux I_rms: 1.48 mA at 33 VAC (49 mVA) and 0.70 mA at 17.5 VAC.

p7 also varied C_BULK: ×0.82 and ×0.67 change State D by less than +4 mVA, so C_BULK is not a lever.

Sensitivity: about 1.9 mVA per mW of P_CAP.

## calc1: item 1 / 2 / 5 analytic numbers

See the #8 rev 11e plan_review comment.
