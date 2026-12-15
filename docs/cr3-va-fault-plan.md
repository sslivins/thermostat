# CR-3 H-VA-FAULT plan rev 10b: 2-FF hardware retry, DP bound, dedicated T2 reference, −40 mW enable-window ceiling, hardware qualified-rise delay on RUN_ON_AC

**Status: plan, not applied; awaiting review (parts reviewer and UX).**

**Rev 10b** (this revision) applies two inputs on top of rev 10 (7cf9eb7, #8 7719821412):

- **Lead ruling on F b2:** replace the firmware rule FW-AC-RET with a **hardware ≥ 300 ms qualified rise on RUN_ON_AC** (RC + comparator from BOM-family parts) with a fast loss path. New §2.11; F b2 / b3 recomputed in §3.3; state D gap sweep in §3.4; parts and cost in §5. FW-AC-RET stays as an **optional** extra layer (§4). State D w at +21.3 mVA is accepted by the lead.
- **UX return #8 7719862001:** the "retry timer fault" threshold goes **40 s → 70 s** (above the 64 s worst-case off-time plus margin) in §2.1, E7, FW-OC-REPORT, P-OC8 and P-OC12 (blocker); the **relight-retrip rules a–e** (`docs/ux-wake-buffer.md` v1.14 §6.5, ux/g2a-wake @ 5608f75) go into §2.7, §4 and P-OC11; first light after an AC return is stated as **≤ 2.0 s including the delay tolerance** (§2.11: ≤ 1.92 s; delay max 504 ms, under the 0.6 s UX flag).

Rev 10b numbers come from CI run [49439606051](https://github.com/sslivins/thermostat/actions/runs/49439606051) at commit 037657d (rows 01 and 25–33 are new or changed); everything else is unchanged from rev 10. **Calculated, not measured.**

Rev 10 answers the parts-review return on rev 9 (#8 7712595479: 7 findings, F1 and F2 blockers) and the two UX apply-time nits (#8 7712535192). It keeps the ruled basis (#8 7708897687, Stefan 2026-12-14 10:03 PT): **S1r + S2a + S3 + an enable-window ceiling**. Following the lead's guidance (#8, rev 10 brief), it changes the circuit where that makes the proof simpler instead of adding analysis:

- the retry clock is a **2-flip-flop synchroniser on a free-running TPL5111** (DONE = GND). Rev 9's DONE = Q path, R102 / C100 / D23 delay and the companion DRV / OC_OK pins are gone;
- the T2 reference is a **dedicated U142 REF3125**, not the shared U8;
- the WIN ceiling step is **≥ 40 mW** (rev 9: ≥ 20 mW). **Flag for UX and lead:** the ruling basis said −20 mW (§3.5, §6);
- the persistent-fault proof is a **dynamic-programming upper bound** over every admissible branch current, not a sampled set of fault shapes.

Nothing in the interface contract, parts-selection, the BOM or the bench delta changes until the lead approves this plan.

Every number comes from `hardware/power/va_rev10.py` and `hardware/power/vadp.py`. They reuse `va_rev9.py`, `va_simplify.py` and `va_fault_plan.py` unchanged. The output is `hardware/power/va_rev10.out.md`, assembled from CI run [49429638362](https://github.com/sslivins/thermostat/actions/runs/49429638362) at commit 2ba2759. **These are calculations, not measurements.**

- **Where the models ran.** GitHub Actions, `.github/workflows/power-models.yml` (job `rev10`, 24 matrix jobs, Python 3.12.8, numpy 2.1.3, numba 0.61.0). builder.mi (named `hw-elec-r10-*` containers) was used for quick checks only; it is shared and about 4× slower per DP point. The rev 9 job stays in the workflow (workflow_dispatch, which = rev9) so `va_rev9.out.md` remains reproducible.
- **Rulings applied:** #8 7708897687 (basis, pure-hardware retry, persistent-fault proof, UX conditions, store-agnostic); #8 7679578140 (O2); Q-R18 (#8 7681802664, an S31 ordering error is a single fault); the single-fault margin ruling. Lead brief for rev 10: replace sampled maxima with bounds; enumerate the latch edge cases; prefer design changes; recompute at τ min; F4–F7 per the reviewer's Accept-when.
- **Earlier revisions:** rev 1 4f04e02; rev 2 3e8e12a; rev 3 f0c03bf; rev 4 76f04da / fa7e821; rev 5 1d4b524; rev 6 61537a2; rev 7 ed7cf8a; rev 8 9f6acbc; rev 9 0253714 (#8 7712490400). Rev 9 text is in git history.
- **Baseline:** branch `hw/cr3-radar` (CR-3 apply r3, contract v0.9-draft).

**H-VA-FAULT stays open** until the bench rows in §8 pass. P-CAP3-R, the release-blocking P-OC3 soak and the Gate 2b holds are unchanged.

## 0. Answers

### 0.1 Parts review #8 7712595479

| # | Finding | Rev 10 answer | Where |
|---|---|---|---|
| **F1 (blocker)** | DONE does not guarantee a fresh, delayed retry edge; no failure table | **Circuit changed.** DONE = GND: the TPL5111 free-runs and nothing depends on DONE. The retry clear is a 2-FF synchroniser: U140 (D = GND) and U124 (D = Q_B) share the DRV clock and are both preset by TRIP̅. A set needs **two** DRV rises after TRIP̅ releases before OC_OK returns, so **off ≥ t_IP min = 29.12 s** at any set phase, from device limits only (TPL5111 interval tolerance, LVC1G74 hold time). The R102 / C100 / D23 delay, DONE = Q and the companion DRV pre-hold are removed. Edge cases E1–E14 are traced with outcomes (§2.3); P-OC4 / P-OC8 have per-case pass criteria (§8). | §2.2, §2.3, §8 |
| **F2 (blocker)** | 5.085 / 16.94 VA are sampled, not bounds | **Replaced by a DP upper bound** (`vadp.py`). The adversary picks the total sensed current u(t) at every step, anywhere in [0, rest + I_OS max] while on, with any start state, any enable / disable pattern and the set taken at I_th max, τ max. That covers every waveform, timing, initial state, recurrent retry and non-tripping fault without on-time assumptions. **From 1 s: 5.022 VA** (limit 5.1). **First second: 16.984 VA sampled** (limit 17; only 16 mVA, not certified against the phase residual), **16.836 VA with the proposed FW-AC-RET rule** (§3.3). Grid / phase residuals are stated (§3.2). | §3.2, §3.3 |
| F3 | T2 corners, independence, τ min, radar upstream / downstream | **INA190A3** (0.3555 % gain, V_OS RTI 37.1 µV all-in), **C96 1 % C0G**, R_F 0.1 %, both comparator input paths, REF line / load; all at 25 ± 65 K and V_S 3.20–3.45 V. **Trip 566.7 / 581.6 / 596.8 mA; τ 29.761 / 30.200 / 30.641 ms.** Nuisance recomputed at the exact τ min: worst legal peak 527.4 mA, **+7.4 %** headroom (rev 9's "+9.6 %" was 28.66 ms against the wrong window; its own number at 30.2 ms was +7.8 %). **Common-reference trace:** U8 REF3125 also sets the U92 throttle, so rev 10 adds a **dedicated U142 REF3125** for T2 (§2.1). The radar island is **downstream** of R96 and sensed (rev 9 §2.4 was wrong). | §2.1, §3.1 |
| F4 | Frame hold does not match the paths | **One pin, one rule.** The companion reads WIN only. FW-RADAR-WIN rev 10: no frame start while WIN = 1; a deferred frame starts at the WIN fall (or the 1.3 s stuck-WIN timeout); every start ≥ last **actual** start + 1 frame period; a running frame completes. Aborted retries end WIN through its pull-up (BRANCH_ON′). Scored with frames at every phase, including a frame started 1 ms before the enable: **retry enable 3.20895 VA (+41.1 mVA)**. RAD-VA9 tests handoff, aborts, spacing and held presence. | §2.5, §3.4, §8 |
| F5 | WIN / −20 mW assumed; no-confirmation not enforced | **Step network defined:** Q98 BSS138 switches R_C 21.5 k 1 % from the U92 set-point tap; **step 40.5 / 41.2 / 41.9 mW** over parts; onset ≤ 15 µs + U92 settle; reset with BRANCH_ON′. Every enable path is a BRANCH_ON′ rise; the only short-off path (RUN_ON_AC glitch) is scored at its real W and a charge-bounded inrush. **No confirmation:** BL_HOLD (hardware) keeps a retried backlight dark; the line is then at the P_CAP baseline, which never needs the ceiling. | §2.6, §2.7, §3.4 |
| F6 | No-flash covers only fast re-trips | U131 reset state defined (CLR̅ tied high; power-up state harmless because BL_EN is low in reset and PRE̅ = OC_OK dominates while tripped). Trip observability is structural: **OC_OK stays 0 for ≥ 29 s after any set**, so every trip is seen by the 20 ms poll. Confirmation = OC_OK = 1 on every poll for 1.3 s. **Slow / intermittent faults can relight after the confirmation and then re-trip:** taken to UX with a proposal (§2.7, §6). | §2.7, §6 |
| F7 | S2a reserve and DU8 no-blank | Store energy by mode with boost losses, and the S5 cutoff / hysteresis / read-back stack (§3.6). **U94 EN = BL_EN_out ∧ RUN_ON_AC ∧ STORE_OK** in hardware, so no backlight debit ever crosses the falling threshold. Already-lit DU8 above V_RES: boost EN has no SHED term and BL_HOLD is not set by a shed, so no blank. Below V_RES: blank ≤ 816 ms, FW-S2A-RATE. | §2.8, §3.6 |

### 0.0 Rev 10b inputs

| Input | Rev 10b | Where |
|---|---|---|
| Lead ruling: hardware ≥ 300 ms qualified rise on RUN_ON_AC, fast loss path | RUN_Q = RUN_ON_AC ∧ RUN_DLY; RC + TLV1821 on LINE_Q = RUN_ON_AC ∧ LL_OK; **398 / 474 / 504 ms**; fall + ≤ 4 ns; edge cases R-E1–R-E9 | §2.11 |
| Bound with sampling error ≤ 16.90 VA | **16.842 sampled, ≤ 16.878 VA** (fine grid + half-step residual); b3 short dip 9.865 | §3.3 |
| Effect on loss path, D and w | loss path + 4 ns, nothing else touched; D H +41.9 mVA; partial-delay gaps +23.7…+41.9; w +21.3 (accepted) still the worst | §2.11, §3.4 |
| FW-AC-RET | optional extra layer, not credited | §4 |
| UX blocker: retry timer fault ≥ 70 s | **70 s** in §2.1, E7, FW-OC-REPORT, P-OC8, P-OC12 | §2, §4, §8 |
| UX relight-retrip rules a–e | FW-BL-HOLD / FW-OC-REPORT; P-OC11 | §2.7, §4, §8 |
| UX first light ≤ 2.0 s incl. delay tolerance | **≤ 1.92 s**; delay max 504 ms (< 0.6 s) | §2.11 |
| Q-H1 (#9 7720191600): BT1 charges from reset | already billed (HOLDCHG 0.176 W in every first-second load); no change | §3.3, §7 |

### 0.2 UX nits #8 7712535192

| Nit | Rev 10 |
|---|---|
| 1. Sheds are "off by rule" | A shed (low line, AC loss, boot) is off by rule: touch-only wake, no alert. **An FW-RADAR-S3 re-enable after a shed does not count toward RADAR_FAULT** (3 per rolling hour). OC retries do not touch the island at all (§2.4). §4, §6. |
| 2. §3.5 (d) 45 → 40 cd/m² | DU1 / DU8 relight level = **min(40 cd/m², night cap)**. Store load at 40 cd/m² ≤ 107.4 mW (§3.5, §3.6). |

### 0.3 UX-visible changes from rev 9 (for UX)

| Change | Effect |
|---|---|
| Retry off-time | Rev 9: 29.1–32.0 s. **Rev 10: t_IP to 2·t_IP = 29.1–64.0 s** (2-FF: the first edge after the trip arms, the second clears), then the 1.3 s confirmation. Worst case is about 4 s past the "about 30–60 s" in the ruling. |
| Presence hold per retry | Rev 9: ≤ 2.07 s (pre-hold + WIN). **Rev 10: ≤ WIN max 1.006 s**, the same as a normal enable. |
| Ceiling depth | −40 mW instead of −20 mW, only during WIN (≤ 1.006 s). The backlight is dark through WIN in normal sequencing; above V_RES the store covers the step. Line-only minimum-panel figures at the ceiling: 247 / 156 cd/m² (rev 9 257 / 166). |

## 1. Summary

| Item | Rev 10 result (calculated) | Requirement |
|---|---|---|
| Trip current (min / nom / max) | **566.7 / 581.6 / 596.8 mA** | above the normal peak; max ≤ 600 mA (TRIP_CAP) |
| Filter τ (min / nom / max) | **29.761 / 30.200 / 30.641 ms** | — |
| Nuisance headroom at τ min | **+7.4 %** (527.4 mA); S1 547.1 mA +3.6 %; S2 515.0 mA +10.0 % | > 0; P-OC3 soak (release-blocking) |
| Retry off-time | **≥ 29.12 s, ≤ 2 × 32.00 s** | about 30–60 s |
| Persistent single fault, from 1 s | **5.022 VA** DP bound (all phases, 24 corners) | ≤ 5.1 VA |
| First second | **Rev 10b: 16.842 VA sampled, ≤ 16.878 VA with the half-step residual** (RUN_Q delay, §3.3); b3 short dip 9.865 VA. (Rev 10 as is: 16.984 sampled, not certified.) | ≤ 17 VA; lead target ≤ 16.90 |
| State D, retry enable | **3.20895 VA (+41.1 mVA)** | ≤ 3.25 VA; team target ≥ 32 mVA |
| State D, boot / DU8 / AC-return enable | **3.20813 VA (+41.9 mVA)** | as above |
| State D, worst RUN_ON_AC glitch | **3.22865 (w, 3 ms) VA (+21.3 mVA)**, accepted by the lead. Rev 10b: reachable only through a 0.05–0.1 ms LINE_Q low (partial delay); a ≥ 0.186 ms low gives a ≥ 398 ms gap (H, +41.9) | ≤ 3.25 VA |
| First light after AC return (rev 10b) | **≤ 1.92 s** (RUN_Q delay 398 / 474 / 504 ms) | ≤ 2.0 s (UX) |
| WIN | **796 / 947 / 1006 ms**; after a 0.5 ms off 347 ms | ≥ 100 ms (UX); < 1.3 s |
| Ceiling step | **40.5 / 41.2 / 41.9 mW** (R_C 21.5 k) | ≥ 40 mW (rev 10) |
| Store debit per enable (lit above V_RES) | ≤ 60.2 mJ | §3.6 |
| Cost Δ per unit (qty 1 / 2 / 10 / 100) | **Rev 10b: +67.66 / +33.83 / +19.15 / +12.33 USD; vs rev 8 +4.97 / +2.48 / +6.54 / +5.39; vs rev 10 +6.92 / +3.46 / +3.17 / +2.36.** Rev 10: +60.73 / +30.37 / +15.98 / +9.97 USD; **vs rev 8 −1.95 / −0.98 / +3.38 / +3.02**; vs rev 9 +4.36 / +2.18 / +1.99 / +1.53 | — |
| Unique extended parts | 90 → **101** (rev 8 105, rev 9 101) | — |
| New S31 pins | none. Companion: **1** FT input (WIN) [verify spare pin] | — |

## 2. Circuit

### 2.1 Sense and trip (T2), dedicated reference

```
LMR38020 out ──R96 20 mΩ 0.5 %── VBUCK ──┬── U90 TPS2553 (display / backlight branch)
                                          ├── radar island (U117-switched; downstream of R96, sensed)
                                          └── rest (MCU, Wi-Fi, sensors)
R96 ──U118 INA190A3 (100 V/V)──R_F 302 k 0.1 %──┬── U119 TLV1821 IN−
                                                 C96 100 nF C0G 1 % (GCM31C5C1H104FA16L)
U142 REF3125 2.500 V ──107 k──┬──93.1 k── GND   (0.1 % E96 pair, R97 / R98; 100 nF on the midpoint)
                               └── U119 IN+  (V_TH 1.1632 V)
U119 out (open drain, 10 k to V_SYS) = TRIP̅
```

- **Error budget** (out §T), all at 25 ± 65 K and V_S 3.20–3.45 V:

  | Term | Value |
  |---|---|
  | R96 | ±0.9875 % (0.5 % + 75 ppm/K × 65 K) |
  | INA190A3 gain | ±0.3555 % [verify SBOS863 at G 100] |
  | INA190A3 V_OS RTI | 37.1 µV = 15.0 max + drift 5.2 + PSRR 8.25 + CMRR 2.1 + REF 6.6 |
  | R_F | ±0.2625 % (0.1 % + 25 ppm/K × 65 K) |
  | C96 | ±1.195 % (1 % + 30 ppm/K × 65 K) |
  | REF3125 | ±0.349 % (initial, drift, line / load +0.019 % [verify]) |
  | Divider | ±0.2 % |
  | TLV1821 | V_OS 4 mV; I_B·(R_F + R_div) 0.42 mV, applied to both inputs |

- The divider is the highest E96 0.1 % threshold whose trip max stays ≤ **TRIP_CAP 600 mA**. The DP sensitivity (§3.2) shows trip max 623 mA would fail (5.19 VA), so TRIP_CAP is a hard design limit.
- **Common-reference trace (F3).** `energy-buffer.md`:166: U8 REF3125 sets the U92 throttle set point, U78 low line and the ADS7953 REFP. With a shared reference:
  - U8 low → throttle 0 → dark, safe;
  - **U8 high (e.g. 3.3 V, ×1.32)** → throttle cap ×1.32 **and** trip ×1.32 → the branch could sit near I_OS max with no trip. That is a single fault that defeats O2.

  **Fix: U142**, a second REF3125AIDBZR (same MPN, so every tolerance and bound is unchanged) feeds only the T2 divider. U142 failure trace: low → permanent trip, dark, reported (OC_OK = 0 > 70 s, rev 10b); high → no over-current exists without a separate branch fault. U8 high → throttle ×1.32, T2 unchanged, the DP bound applies (it allows any u up to I_OS max regardless of throttle). U97 PFB was already independent of REF3125.
- **Net placement.** R96 is in the LMR38020 output before every VBUCK load, so U90, the radar island and the rest are all sensed. The DP bills rest + radar peak + TX burst on top of I_OS max.
- TLV1821 has no hysteresis; release = trip is used (the earliest release, conservative).

### 2.2 OC latch and the 2-FF retry

```
U137 TPL5111DDCR: timer mode, R_EXT R100 16.9 k 0.1 % 25 ppm/K, VDD = V_SYS, DONE = GND (free-running)
     DRV ── U139 SN74LVC1G17 ── RETRY_CLK ──┬── U140 CLK          ┬── U124 CLK      (one net, short star)
U140 SN74LVC1G74: PRE̅ = TRIP̅, CLR̅ = SUP_OK, D = GND,  Q_B ──330 Ω 1 %──┬── U124 D
                                                                         22 pF C0G
U124 SN74LVC1G74: PRE̅ = TRIP̅, CLR̅ = SUP_OK, D = Q_B (delayed),  Q̅_A = OC_OK
U121 SN74LVC1G11: BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ TRIP̅   → U90 EN
```

- **Set.** TRIP̅ low presets both FFs: Q_A = Q_B = 1, OC_OK = 0. U121's direct TRIP̅ input turns U90 off as well (not credited).
- **Clear.** Each RETRY_CLK rise loads U140 ← 0 and U124 ← the old Q_B. After a set, the first rise after TRIP̅ releases leaves U124 set (old Q_B = 1) and clears U140; the second rise clears U124. **Off-time ∈ [t_IP min, 2·t_IP max] = [29.12, 64.0] s**, at any set phase.
- **Hold.** On a rise, Q_B changes ≥ t_pd min after CLK, and the 330 Ω / 22 pF RC delays the D fall to V_IH 2.0 V by ≥ 3.21 ns (RC min 6.83 ns) against the LVC1G74 t_h 1.2 ns. The RC alone meets hold; t_pd is not credited (out §W).
- **t_IP** (SNAS659B §6.5 / §7.3.1, DONE never asserted: DRV rises at each interval start): R_EXT ±0.26 %, setting ±0.60 %, oscillator ±0.50 %, temperature 400 ppm/K × 65 K ±2.60 %, supply ±0.08 %, life ±0.24 %: **29.12 / 30.55 / 32.00 s**. Only rising edges and the interval are used; the DRV pulse width (typical t_IP − 50 ms) is not credited.
- **No firmware path** reaches CLK, PRE̅, CLR̅ or D. Firmware reads OC_OK, WIN, BL_HOLD, STORE_OK, TRIP̅ and Q_B on U123.

### 2.3 Edge cases (F1)

| # | Case | What happens | Outcome |
|---|---|---|---|
| E1 | Set, TRIP̅ releases between edges | Edge 1: U124 stays set (old Q_B = 1), U140 ← 0. Edge 2: U124 ← 0 | off ∈ [t_IP, 2·t_IP] |
| E2 | TRIP̅ held low across edges | Presets dominate; nothing clocks in | clear needs two edges after the release; off longer |
| E3 | Set coincident with an edge | Asynchronous preset wins at or after the edge; before it, the edge samples the old state and the preset then sets both | same as E1 / E2 |
| E4 | PRE̅ release at an edge (recovery time violated) | U124 resolves to 1 either way (D = old Q_B = 1); U140 resolves to 0 or 1 | at worst one extra period; metastability resolves long before the next edge (29 s) |
| E5 | SUP_OK low (supply dip, boot) | Clears both FFs. If TRIP̅ is low at the same time, Q = Q̅ = H; U121's TRIP̅ input and SHED (preset by SUP_OK) still hold U90 off. Release order: TRIP̅ last → set; SUP_OK last → clear | the re-enable is the boot / DU8 path, ≥ 300 ms after SUP_OK (state D h) |
| E6 | SUP_OK stuck low | Both FFs held clear; SHED held | branch permanently off (dark, reported) |
| E7 | DRV stuck / TPL5111 dead | No edges | no retry; FW logs "retry timer fault" if OC_OK = 0 > **70 s** (rev 10b, UX: above the 64.0 s worst-case off-time + 6 s margin; a healthy retry never reaches it) |
| E8 | Fast clock (R_EXT open / short, U139 oscillation, runts) | Harmless alone (no over-current without a branch fault) | double fault with a branch fault; bounded by the latch-failed DP case 6.84 VA (not scored) |
| E9 | U140 Q_B stuck 0 | U124 clears on the first edge after release: off ∈ (0, t_IP] | harmless alone; double fault with a branch fault (≤ 6.84 VA); Q_B on U123 → "sync fault" diagnostic |
| E10 | U124 stuck (OC_OK stuck 1) | Only the direct TRIP̅ gate acts | double fault with a branch fault (≤ 6.84 VA, the ith = ∞ DP case, a superset of any gating) |
| E11 | U124 stuck OC_OK = 0 / U121 stuck low | Branch off | dark, reported |
| E12 | Clock skew between U140 and U124 | Must stay < hold margin 3.21 ns − t_h: one net, short star (layout rule) | layout check at P-OC8 |
| E13 | MCU reset / hang | No firmware path to the latch | none |
| E14 | Pin-quiet | Structural for the latch (no MCU pins). GPIO23 BL_EN still needs pin-quiet (DU8 / U131) | P-OC8 |

### 2.4 Radar island (UX question 1, unchanged from rev 9)

- U117 CLR̅ = BRANCH_ON (= ¬SHED ∧ RUN_ON_AC), not BRANCH_ON′. An OC trip does not touch the island; presence keeps running through trips and retries apart from the WIN hold.
- The island is on VBUCK **downstream** of R96, so its current is inside the trip sense, and the DP bills it.
- A shed or RUN_ON_AC fall clears U117. Only a fresh RADAR_EN edge powers it again, after the confirmation (FW-RADAR-S3). **That re-enable is "off by rule"**, not a radar recovery, and does not count toward RADAR_FAULT (UX nit 1).

### 2.5 WIN and the companion frame hold (F4)

```
U138 TLV1821 (open drain, 100 k pull-up to BRANCH_ON′) = WIN
  IN+ = 0.635 × BRANCH_ON′ (100 k / 174 k 0.1 %)
  IN− = C99 470 nF C0G 5 % via R101 2.00 M 0.1 % from BRANCH_ON′; D22 BAT54 + 1 k discharge
WIN → Q98 (ceiling, §2.6); WIN → 100 k → companion FT input (STM32L431, 1.8 V); WIN → U123
```

- **W = 796 / 947 / 1006 ms** (min after ≥ 10 ms off / cold nominal / max). After a short off, C99 is not fully discharged: 0.5 ms → 347 ms; 1 ms → 656; 2 ms → 777; 3 ms → 792; ≥ 5 ms → 794.
- **FW-RADAR-WIN rev 10** (companion, one pin):
  1. Before each frame start, read WIN (latency L_RD ≤ 50 µs [E]). If WIN = 1, defer.
  2. A deferred frame starts at the WIN fall (EXTI), or at the 1.3 s stuck-WIN timeout (then FW-CEIL-LOG).
  3. **Every start ≥ the last actual start + 1 frame period** (the schedule re-phases; later frames are pushed, never pulled in).
  4. A running frame completes (≤ 8.02 ms). The model bills a frame that started up to 8 ms before the enable at full power through the inrush.
- **Aborted retry** (re-trip): BRANCH_ON′ falls, WIN falls with its pull-up, and the held frame starts with the branch off.
- **Missed retry** (no edge): nothing changes; frames run normally.
- **Levels.** WIN high = BRANCH_ON′ ≈ 3.3 V into a 1.8 V FT pin (V_IH 0.7·VDD = 1.26 V). When the island is unpowered and WIN is high (the confirmation window after a shed), the FT pin sees ≤ 3.45 V with VDD = 0; FT pins allow V_IN ≤ 4.0 V unpowered with no positive injection path [verify DS11453]. The 100 k limits any current to ≤ 34.5 µA.
- **Presence hold per enable ≤ W max = 1.006 s**, retry or normal.

### 2.6 Ceiling step network (F5)

- Q98 BSS138, gate = WIN via 100 k, switches **R_C 21.5 k 1 % 100 ppm/K** from the U92 set-point tap to GND. Tap assumed REF3125 × 1 k / (2.37 k + 1 k), Thevenin 703 Ω [E: U92 divider fixed at schematic; R_C scales with it].
- **Step 3.113 / 3.167 / 3.222 % of P_CAP = 40.5 / 41.2 / 41.9 mW** (R_C ±1.65 %, divider ±0.1 %, R_DS(on) 0–10 Ω).
- **Onset** ≤ 1 µs comparator + 15 µs gate (100 k × 50 pF to V_GS(th) max) + U92 settle [verify at P-OC10]; in force before the TPS2553 soft-start reaches the load.
- **Reset** at the W end or when BRANCH_ON′ falls.
- **Every enable path** is a BRANCH_ON′ rise: retry (off ≥ 29 s); SHED clears for boot / DU8 / LL / SUP_OK (off ≥ 208 ms, FW-DU8-GAP, or ≥ 300 ms, SUP_OK); RUN_ON_AC return (no hardware minimum off). Only the RUN_ON_AC path can give a short off. It also clears U117, so the island is off; §3.4 scores it at its real W and a charge-bounded inrush.
- **Why 40 mW.** With frames free to start right up to the enable (no pre-hold in rev 10), −20 mW leaves +19.3 mVA at the retry enable, under the 32 mVA target (variant o). −40 mW gives +41.1 mVA. The step only exists during WIN.
- **WIN stuck high:** stays at the ceiling (safe), logged by the 1.3 s timeout. **WIN stuck low:** no ceiling and no hold, variant a in §3.4.

### 2.7 BL_HOLD and confirmation (F5, F6)

- **U131 SN74LVC1G74:** PRE̅ = OC_OK, CLR̅ = V_SYS (tied high), D = GND, CLK = BL_EN (raw). Q = BL_HOLD → Q99 BSS138 pulls BL_PERMIT low.
- **Reset state.** Power-up state is indeterminate but harmless: BL_EN is pulled low in reset, and the first BL_EN rise clears BL_HOLD. While tripped, PRE̅ = OC_OK = 0 holds BL_HOLD = 1.
- **Hardware guarantee.** After a retry, BL_HOLD stays 1 until a fresh BL_EN rise. So a retry can never light the LED by itself, even with firmware hung and BL_EN high. U130 CTRL = BL_PWM ∧ BL_EN_out still cuts the LED directly.
- **Firmware rule (FW-BL-HOLD).** Confirmation = OC_OK = 1 on every 20 ms poll for 1.3 s. Then, only if a session is live, raise BL_EN (fresh edge) and ramp over ≥ 1 s. During any DU8 BL_EN pulse before the confirmation, BL_PWM = 0.
- **Observability.** A set holds OC_OK = 0 for ≥ 29 s, so no trip can fall between polls. Every trip is counted.
- **No confirmation** (F5): firmware never raises BL_EN; BL_HOLD keeps the LED dark in hardware after a retry. After WIN the branch draws the panel logic only, under the P_CAP baseline, so the ceiling is not needed.
- **Slow / intermittent faults: relight-retrip rules (UX, adopted rev 10b; `docs/ux-wake-buffer.md` v1.14 §6.5, ux/g2a-wake @ 5608f75).** A fault that stays under the trip for > 1.3 s and trips after a relight would otherwise give one visible relight-then-dark cycle per retry. Firmware (FW-BL-HOLD / FW-OC-REPORT) implements:
  - **a. Episode.** A *relight-retrip episode* starts when OC_OK falls within 60 s of a post-retry relight (BL_EN rise after a confirmation that followed a trip). It ends only after a relight has held ≥ 10 min with no trip, or at a cold power-up (SUP_OK clear). A new wake session does **not** end it.
  - **b. During an episode** retries stay dark: no automatic relight after the confirmation, and a radar approach does not relight. Only a **touch** relights, and only after the confirmation (OC_OK = 1 on every poll for 1.3 s); ramp ≥ 1 s.
  - **c. Banner.** A touch relight in an episode first shows "Display power fault · Screen may switch off · Heating and cooling still work".
  - **d. HA.** The repair is raised at once when the episode starts; `display_fault` gains `relight_held: true` (automatic relight held off for the episode, per §6.5).
  - **e. Rate.** At most one relight per retry interval (≥ 29 s between BL_EN rises in an episode), whatever the touches.

  None of these touches the latch, the retry timer, U90 EN or the VA proofs; they only decide when firmware raises BL_EN after a hardware confirmation. BL_HOLD still enforces "no light without a fresh BL_EN rise" in hardware.
- **Session rules carried over (UX flag 5 b, c).** Light only with a live session, on the same screen; touches during the dark are discarded (no message); the sleep timer is paused while the branch is dark (trip, retry, AC-return delay).

### 2.8 S2a: store-gated backlight (F7)

- **U94 EN = BL_EN_out ∧ RUN_ON_AC ∧ STORE_OK** (hardware). U96 TLV7011 is re-thresholded to V_RES 1.06 V with 20 mV hysteresis [E: values at schematic]; its output is STORE_OK, also on U123.
- **BUF_LOW conflict.** Contract DU5 says 1.10 V; `energy-buffer.md` says 1.00 V. Rev 10 sets 1.06 V; both change at apply.
- **Already-lit DU8 session above V_RES.** The boost EN has no SHED term and a shed does not set BL_HOLD, so the backlight stays lit from the store: no blank.
- **Below V_RES:** line only. A shed blanks until the DU8 re-arm, ≤ 816 ms; FW-S2A-RATE limits blanks.

### 2.9 Status

U123 (third SN74HC165 at the end of the existing chain): OC_OK, WIN, BL_HOLD, STORE_OK, TRIP̅, Q_B and spares. The STAT_LD poll only reads.

### 2.10 Removed from rev 9

| Removed | Was for |
|---|---|
| R102 2.00 M, C100 470 nF, D23 BAT54 | retry clock delay D_EN |
| TPL5111 DONE = U124 Q | interval cancel on a set |
| Companion DRV and OC_OK inputs (2 × 100 k) | pre-hold |
| FW pre-hold rule (OC_OK = 0 ∧ DRV = 1) | — |

Added: U140 SN74LVC1G74, U142 REF3125AIDBZR, 330 Ω + 22 pF. R_C value 44.2 k → 21.5 k. Everything rev 9 removed from rev 8 stays removed.

### 2.11 Rev 10b: hardware qualified rise on RUN_ON_AC (RUN_Q; lead ruling on F b2; out §R)

```
U144 SN74LVC1G08:  LINE_Q = RUN_ON_AC ∧ LL_OK            (LL_OK = U78 TLV7011 low-line output, before the SHED latch [verify net])
LINE_Q ──R103 ∥ R104 (2 × 2.00 M 0.1 %, R101 MPN) = 1.00 M──┬── C101 470 nF C0G 5 % (C99 MPN) ── GND
LINE_Q ──R105 220 Ω──◄── D24 BAT54 (anode at C101) ─────────┘      fast discharge into LINE_Q (peak ≈ 15.7 mA, within LVC I_OL)
U143 TLV1821DBVR (open drain): IN+ = C101, IN− = k·LINE_Q (100 k / 174 k 0.1 %, k = 0.6350), V+ = V_SYS
     OUT ──100 k to LINE_Q── RUN_DLY                       (pulled to LINE_Q, so RUN_DLY = 0 whenever LINE_Q = 0)
U146 SN74LVC1G08:  RUN_Q = RUN_ON_AC ∧ RUN_DLY  → U121 input (replaces RUN_ON_AC there only)
RUN_DLY → U123 spare bit (diagnostic)
```

- **Delay (rise).** RUN_Q rises only after LINE_Q has been 1 continuously for the RC time to k: **398 / 474 / 504 ms** (min after any full restart, nominal, max from 0 V). Requirement ≥ 300 ms: **+98 ms**. Ratiometric (threshold and charge both from LINE_Q), so the supply value drops out. Tolerances: C0G ±5 % + 30 ppm/K × 65 K, R ±0.26 % (0.1 % + TCR), TLV1821 V_OS and I_B·R, C101 residual ≤ 0.32 V after a full discharge (BAT54 V_F floor; credited in the 398 ms min). **Max 504 ms < 0.6 s**, so no UX flag.
- **Fast loss path (fall).** When RUN_ON_AC falls, U146 drops RUN_Q in ≤ 4 ns (U121 then drops BRANCH_ON′ as in rev 10). This path has no RC and no comparator. RUN_DLY falls ≤ ~1 µs after LINE_Q through its pull-up, and C101 discharges through D24 / R105.
- **Partial restart.** A short LINE_Q low only partly discharges C101:

| LINE_Q low for | delay min after it |
|---|---|
| 0.05 ms | 0 ms |
| 0.1 ms | 145 ms |
| 0.2 ms | 313 ms |
| 0.5 ms | 393 ms |
| ≥ 1 ms | 398 ms |

  **t_full = 0.186 ms**: any low ≥ t_full gives ≥ 300 ms. A shorter low can give less, or none. In that case the bulk cannot have fallen below **15.94 V** (V_LL min minus the drain over t_full + T_LL 0.1 ms [E] at the maximum 5.74 W bulk draw from C_bulk min 264 µF). Case **b3** (§3.3) bounds that dip with no delay credit at all.
- **Coverage.** LL_OK is inside LINE_Q, so a **line dip below V_LL that keeps RUN_ON_AC = 1** (rev 10's open [E] item) also restarts the delay. Cold start: SUP_OK presets SHED, so U143's high-Z output during POR cannot enable anything. AC return, low-line return, DU8 re-arm: all are RUN_ON_AC or LL_OK rises, so all are delayed. OC retries: not delayed (RUN_ON_AC stays 1). That is correct; the retry has its own ≥ 29 s off-time.
- **Untouched.** MODE, HOLD_TRIP, U94 EN (keeps RUN_ON_AC: store-side backlight gating is unchanged), U115 MR, PFB / AC_OK / PF_OK and the hold-up path. RUN_ON_AC gains two LVC inputs (I_I ≤ ±5 µA, C_I ≤ 5 pF each [verify SCES217]).
- **Firmware view.** SHED clears may happen before RUN_Q rises; U90 simply stays off until it does. FW-RADAR-S3 and FW-BL-HOLD already key on BRANCH_ON′ and the 1.3 s confirmation, so the delay adds to the dark time but no rule changes. **First light after RUN_ON_AC returns ≤ 1.92 s** = LL_OK rise ≤ 50 ms [E] + delay max 504 ms + confirmation 1.30 s + one poll 20 ms + one frame 50 ms. **UX bound ≤ 2.0 s: met, 76 ms margin.**

**Edge cases (R-E):**

| # | Case | What happens | Outcome |
|---|---|---|---|
| R-E1 | RUN_ON_AC falls | U146 drops RUN_Q in ≤ 4 ns; C101 discharges | loss path as rev 10 + 4 ns |
| R-E2 | RUN_ON_AC / LL_OK glitch < t_full (0.186 ms) | Partial restart, delay 0–300 ms | bulk ≥ 15.94 V: F b3; state D gaps y / x / u (§3.4) |
| R-E3 | LL_OK chatter near V_LL | Every fall restarts the delay at least partly; no enable while chattering for > t_full each time | b3 / b2 |
| R-E4 | LINE_Q returns while bulk still low | Delay ≥ 398 ms after a ≥ 1 ms low, so no enable inside the 200 ms window that contains the return | F b2 with FEN 0.3 (§3.3) |
| R-E5 | U143 output stuck high-Z / C101 open / R103-R104 short | RUN_DLY follows LINE_Q: no delay | rev 10 behaviour (b2 16.984 VA sampled); needs a branch fault as well to matter. The DU8 / low-line path still holds 100 ms. RUN_DLY on U123 → "AC-return delay fault" if RUN_DLY rises < 250 ms after RUN_ON_AC |
| R-E6 | U143 stuck low / C101 short / both R open | RUN_Q = 0 | branch dark (safe), reported: RUN_ON_AC = 1, RUN_DLY = 0 > 2 s → "AC-return delay fault" |
| R-E6b | One of R103 / R104 open | Delay ×2: 796–1008 ms | safe; first light up to ~2.4 s (UX bound missed, single component fault). Reported when the RUN_ON_AC → RUN_DLY time is > 650 ms with the line above V_LL [E: firmware sees RUN_ON_AC, not LL_OK; check skipped during low-line] |
| R-E7 | U144 / U146 stuck | Stuck 1: as R-E5 (U146) or no LL_OK term (U144). Stuck 0: dark, reported | safe or rev 10 |
| R-E8 | D24 open | C101 discharges only through R103 ∥ R104 (τ 0.47 s): short lows give little restart | as R-E5 for short gaps (a long AC loss still discharges it fully). Latent: seen only if a short gap is followed by a < 250 ms RUN_DLY rise; P-OC13 checks it at test |
| R-E9 | MCU reset / hang | No firmware path to RUN_Q | none |

**Firmware layer (optional).** FW-AC-RET (§4) can still be added on top; nothing is credited to it.

## 3. Behaviour

### 3.1 No nuisance trip (out §T)

| Case | Filtered peak at τ min 29.761 ms | Headroom to trip min 566.7 mA |
|---|---|---|
| N1–N5 (worst N3) | 522.0 mA | +8.6 % |
| N2–N5 inrush separated and swept (worst N3, d 12 ms) | **527.4 mA** | **+7.4 %** |
| S1 (every throttle settle 19 ms, sensitivity) | 547.1 mA | +3.6 % |
| S2 (stress) | 515.0 mA | +10.0 % |

The ruling sets no headroom number; it sets the release-blocking ≥ 1000-enable soak with 0 trips (P-OC3). A nuisance trip costs ≤ 64 s + 1.3 s of dark display; presence keeps running.

### 3.2 Persistent single fault, VA from 1 s: DP upper bound (F2; out §B)

**Model** (`vadp.py` docstring):
- the adversary picks the total sensed current u(t) at each step (N = 100 per 60 Hz cycle): **PRE** u ∈ [0, r_max]; **ON** u ∈ [0, r_max + I_OS max 459 mA]; **TRIP** u = r_max + I_OS max for T_D 3 ms; **OFF** u = r_max. r_max = REST_RX + radar peak + a 21 dBm 10 ms burst per 200 ms, at VMAX;
- the filter y (τ max) sets the latch at I_th max (ON → TRIP, PRE → OFF). PRE ↔ ON is free at every step (any enable, disable, boot, DU8, retry);
- **OFF is absorbing** over the 300 ms horizon: leaving it needs two retry edges (≥ 29 s) or a SUP_OK clear (≥ 300 ms), both longer than the horizon;
- **start state = maximum over every grid state** (bulk v, filter y, mode), a superset of the reachable states;
- line VA_emf over a 200 ms window after 100 ms history (≥ the terminal VA);
- monotone in I_th and τ, so taken at I_th max 596.8 mA and τ max 30.641 ms.

This covers any fault waveform, any enable timing, recurrent retries (one or more enables per window), non-tripping faults (unbounded on-time) and the asynchronous TRIP̅ path, with no on-time assumptions.

| Sweep | Worst |
|---|---|
| φ_AC k·π/8 (8) × burst phase 0–190 ms (11, fine 70–100 ms), 33 VAC / 0.5 Ω / C ×0.8 / R_S ×0.95 | 5.0148 (0.625π, burst 95 ms); 5.0133 (0.125π, 90 ms) |
| Fine: φ_AC k·π/16 around both maxima × burst 80–100 ms in 1 ms steps | **5.0154** (0.125π, burst 91 ms); 5.0148 (0.625π, 95 ms) |
| 24 supply / wiring / C / R_S corners at the worst phase | 5.0133 at 0.125π / 90 ms; next corner 4.9498 (17.5 VAC / 4 Ω / C ×0.8 / R_S ×1.05) (the 33 VAC / C ×0.8 / R_S ×0.95 corner is worst) |

**Grid sandwich** (0.125π, 90 ms): N 100 5.0133 (forward-achievable 5.0105); N 200 4.9904; dv / dy halved 5.0124; both 4.9887. Finer grids **lower** the value, so the N 100 figures are conservative. **Phase residual:** in the fine sweeps one 1 ms burst step moves the bound by ≤ 3.7 mVA and one π/16 φ_AC step by ≤ 9.4 mVA, so the unsampled points lie ≤ 1.9 + 4.7 = 6.6 mVA above the fine maximum (half-step, Lipschitz from the sampled differences; an estimate, not a proof). Bound = 5.0154 + 0.0066.

**Bound: 5.022 VA** (limit 5.1, margin 78 mVA).

| Sensitivity (same point) | DP bound |
|---|---|
| Latch failed (no set at all; any double fault on the latch / clock path, E8–E10) | 6.842 (not scored) |
| I_th 623 mA (rev 9 trip max) | 5.191 (fails: hence TRIP_CAP 600 mA) |
| τ 40 ms | 5.135 (fails: τ max must stay near 30.6 ms) |

**Rev 9 V4 / V4d mapped:** V4 (late set, early edge) is now impossible by circuit (off ≥ 29 s). V4d (edge every 1 ms) is E8, a double fault, bounded by the latch-failed row.

### 3.3 First second (out §F)

| Case | Start | Worst |
|---|---|---|
| b0 | any bulk 0 V to peak, any mode, enable at once, source on | 5.002 (C ×0.8, 0.125π, burst 80 ms) |
| b1 | bulk stayed in [16.33 V, peak], any mode | 5.001 (C ×0.8, 0.125π, burst 80 ms) |
| b2 (rev 10) | cold start / return through V_LL: SHED preset, no enable before return + 100 ms; window starts o = 0–100 ms after the return | 16.984 (C ×1.2, 0.375π, burst 99 ms, o 0); no enable in the window: 16.836 |
| **b2 (rev 10b)** | as b2, but no enable before return + **300 ms** (RUN_Q delay min 398 ms; FEN 0.3 is conservative); o = 0–200 ms | **16.842 sampled, ≤ 16.878 with the half-step residual** (C ×1.2, 0.3672π, burst 99.75 ms, o 0) |
| **b3 (rev 10b)** | LINE_Q low < t_full (partial or no delay): bulk never below the 15.94 V floor, enable at any time, no delay credit | **9.865** (C ×1.2, 0.750π, burst 80 ms) |

C ×1.2 and ×0.8, φ_AC k·π/8, burst 40 / 80 / 120 ms, o 0 / 5 / 10 / 20 / 50 / 100 ms (rows 08–15). The b2 C ×1.2 peak was then refined (row 23): φ_AC 22–26 π/64, burst 95–105 ms in 1 ms steps, earliest enable FEN = return + 100 ms. Row 24 repeats it with no enable in the first 2 s (FEN 2.0).

| b2, C ×1.2 | o 0 | o 5 | o 10 | o 20 | o 50 | o 100 |
|---|---|---|---|---|---|---|
| coarse (rows 12, 13) | 16.695 | 11.194 | 6.723 | 5.228 | 4.640 | 4.874 |
| fine, enable at return + 100 ms (row 23) | **16.984** | | | | | |
| fine, no enable (row 24) | **16.836** | | | | | |
| **rev 10b coarse, FEN 0.3 (rows 25, 26)** | **16.545** | 10.957 | 6.309 | 4.630 | 3.784 | 3.723 (o 150: 4.095; o 200: 4.354) |
| **rev 10b fine, FEN 0.3 (rows 28–30)** | **16.842** | | | | | |

Rev 10b C ×0.8 (row 27): o 0 13.899; o 100 / 150 / 200: 3.727 / 4.139 / 4.403. Rev 10b fine grid (rows 28–30): φ_AC 44–52 π/128 × burst 97.00–101.00 ms in 0.25 ms steps, o 0, C ×1.2, FEN 0.3 (153 points).

- **What drives b2.** A 21 dBm burst that coincides with the source return, while the bulk recharges from 0 V (the model starts at 0 V and scores VA_emf, both conservative). The OC branch adds only **+0.148 VA**; the 16.836 VA is the pre-existing baseline inrush, present in every revision (rev 9 reported 16.94 sampled).
- **Rev 10b result (lead ruling).** With the RUN_Q delay no branch enable can occur before return + 398 ms, so the window that contains the return is the baseline inrush. Fine grid maximum **16.842 VA** (0.3672π, burst 99.75 ms). Residuals on that grid: ≤ 0.061 VA per 0.25 ms burst step and ≤ 0.012 VA per π/128 φ_AC step, so the half-step allowance is ≤ 0.030 + 0.006 = 0.036 VA: **≤ 16.878 VA, 22 mVA under the lead's 16.90 target and 122 mVA under 17.** This covers the refined peak region that the coarse grid (π/8, 40 ms burst steps) and rev 10 rows 23 / 24 located; like §3.2 it is a sampled maximum plus a Lipschitz half-step estimate, not a closed proof. The burst cliff between 100 and 101 ms (a discontinuity, where the Lipschitz estimate does not hold) is sampled at 0.25 ms; the maximum sits on its high side at 99.75 ms. Windows starting ≥ 5 ms after the return are ≤ 10.96 VA. The short-dip case b3 (no delay credit) is 9.865 VA.
- **BT1 charge at reset (Q-H1, #9 7720191600).** Every b0–b3 load already bills HOLDCHG 0.176 W (BT1 charging) from t = 0 through REST_RX; no reset inhibit was ever credited, so rev 9's 16.94, rev 10's 16.984 / 16.836 and the 10b 16.878 do not change (§7).
- **Rev 10 as is (history): 16.984 VA sampled, 16 mVA under 17.** Residuals measured on the fine grid are ≤ 0.139 VA per 1 ms of burst phase and ≤ 0.022 VA per π/64 of φ_AC. A half-step allowance (~0.07 VA) therefore **does not certify ≤ 17 VA**. I do not claim a bound for this configuration.
- **FW-AC-RET (rev 10 proposal, now optional, not credited).** After any RUN_ON_AC 0→1, firmware keeps SHED asserted until RUN_ON_AC has been 1 continuously for ≥ 300 ms (restarted by any fall). Every 200 ms window that contains the return then has no branch enable, so it is bounded by row 24: **16.836 VA sampled, ~16.90 with the half-step residual, ≥ 100 mVA under 17**. Windows that start after the return (o ≥ 5 ms) are ≤ 11.2 VA. A builder spot check (calculated, not in CI) at FEN 0.2 / 0.3 / 2.0 gave the same 16.807 at the 0.375π / 100 ms point. DU8's low-line path (100 ms) is unchanged, the D-h gap only gets longer, and no firmware path touches the OC latch. **Cost: a contract CR-1 / DU8 edit at apply and 300 ms more before the display relights after an AC return.** Flagged to the lead and UX.
- **Closed in rev 10b (was [E]):** a line dip below V_LL that does not drop RUN_ON_AC. LL_OK is in LINE_Q, so such a dip restarts the delay (≥ 0.186 ms → ≥ 398 ms, b2) or is shorter than t_full and stays above 15.94 V (b3). Rev 10 text: The bulk takes about 0.2 s to drain and PFB / AC_OK drop RUN_ON_AC within about 63 ms, so it cannot reach 0 V with the branch still enabled, but the minimum bulk voltage while AC_OK = 1 is not yet quantified. Hardware alternative if the lead prefers: a supervisor-type rise delay on RUN_ON_AC into U121 (TPS3808-class, not yet verified), which would also cover state D w.

### 3.4 State D: every enable (UX question 3; out §D)

**Setup:** stage A at 33.0 VAC / 0.5 Ω / C ×0.8 / R_S ×0.95 over enable phase e 0–8 ms, burst phase 0–198 ms, frame phase ψ on 23 points including −1 ms, 0, L_RD ± 1 µs and the W edges; stage B refines the worst point over 24 corners. 21 dBm bursts, no TX cap. Inrush I_OS max for 3 ms. Island peak 311 mW for 8.02 ms per frame. P_CAP outside the gap.

| Variant | Gap | W | Ceiling | VA from 1 s | Margin |
|---|---|---|---|---|---|
| **p** retry enable | ≥ 29.12 s (scored at 0.5 s) | 794 ms | −40 mW | **3.20895** | **+41.1** |
| o retry, rev 9 step (reference) | as p | 794 ms | −20 mW | 3.23069 | +19.3 |
| q retry, no ceiling, hold kept | as p | 794 ms | none | 3.26597 | −16.0 (see below) |
| a no ceiling, no hold (WIN stuck low) | as p | 794 ms | none | 3.26597 | −16.0 (see below) |
| k retry, W at the UX floor | as p | 100 ms | −40 mW | 3.23022 | +19.8 |
| **h** boot / DU8 / AC return, island POR at t_en + 1.30 s | 208 ms | 794 ms | −40 mW | **3.20813** | **+41.9** |
| i island POR at t_en + 1.5 s | 208 ms | 794 ms | −40 mW | 3.20822 | +41.8 |
| j island POR at t_en + 2.0 s | 208 ms | 794 ms | −40 mW | 3.20825 | +41.8 |
| l island POR at t_en + 3.0 s | 208 ms | 794 ms | −40 mW | 3.20837 | +41.6 |
| m FW-DU8-GAP broken | 100 ms | 794 ms | −40 mW | 3.20813 | +41.9 |
| g island POR at t_en + 0.10 s | 208 ms | 794 ms | −40 mW | 3.20895 | +41.1 |
| n S3 broken, island POR at the enable | 208 ms | 794 ms | −40 mW | 3.20895 | +41.1 |
| **y** RUN_ON_AC glitch ≤ 0.5 ms, inrush 0.5 ms (charge bound) | 0.2 ms | 0 | none | **3.20813** | **+41.9** |
| **x** glitch 0.5 ms, inrush 0.5 ms | 0.5 ms | 347 ms | −40 mW | **3.20813** | **+41.9** |
| **u** glitch 1 ms, inrush 1 ms | 1 ms | 656 ms | −40 mW | **3.20813** | **+41.9** |
| **w** glitch 3 ms, full 3 ms inrush | 3 ms | 792 ms | −40 mW | **3.22865** | **+21.3** |
| v x over-billed (full 3 ms inrush after 0.5 ms off) | 0.5 ms | 347 ms | −40 mW | 3.22926 | +20.7 |
| z glitch with U117 clear failed (island on, frames anywhere) | 0.5 ms | 0 | none | 3.21837 | +31.6 |
| **H** rev 10b AC / low-line return: gap = delay min, island POR at t_en + 1.30 s | 398 ms | 794 ms | −40 mW | **3.20813** | **+41.9** |
| 1 rev 10b partial delay (LINE_Q low 0.05–0.1 ms), full 3 ms inrush, island off | 10 ms | 794 ms | −40 mW | 3.22629 | +23.7 |
| 2 as 1 | 30 ms | 794 ms | −40 mW | 3.21454 | +35.5 |
| 3 / 4 / 5 / 6 as 1 | 60 / 100 / 150 / 200 ms | 794 ms | −40 mW | 3.20813 | +41.9 |

- **Design points:** p (retry), h (boot / DU8 / AC return), x / u / w / y (RUN_ON_AC glitches, island off). All are ≤ 3.25 VA. p and h meet the 32 mVA team target (+41.1 / +41.9).
- **Rev 10b effect on D (rows 32, 33).** After the delay, every LINE_Q low ≥ t_full (0.186 ms) gives a gap ≥ 398 ms: **H +41.9 mVA**, the same as h. Gaps between 3 ms and 300 ms now arise only from a 0.05–0.1 ms LINE_Q low that partly discharges C101; they score +23.7 (10 ms), +35.5 (30 ms) and +41.9 (≥ 60 ms). Gaps ≤ 1 ms (y / x / u, +41.9) come from lows < 0.05 ms. **w (3 ms, +21.3 mVA) stays the worst state-D point.** It is still reachable, but only in the 0.05–0.1 ms low band. The lead has accepted it; it is ≤ 3.25 VA.
- **w is under the 32 mVA target (+21.3 mVA)** (accepted by the lead for rev 10b). A 3 ms RUN_ON_AC glitch re-enables with W 792 ms and the full 3 ms I_OS inrush, and its worst point is a frame 500 ms before the enable. It is a supply event, not an enable firmware chooses, and it stays ≤ 3.25 VA. Closing it to 32 mVA needs a deeper ceiling or a RUN_ON_AC minimum off-time; neither is proposed here.
- **q / a (no ceiling) are −16.0 mVA against 3.25 VA.** That is why the ceiling exists. A WIN stuck low is a single fault, scored against 5.1 VA, where it passes; it is also covered by the B bound, which gives the branch no ceiling at all.
- **Glitch inrush.** While U90 is off for t_off the branch draws ≤ I_OS × t_off from its own capacitance, so the extra charge on re-enable is billed as I_OS max for t_off (y, x, u) and for the full 3 ms at t_off ≥ 3 ms (w). v shows the over-billed first-run figure.
- **Sensitivities:** o (−20 mW), q (no ceiling), a (no ceiling, no hold), k (W at the UX floor 100 ms), m (FW-DU8-GAP broken), g / n (RADAR_EN early / at the enable), i / j / l (later island POR), z (U117 clear failed, frames anywhere).

### 3.5 Luminance at the ceiling (UX question 2; out §E)

Minimum panel 4.25 cd/m² per mA.

| Set point | Rest awake 679 mW | Rest max 855 mW |
|---|---|---|
| P_CAP 1.30 W | 267 | 175 |
| −20 mW (rev 9) | 257 | 166 |
| **−40 mW (rev 10)** | **247** | **156** |

- (a) The ceiling lasts only WIN (≤ 1.006 s); the backlight is dark through it in normal sequencing.
- (b) Above V_RES the boost covers the step: no luminance change.
- (c) Line-only never reaches 300 cd/m²; 300 is store-assisted (accepted by UX, #8 7712535192).
- (d) **DU1 / DU8 relight level min(40 cd/m², night cap).**

### 3.6 Store energy by mode (F7; out §S)

| Mode | Bound |
|---|---|
| Enable above V_RES, backlight lit through WIN (already-lit DU8) | step ≤ 41.9 mW / η 0.7 × 1.006 s = **60.2 mJ** |
| DU8 relight at 40 cd/m², per shed, ≤ 816 ms | 107.4 mW × 0.816 s = **87.6 mJ** (η 0.80 included) |
| MCU hang, BL_EN stuck until TPS3430 WDO 1.84 s | 0.2223 J, once; also cut at the STORE_OK fall |
| Store below V_RES (U94 EN low) | **0** |

**Cutoff stack (S5 at end of life, 37.8 F):**

| Term | Value |
|---|---|
| 0.5 J above the 1.02 V cutoff (parts-selection basis) | V ≥ 1.0329 V |
| 0.779 J (DU6 figure) | V ≥ 1.0400 V |
| STORE_OK falling (V_RES 1.06 V, ±1.0 % [E], V_OS 5 mV [verify]) | 1.0444–1.0756 V |
| Rising (+20 mV hysteresis [E]) | ≤ 1.0958 V |
| Energy between 1.02 V and the falling minimum | **0.952 J** (+0.452 J over 0.5 J; +0.173 J over 0.779 J) |
| Drawn after the crossing before U94 EN falls (≤ 10 µs at ≤ 1 W) | 0.010 mJ |
| Firmware read-back | no energy term (hardware gate; the poll only picks the DU1 level) |

Every backlight store debit happens with STORE_OK = 1 and ends in hardware at the falling threshold. The 0.2223 J hang term is no longer a reserve credit; it bounds one hang's debit above V_RES.

## 4. Firmware rules (observe-only)

| Rule | Content | Credited for VA? |
|---|---|---|
| FW-RADAR-S3 | RADAR_EN only after the confirmation (≥ 1.3 s after BRANCH_ON′ rose, OC_OK = 1, no SHED). **A re-enable after a shed is off-by-rule: not counted toward RADAR_FAULT** | state D h (g / n break it) |
| FW-RADAR-WIN rev 10 (companion) | §2.5 rules 1–4; WIN is the only input | state D p (a breaks it) |
| FW-RADAR-BOOT-QUIET | unchanged (≥ 235 ms) | yes |
| FW-DU8-GAP | unchanged (SHED clear ≥ 211 ms after the first SHED read) | state D h (m breaks it) |
| FW-BL-HOLD | on OC_OK = 0: BL_EN low, BL_PWM = 0. After OC_OK = 1 on every poll for 1.3 s and a live session (same screen; touches in the dark discarded; sleep timer paused while dark): fresh BL_EN rise, ramp ≥ 1 s. BL_PWM = 0 during DU8 pulses before the confirmation. **Relight-retrip rules a–e (§2.7, rev 10b):** in an episode no automatic or radar relight, touch only, banner first, ≤ 1 relight per ≥ 29 s | UX only |
| FW-OC-REPORT | count OC_OK 1→0 edges (trips_24h); last_trip_context (time since enable, enable type, BL level, TX, WIN, STORE_OK, relight-retrip flag); HA `display_fault`; episode flag and `relight_held: true`, repair at episode start (§2.7 a, d); "retry timer fault" if OC_OK = 0 > **70 s** (rev 10b); "AC-return delay fault" per R-E5 / R-E6 / R-E6b (RUN_DLY on U123); "sync fault" if Q_B = 0 while OC_OK = 0 right after a set | no |
| FW-CEIL-LOG | WIN high > 1.3 s → diagnostic; the ceiling stays (safe) | no |
| FW-S2A-RATE | ≤ 1 blank per 10 s, then step the BL level down; never > 6 / min | UX only |
| FW-AC-RET (**optional** extra layer, rev 10b) | after RUN_ON_AC 0→1, keep SHED until RUN_ON_AC = 1 continuously ≥ 300 ms (restart on any fall); DU8 low-line path unchanged. Superseded by the hardware RUN_Q delay (§2.11) | **no** (rev 10b credits only RUN_Q) |

No firmware path can clear U124, raise U90 EN while OC_OK = 0 or RUN_Q = 0, or change t_IP or the RUN_Q delay.

## 5. Parts, stock and cost

Stock and prices from Octopart / distributor pages, captured 2026-12-14 PT. Not purchases.

| Ref | Part | Role | Stock / price (USD) | Flag |
|---|---|---|---|---|
| R96 | Vishay WSLP1206R0200DEA 20 mΩ 0.5 % 75 ppm/K | shunt | Mouser 3,990; 1.66 @ 10, 1.33 @ 100 | TCR 75 ppm/K |
| U118 | TI **INA190A3IDCKR** | sense amp (G 100) | DK 10,560; 1.60 @ 10, 1.31 @ 100 | gain error [verify SBOS863] |
| U119, U138 | TI TLV1821DBVR | trip and WIN comparators | DK 5,697; 0.968 / 0.777 | — |
| C96 | Murata **GCM31C5C1H104FA16L** 100 nF C0G 1 % | filter | TME 69; Future 2,000 reel; 1.29 / 0.79 | **thin franchised stock** |
| U142 | TI REF3125AIDBZR (existing BOM line, +1) | dedicated T2 reference | Mouser 89 | **thin franchised stock, now 2 per board** |
| U137 | TI TPL5111DDCR | retry clock | DK 17,118; 0.874 / 0.696 | — |
| R100 | Yageo RT0603BRD0716K9L 16.9 k 0.1 % | R_EXT | Mouser 9,330 | — |
| U139 | SN74LVC1G17DBVR (existing line, +1) | clock Schmitt | DK 735; Mouser 2,039 | thin DK |
| U124, U131, U140 | SN74LVC1G74DCUR (existing line, +3) | latch, BL_HOLD, sync stage | Arrow 1,179 | — |
| U121 / U130 | SN74LVC1G11 / 1G08 (existing lines) | gates | — | — |
| U123 | SN74HC165PWR (+1) | status byte | LCSC 15; alt SN74LV165APWR 6,057 | thin |
| C99 | GRM31C5C1E474JE01L 470 nF C0G 5 % | WIN C | Newark 15,184 | — |
| R101 | TNPW12062M00BEEA 2.00 M 0.1 % | WIN R | Mouser 6,176 | — |
| D22 | BAT54,215 | C99 discharge | Arrow 109 + Avnet reel | thin Arrow |
| Q98, Q99 | BSS138 | ceiling step; BL_PERMIT pull-down | Newark 14,068 | — |
| R97, R98 | RT0603BRD07 107 k / 93.1 k 0.1 % | T2 divider | JLC | — |
| MISC34 | R_F 302 k 0.1 %, WIN 100 k / 174 k 0.1 %, 1 k, pull-ups, 1 × 100 k companion series, R_C 21.5 k 1 %, 330 Ω + 22 pF C0G, 6 × 100 nF | passives | est. 0.11 / 0.07 | estimate |
| RILIM | 76.8 k → 64.9 k 1 % | value change | — | — |
| **U143** (10b) | TI TLV1821DBVR (existing line, +1) | RUN_Q delay comparator | DK 5,697; 0.968 / 0.777 | — |
| **U144, U146** (10b) | SN74LVC1G08 (existing U130 line, +2) | LINE_Q, RUN_Q gates | existing line | — |
| **C101** (10b) | GRM31C5C1E474JE01L 470 nF C0G 5 % (C99 line, +1) | delay C | Newark 15,184 | — |
| **R103, R104** (10b) | TNPW12062M00BEEA 2.00 M 0.1 % (R101 line, +2) | delay R (∥ = 1.00 M) | Mouser 6,176 | — |
| **D24** (10b) | BAT54,215 (D22 line, +1) | fast C101 discharge | Arrow 109 + Avnet reel | **thin Arrow** |
| **R10B-1 MISC36** (10b) | R105 220 Ω 1 %, k divider 100 k / 174 k 0.1 %, RUN_DLY 100 k pull-up, 3 × 100 nF decap | passives | est. 0.04 / 0.03 | estimate |

**Cost** (frozen `bom_totals.py`, variant e, live `bom-v0.csv`; out §C):

| Build | qty 1 | qty 2 | qty 10 | qty 100 | unique ext. | joints / parts |
|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 105 | 191 / 26 |
| rev 9 | +56.37 | +28.18 | +13.99 | +8.44 | 101 | 130 / 23 |
| **rev 10** | **+60.73** | **+30.37** | **+15.98** | **+9.97** | **101** | **134 / 22** |
| **rev 10 − rev 8** | **−1.95** | **−0.98** | **+3.38** | **+3.02** | | |
| rev 10 − rev 9 | +4.36 | +2.18 | +1.99 | +1.53 | | |
| **rev 10b** | **+67.66** | **+33.83** | **+19.15** | **+12.33** | **101** | **170 / 29** |
| **rev 10b − rev 8** | **+4.97** | **+2.48** | **+6.54** | **+5.39** | | |
| rev 10b − rev 10 | +6.92 | +3.46 | +3.17 | +2.36 | | |

The rise over rev 9 is the INA190, the 1 % C96, the second REF3125 and the sync FF, less the removed delay parts. **Rev 10b** adds the RUN_Q delay (§2.11): all new parts are existing BOM lines, so unique external parts stay at 101; the delta over rev 10 is the extra quantity on those lines (TLV1821, 470 nF C0G, 2 × 2.00 M 0.1 %, BAT54, 2 × LVC1G08) plus 36 joints, priced by the frozen `bom_totals.py` (out §C).

## 6. UX conditions → rules and tests

| UX condition | Implementation | Test |
|---|---|---|
| No flash on a retry; light only after the confirmation | BL_HOLD (hardware) + FW-BL-HOLD; U130 | P-OC11 |
| Retry lights only with a live session | FW-BL-HOLD | P-OC11 |
| HA `display_fault`, `trips_24h`, `last_trip_context`; repair at ≥ 3 / 24 h or dark > 10 min | FW-OC-REPORT | P-OC12 |
| **Retry timer fault > 70 s** (UX blocker, rev 10b) | FW-OC-REPORT, E7 | P-OC8, P-OC12 |
| **Relight-retrip rules a–e** (UX §6.5, rev 10b) | FW-BL-HOLD / FW-OC-REPORT (§2.7) | P-OC11 |
| **First light after AC return ≤ 2.0 s incl. delay tolerance** (UX flag 5 a) | RUN_Q delay ≤ 504 ms; total ≤ 1.92 s (§2.11) | P-OC13 |
| **Session rules; sleep timer paused while dark** (UX flag 5 b, c) | FW-BL-HOLD | P-OC11, P-OC13 |
| Presence never `away` during a trip | island not on the latch (§2.4); hold ≤ 1.006 s per enable | RAD-VA9 |
| **Sheds are off by rule** (nit 1) | FW-RADAR-S3 re-enable after a shed not counted toward RADAR_FAULT | RAD-VA9 |
| Ceiling on every enable ≥ 100 ms | WIN ≥ 796 ms (≥ 347 ms after a 0.5 ms glitch) | P-OC10 |
| ≥ 1000-enable soak, 0 trips, release-blocking | P-OC3 | P-OC3 |
| S2a blanks only below V_RES, rate limits | STORE_OK gate + FW-S2A-RATE | P-S2A |
| **DU1 / DU8 level min(40, night cap)** (nit 2) | FW | P-S2A |
| No confirmation → reduced / dark, logged | BL_HOLD + FW-CEIL-LOG | P-OC10 |
| Retry off 29–64 s; ceiling −40 mW (UX flags 1, 2: accepted #8 7719862001) | — | P-OC4, P-OC10 |

## 7. What depends on the store S5 (#9)

**Store-dependent:** V_RES 1.06 V and the STORE_OK threshold / hysteresis; the cutoff stack of §3.6 (EOL capacitance, 1.02 V cutoff); how often the store sits below V_RES (S2a blank frequency); the boost covering the ceiling step above V_RES and its debit; the U94 input range; the hang term.

**BT1 charge at reset (Q-H1, #9 7720191600: BT1 now charges from reset, CHG_INH reset pull-up withdrawn).** No change to any figure here. Every first-second (b0–b3), DP and state-D gap load in rev 9 / 10 / 10b bills REST_RX = REST_MAX + radar AWAKE + plan parts − TXAVG + RX, and REST_MAX = REST_AWAKE + HOLDCHG **0.176 W** (`envelope.py` CHG: I_CHG 50 mA + 20 % × 2.5 V / 0.85), continuously from t = 0, with the branch off as well as on. Nothing credits an inhibit at reset (builder check, calculated: HOLDCHG 0.176, REST_MAX 0.85537 W, REST_RX 1.24513 W). The older `firstsec.py` note "CHG_INH asserted" only says the real boot load is below the bound. Outside this plan, `lowline_dyn.py` (17.5 VAC start-up with "charge paused" reset defaults) and the rework.py boot state E do assume a reset inhibit; the #9 owner should re-check them.

**Store-independent:** T2, the retry circuit, the DP bounds (§3.2, §3.3), WIN, the ceiling and state D. None credits the store.

## 8. Bench rows (to add at apply; none run)

| Row | Procedure | Pass | Stop |
|---|---|---|---|
| P-OC1 trip threshold | load after R96, 1 mA/s from 450 mA; 25 °C and chamber corners | 566.7–596.8 mA | VBUCK < 3.30 V |
| P-OC2 trip time / latch | steps to 1.002 / 1.05 / 1.2 × trip max and I_OS max | one set per step; time within model +10 % | — |
| **P-OC3 soak (release-blocking)** | ≥ 1000 enables per type at the worst corner, max BL, 21 dBm TX, radar running | **0 trips** | any trip |
| **P-OC4 retry timer** | t_IP at −20 / 25 / 70 °C; set phase swept over 100 points per interval plus ±1 µs around the edge (pulse generator synced to DRV), 1000 trials | every off ≥ 29.1 s and ≤ 64.0 s; t_IP 29.1–32.0 s | off < 29 s |
| P-OC5 persistent-fault VA | near / slow / hard / pulsed / extremal faults ≥ 3 retries; sliding 200 ms VA | ≤ 5.1 VA from 1 s; ≤ 17 VA first second | > 5.1 VA |
| P-OC7 RILIM and state D | I_OS at 64.9 k; state D per enable type, real frames and TX | ≤ 3.25 VA | > 3.25 |
| **P-OC8 edge cases** | per §2.3: E2 hold TRIP̅ across 2 edges → no clear; E4 release within ±10 ns of an edge (100 trials) → off ≥ 29 s; E5 SUP_OK dip with TRIP̅ low, both release orders → branch off until boot path; E6 SUP_OK held low → dark; E7 TPL5111 VDD lifted → no retry, "retry timer fault" logged after 70 s and **not** before 64.0 s (no false report on a healthy slow retry); E9 U140 Q forced 0 → "sync fault" logged; E10 U124 Q̅ forced high → branch follows TRIP̅ only (double fault, observe); E12 CLK skew measured < 1 ns; E14 GPIO23 quiet through ROM / bootloader / reset | each as stated | lit branch with OC_OK = 0 |
| P-OC9 R96 drop | 0.70 A and 1.18 A | ≤ 24 mV; V_SYS ≥ 3.176 V | V_SYS < 3.15 V |
| **P-OC10 WIN and ceiling** | W from cold and after 0.5 / 1 / 3 / 10 ms / 1 s off (RUN_ON_AC pulse); step size at the U92 tap; onset; no-confirmation case | W per §2.5; step ≥ 40 mW; onset ≤ 20 µs + settle | W < 100 ms after ≥ 3 ms off |
| **P-OC11 no flash** | persistent and **slow (trip after 2–5 s)** and intermittent faults, 5 retries, awake and asleep; concurrent DU8; MCU reset; hung BL_EN high; photodiode | no light before the confirmation; **relight-retrip rules a–e**: episode start within 60 s, no auto / radar relight in an episode, touch-only after confirmation with banner, ≤ 1 relight per ≥ 29 s, episode survives a new wake session, ends after 10 min held or a cold power-up; repair at once, `relight_held: true` | light before confirmation; auto relight inside an episode |
| P-OC12 reporting | 3 trips in 24 h (time-compressed build); dark > 10 min; E7 / E9 diagnostics; slowest healthy retry (t_IP max, set just after an edge) | HA entities and repair; **retry timer fault at > 70 s only, never on a healthy retry ≤ 64 s** | — |
| **P-OC13 RUN_Q delay (rev 10b)** | RUN_ON_AC and LL_OK pulses of 0.05 / 0.1 / 0.2 / 0.5 / 1 / 10 ms and 1 s; AC return from cold; chatter at V_LL; −20 / 25 / 70 °C; fault inserts R-E5, R-E6, R-E6b, R-E8; photodiode on first light | delay 398–504 ms after ≥ 1 ms low (per §2.11 table for shorter lows); RUN_Q fall ≤ 50 ns after RUN_ON_AC; first light ≤ 2.0 s after AC return; fault inserts reported | U90 EN < 300 ms after a ≥ 1 ms low |
| **P-S2A** | sheds below V_RES; repeated < 10 s; already-lit DU8 above V_RES | blank ≤ 816 ms below; **no blank above**; rate limits; 40 cd/m² | blank above V_RES |
| **RAD-VA9 (release-blocking)** | scope WIN, BRANCH_ON′ and A121 frame current over 100 retries, 100 normal enables, 20 aborted retries, 20 RUN_ON_AC glitches | no frame start while WIN = 1 (except ≤ 50 µs read latency); starts ≥ 1 period apart; held frame starts at WIN fall; presence held, not away; no RADAR_FAULT count after sheds | frame inside a hold |
| IL1–IL4, IL8 | unchanged | as rev 8 | as rev 8 |

## 9. Apply touch list (after approval)

1. **Contract:** §8 / §11a rows for U118 (INA190A3), U119, U121, U123, U124, U130, U131, U137, U138, U139, U140, U142 and the nets TRIP̅, OC_OK, RETRY_CLK, Q_B, WIN, BL_HOLD, STORE_OK; U117 unchanged; §11b DU1 keyed to STORE_OK at min(40, night cap); DU6 ledger text replaced by the hang term; DU5 BUF_LOW → 1.06 V; firmware rules of §4; companion pin (WIN).
   **Rev 10b:** U143 / U144 / U146, C101, R103–R105, D24 and the nets LINE_Q, RUN_DLY, RUN_Q; U121 input RUN_ON_AC → RUN_Q (§8 / §11a); LL_OK tap on U78 [verify net]; RUN_DLY on the U123 spare bit; FW-OC-REPORT 70 s and the AC-return delay fault; relight-retrip rules a–e. FW-AC-RET only if the lead wants the optional layer (CR-1 / DU8 SHED-clear text).
2. **Parts-selection:** §5 rows; stock flags (C96, REF3125 ×2).
3. **BOM:** out §C rows; RILIM; REF3125 qty 2.
4. **`energy-buffer.md`:** BUF_LOW → 1.06 V; note U142.
5. **Bench delta:** §8 rows; delete rev 8 IL5, IL9, IL10 and the rev 8 P-OC4.
6. **Models:** `va_rev10.py` + `vadp.py` are the record; rev 8 / rev 9 sections retire at apply.

## 10. Open items and [verify]

- **First second (rev 10b):** 16.842 VA sampled, ≤ 16.878 with the half-step residual (sampled + Lipschitz estimate over the refined peak, not a closed proof; 22 mVA under 16.90). b3 9.865 VA.
- **Rev 10b [verify]:** the LL_OK net (U78 output before the SHED latch); T_LL (0.1 ms [E]) and the LL_OK rise after an AC return (≤ 50 ms [E]); SCES217 I_I / C_I / t_pd for U144 / U146; the U123 spare bit for RUN_DLY; TLV1821 V_OS / I_B at C101; BAT54 V_F at 15.7 mA (stock thin at Arrow, now 2 per board).
- **State D w (3 ms RUN_ON_AC glitch): +21.3 mVA**, under the 32 mVA target, ≤ 3.25 VA; accepted by the lead. Rev 10b reaches it only through a 0.05–0.1 ms LINE_Q low.
- **Nuisance headroom +7.4 %** (S1 sensitivity +3.6 %). The P-OC3 soak decides.
- **UX (rev 10b):** applied the 70 s retry-timer-fault threshold, relight-retrip rules a–e and the session / sleep-timer rules. First light after an AC return ≤ 1.92 s (delay max 504 ms, < 0.6 s, so no flag). Single-resistor-open fault R-E6b can stretch it to ~2.4 s (reported).
- **INA190A3** gain error and V_OS terms (SBOS863); **TLV1821** t_pd and V_OS; **REF3125** line / load.
- **U92 divider** values (R_C scales); U92 loop settle time.
- **U96** divider and hysteresis for 1.06 V; TLV7011 V_OS.
- **Companion:** spare FT pin; unpowered FT behaviour (DS11453).
- **LVC1G74 t_h** at 3.2–3.45 V (1.2 ns used); CLK skew layout rule.
- **Stock:** C96 (TME 69 / Future reel), REF3125 (Mouser 89, now 2 per board), 1G17 at Digi-Key, BAT54 at Arrow, HC165 at LCSC. Nothing ordered.
- **Not covered:** none of this is measured, and it is not an electrical-safety claim.
