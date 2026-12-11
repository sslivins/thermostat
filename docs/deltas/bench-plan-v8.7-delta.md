# bench-plan v8.6 → v8.7 delta (draft, hw-electronics)

Status: **draft for the lead** (issue #3, review-1 finding 13). Proposes
changes to `docs/bench-plan.md` v8.6 on `main` @ 0befcca; does not edit
it. Predictions are **[calculated]** (parts-selection v0.4 §14,
`hardware/power/`) and are replaced by readings. Every energised test
still needs Stefan's explicit authorisation for the identified revision,
equipment and scope.

**Populations.** Every P-test below that touches power runs on both
populations, each with the controls **off** (factory defaults after a
valid config with all caps released) and **on** (SP defaults):

| Pop. | C_bulk |
|---|---|
| A | 330 µF fitted, 560 µF footprint empty |
| B | 560 µF fitted (only if Q-E20 allows), 330 µF empty |

Known failing corners are labelled "expected fail (characterise)", never
"pass".

## B4 (line 269)

- Gating: **E_rail ≤ 1.817 J** for flash + persist (was 1.23 J; limit
  2.602 J). Characterise: HA attempt energy and time, as v8.6.

## P1 (line 277)

- Predictions for E (330 / 560 µF), from `envelope.out.md`:
  (a) recorded; (c) steady **6.87 / 6.86 VA** (expected to exceed 4.5:
  characterise; the limit is open); (d) 200 ms **13.91 / 17.67 VA**;
  (e) 10 s with one return **7.07 / 7.24 VA**; controls-on rows from the
  same table.
- (g) low line, 17.5 VAC + 5 Ω: gating **0 PF events** with the shed
  active (prediction V_bus min 14.70 / 15.51 V at nominal V_LL). **Flag:**
  at the V_LL band bottom the 330 µF prediction is 14.34 V, 0.06 V under
  the v8.6 P1(g) 14.4 V target (still +0.43 V to PF max); the lead either
  tightens the V_LL band or re-states the target as PF max + guard;
  controls off and shed defeated (test link): expected fail,
  characterise. LOWPK: recorded; gating per the Q-E23 ruling.
- (h, new) the supply at which the shed acts: sweep 24 → 17.5 VAC at the
  envelope load; record LL_OK edge (prediction ≤ 22.2 VAC at 5 Ω, 330 µF).

## P2 (line 278)

- Run on both populations. Predictions: 330 µF I_pk ≤ 5.44 A, 0.40 J,
  0.049 A²s; 560 µF ≤ 5.44 A, 0.68 J, 0.082 A²s. Add: 10 returns at 1 s
  spacing; R_S and bridge temperature rise; fuse and PTC not tripped.

## P3 (line 279)

- Add **abrupt sag** 24 → 17.5 VAC at 12 phases (FX-SAG step), each
  population, shed enabled: gating 0 PF; record V_bus min (prediction
  14.34 V at V_LL band bottom, 330 µF). Add cold start and watchdog reset
  at 17.5 VAC: 0 PF (prediction ≥ 18.36 V).

## P7 (line 284)

- Both populations. Measure E's **minimum P_in with ACS forced present**
  at 30 and 33 VAC, screen dark, cool call. Gating: de-energised
  ≤ 2.603 s at the slow corner. Predictions: 330 µF passes only if
  P_in ≥ 0.307 W (30 VAC) / 0.383 W (33 VAC); 560 µF needs ≥ 0.521 /
  0.650 W: if below, **expected fail**, report to the lead (Q-E20).

## P8 (line 285)

- (c) prediction: V_SYS ≥ 3.15 V; Eq. 4 margin +0.089 V at 8.2 F.
- (d) gating unchanged in form; reserve predictions 37.2 % (8.98 F) /
  31.0 % (8.2 F) after persist. **Add:** true reserve ≥ 25 % measured
  after persist **and** after optional HA/ntfy traffic; HA completion
  stays non-gating (prediction: cut by the stop from the ready floor).
- V_STOP constants per power-arch v7.7 D6 (1.9457 V; no RING_VALID
  2.0164 V).

## New tests

| ID | Test | Pass |
|---|---|---|
| **P-BODY** | Body removal under a simulated call (FX-1A at 33 VAC 50 Hz, and the 2.35 A master corner), 20 pulls at varied angle/rocking; scope DET_B, BODY_OK, ARM, each gate and load current; also with firmware halted | load current < 10 mA before the first power pin breaks; ARM cleared ≤ 0.1 ms after the detect pin breaks; prediction ≤ 3.19 ms to zero current; firmware not in the path |
| **P-BODY-F** | Fault cases: node to GND, 24 VAC on DET_B via the harness (current-limited), R47 open | ARM clear and stays clear; no damage |
| **P-MODE** | AC removed and restored at full load (TX 100 %, panel 100 %), 20 ×, both populations: scope V_SYS, MODE, SUP, Q_CELL gate | V_SYS ≥ 3.15 V throughout; Q_CELL closes on AC loss with no firmware; record the cell reconnect current |
| **P-START** | Cold start, empty cell, at 17.5 and 30 VAC: scope VBUCK, V_SYS, buck current | no hiccup loop; V_SYS reaches the supervisor threshold; record ISS |
| **P-BYP** (Q-E16) | Bypass margin: V_SYS vs load 0–0.75 A in forced buck; R_byp from the slope | R_byp ≤ 296 mΩ; V_SYS ≤ 3.6 V at no load |
| **P-LL** | V_LL trip and release points vs V_bus (DC injection), 3 boards | trip within 16.95–19.05 V |
| **P-PANEL** | RGB 25 MHz from PSRAM during NVS writes and TX 21 dBm; watchdog reset mid-frame; I²C rise time at 4.7 kΩ | no visible tear/stall recorded; on WDO the backlight is off and RESETX low within 1 ms; t_r ≤ 300 ns to enable 400 kHz |
| **P10** (amend) | Add rows: power-up with LL_SHED preset (backlight off until firmware), WDT reset with LL_SHED and ARM cleared | as power-arch v7.7 |

F9 (line 355) stays an R_probe test; body removal is P-BODY.
