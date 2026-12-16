# CR-3 H-VA-FAULT plan rev 9: hardware auto-retry OC latch, store-gated degraded session, confirmed radar enable, enable-window ceiling

**Status: plan, not applied; awaiting review (parts reviewer and UX).**
Rev 9 replaces the rev 8 design (9f6acbc) entirely. It is built on the lead ruling #8 7708897687, Stefan's decision of 2026-12-14 10:03 PT: **S1r + S2a + S3 + the −20 mW ceiling**. The ruling closed the rev 8 patch line (S0).

Nothing in the interface contract, parts-selection, the BOM or the bench delta changes until the lead approves this plan.

Every number comes from `hardware/power/va_rev9.py`. That script reuses `va_fault_plan.py` (VF) and `va_simplify.py` (VS) unchanged. The output is in `hardware/power/va_rev9.out.md`, from run [49377517905](https://github.com/sslivins/thermostat/actions/runs/49377517905) at commit 75aa7ac. **These are calculations, not measurements.**

- **Where the models ran.** builder.mi was unreachable from this agent (ssh timeout to 192.168.1.199, 2026-12-14). The runs moved to GitHub Actions in a new workflow, `.github/workflows/power-models.yml`: Python 3.12.8, stdlib only, push-triggered on this branch. **Flag:** this is a CI addition.
- **Rulings applied:**
  - #8 7708897687: basis; pure-hardware retry; a persistent-fault proof; the UX conditions; UX questions (1)–(3); stay store-agnostic.
  - #8 7679578140: O2, an averaged OC trip on the display branch.
  - Q-R18 (#8 7681802664): an S31 ordering error is a single fault.
  - The single-fault margin ruling is unchanged.
- **Inputs read:**
  - the simplification study (`docs/studies/va-fault-simplify.md` @ 22e04ba, #8 7696008753);
  - UX #8 7696075664 (ux-wake-buffer v1.11 §6.2 @ 1d591b3);
  - the rev 8 return #8 7693656043.
- **Earlier revisions:**
  - rev 1 4f04e02; rev 2 3e8e12a; rev 3 f0c03bf; rev 4 76f04da / fa7e821;
  - rev 5 1d4b524; rev 6 61537a2; rev 7 ed7cf8a; rev 8 9f6acbc.

  Rev 8 text, including its answers to earlier returns, is in git history.
- **Baseline:** branch `hw/cr3-radar` (CR-3 apply r3, contract v0.9-draft).

**H-VA-FAULT stays open** until the bench rows in §8 pass. P-CAP3-R and the Gate 2b holds are unchanged.

## 0. Answers

### 0.1 Lead ruling #8 7708897687

| Ruling item | Rev 9 answer | Where |
|---|---|---|
| S1r: the display recovers by itself, about 30–60 s | U137 TPL5111 timer, **t_IP 29.12 / 30.55 / 32.00 s** (min / nom / max). It clocks the OC latch clear through a delay. Retry period = t_IP. | §2.2, §2.3 |
| Retry is pure hardware: no CLR_ARM, no poll-clocked clear, no firmware retry counters | The clear sources are only the TPL5111 edge and the existing U3 SUP_OK power-up clear. No GPIO, I²C or poll edge reaches U124. Removed: U127 PCA9536, U125, U126, U128, U129, U132, U133, U134, U135, U136, U120, C97, C98, Q97, the FW-UI-LOCK states and the retry counters. Firmware only reads status: OC_OK, WIN, BL_HOLD and STORE_OK on the U123 byte. | §2.2, §2.9, §5 |
| Persistent-fault retry ≤ 5.1 VA in every sliding 200 ms window from 1 s, worst case; state the retry period and on-time | **Worst 5.085 VA** (limit 5.1). 28 fault shapes × 2 onset phases × 24 corners, with retry edges swept from 0.5 ms to 300 ms after the set, every 1 ms, and from rest. Retry period t_IP ≥ 29.12 s. On-time per retry = enable to set, as simulated: the fault itself sets it. The worst case is a sub-trip fault that never sets (on-time unbounded, 5.085 VA). First second 16.94 VA (limit 17). | §3.2, §3.3 |
| UX conditions | All mapped to hardware or firmware rules, plus release-blocking bench rows. | §6, §8 |
| UX (1): radar on BRANCH_ON? | **The radar island is already decoupled from the display latch.** Contract U117 CLR̅ = BRANCH_ON (= ¬SHED ∧ RUN_ON_AC), not BRANCH_ON′, and rev 9 keeps it that way. An OC trip turns off U90 but not the island, so presence keeps running through trips and retries. The only presence effect is frame **holds** (output held, not absent): ≤ D_EN max + WIN max = **2.07 s per retry**, and ≤ WIN max 1.01 s at each normal enable. Sheds (low line, AC loss) clear the island as today; RADAR_EN then waits for the confirmation (S3). | §2.4, §6 |
| UX (2): cd/m² at the ceiling vs the 300 floor | In normal sequencing the ceiling never meets a lit backlight: it lasts WIN ≤ 1.006 s, and the backlight is dark until the ≥ 1.3 s confirmation. Above V_RES the store boost covers the 20 mW, so luminance is unchanged. Line-only, minimum panel: P_CAP gives 267 / 175 cd/m² (awake / max rest); the ceiling gives **257 / 166**. Line-only never reaches 300, ceiling or not. 300 cd/m² is a store-assisted level. Below V_RES the DU1 level is 45 cd/m², well under the line capacity. | §3.5 |
| UX (3): margin with the ceiling on every enable | State D, VA from 1 s (limit 3.25): retry enable **3.20803 (+42.0 mVA)**; boot / DU8 / AC-return enable **3.20868 (+41.3 mVA)**. Sensitivities in §3.4. | §3.4 |
| Store-agnostic; what depends on S5 | The retry proof, T2 window, WIN, D_EN and state D do not credit the store. The S5-dependent items are listed in §7. | §7 |

### 0.2 Rev 8 return #8 7693656043 (closed by removal)

| # | Finding | Rev 9 disposition |
|---|---|---|
| F1 | A Wi-Fi cap invalidation does not revoke an armed U90 enable | **Eliminated.** There is no Wi-Fi TX cap (FW-WIFI-TXCAP-WIN is withdrawn) and no firmware-armed U90 edge. State D is met at 21 dBm with no cap (§3.4). |
| F2 | The post-dip clear near T_UP is not bounded | **Eliminated.** There is no T_off timer, T_UP, STAT_LD clear or FORCE. A supply dip clears U124 only through U3 SUP_OK (≥ 300 ms delay), with SHED asserted. |
| F3 | A pre-debit crossing the STARVE cap can renew the one-shot | **Eliminated.** There is no U132 one-shot, no DU6 ledger and no STARVE. Under S2a the store never drives the backlight below V_RES. |
| F4 | SUPPLY_WAIT can wait for a SHED clear it never issues | **Eliminated.** There is no SUPPLY_WAIT state. Recovery after a supply loss is the existing DU8 / boot path. |

The rev 5–7 findings belong to the same three families (latch clear races, DU6 ledgers, Wi-Fi cap). The study §1 shows they are removed with them.

## 1. Summary

| Item | Rev 9 result (calculated) | Requirement |
|---|---|---|
| Trip current (min / nom / max) | **583.1 / 602.6 / 622.8 mA**, no hysteresis (release = trip) | above the normal peak; max ≤ rev 8 622.8 |
| Filter τ (min / nom / max) | **28.61 / 30.20 / 31.79 ms** (R_F 302 k 0.1 % × C96 100 nF C0G) | averages TX bursts and inrush |
| Nuisance headroom (worst legal filtered peak 531.9 mA at τ min) | **+9.6 %** (rev 8 +5.7 %). Sensitivity S1 552.5 mA +5.5 %, stress S2 519.4 mA +12.3 %. | > 0; UX soak gate §8 |
| Retry period | **t_IP 29.12 / 30.55 / 32.00 s** | about 30–60 s |
| Retry clock delay D_EN after the DRV rise | **376 / 680 / 1059 ms** (min / nom / max) | ≥ 208 ms (200 ms window + 8 ms frame) |
| Persistent fault with the retry, from 1 s | **5.085 VA** worst (all variants); retry from rest 4.952; double fault 5.341 (not scored) | ≤ 5.1 VA |
| First second, single fault with retry clocks | **16.94 VA** | ≤ 17 VA |
| State D, retry enable | **3.20803 VA (+42.0 mVA)** | ≤ 3.25 VA, team target ≥ 32 mVA |
| State D, boot / DU8 / AC-return enable | **3.20868 VA (+41.3 mVA)** | as above |
| WIN (ceiling and frame hold) | **796 / 947 / 1006 ms** | ≥ 100 ms (UX); < 1.3 s confirmation |
| Line-only cd/m² at the ceiling (min panel) | **257 / 166** (P_CAP 267 / 175) | 300 is a store-assisted level (§3.5) |
| Cost Δ per unit (qty 1 / 2 / 10 / 100) | **+56.37 / +28.18 / +13.99 / +8.44 USD** against the frozen baseline. **Δ vs rev 8: −6.32 / −3.16 / +1.38 / +1.49 USD**. | — |
| Unique extended parts | 90 → **101** (rev 8: 105) | — |
| New S31 pins | **none** (status on the existing 165 chain). Companion: 3 FT inputs (WIN, DRV, OC_OK) [verify spare pins] | none |

## 2. Circuit

### 2.1 Sense and trip (T2)

```
LMR38020 out ──R96 20 mΩ 0.5 %── VBUCK (all loads: U90 branch, radar island, rest)
R96 ──U118 INA186A3 (100 V/V)──R_F 302 k 0.1 %──┬── U119 TLV1821 IN−
                                                 C96 100 nF C0G 5 %
U8 REF3125 2.500 V ──54.9 k──┬──51.1 k── GND      (0.1 % E96 pair, R97/R98)
                              └── U119 IN+  (V_TH 1.2052 V)
U119 out (open drain, 10 k to V_SYS) = TRIP̅  (low while the averaged current is above the trip)
```

- **Same independence argument as rev 1.** R96 senses the total VBUCK current, and O2 shares no part with the §17.2 single-fault list.
- **Changes from rev 8:**
  - TLV4041R5 + 715 k / 523 k becomes a TLV1821 with the REF3125 divider;
  - R96 goes from 1 % to **WSLP1206R0200DEA, 0.5 % 75 ppm/K**;
  - the filter is a series R_F into C96 (τ = R_F·C), with no divider.
- **Error terms** (out §T):

  | Term | Value |
  |---|---|
  | R96 | ±0.988 % (0.5 % + 75 ppm/K × 65 K) |
  | INA186 gain | ±1.0 %; V_OS ±50 µV |
  | REF3125 | ±0.33 % |
  | Divider | ±0.2 % |
  | TLV1821 V_OS | 4 mV |
  | I_B·R_F | 0.36 mV |

- The divider is the highest E96 pair whose trip max stays at or below the rev 8 trip max, so every rev 8 VA result at trip max carries over.
- TLV1821 has no hysteresis, so the model uses release = trip. That is the earliest release, which is conservative for the retry. The latch, not hysteresis, makes each trip a single event.

### 2.2 OC latch and the hardware retry timer

```
U124 SN74LVC1G74:  PRE̅ = TRIP̅ (U119)      CLR̅ = SUP_OK (existing U3 TPS389001, ≥ 300 ms delay)
                   D = GND                 CLK = RETRY_CLK (§2.3)
                   Q̅ = OC_OK               Q = OC_TRIPPED → TPL5111 DONE, U131 PRE̅ path (§2.6)
U121 SN74LVC1G11:  BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ TRIP̅   → U90 EN, throttle zero
U137 TPL5111DDCR:  timer mode (EN/ONE_SHOT = VDD), R_EXT R100 16.9 k 0.1 % 25 ppm/K, VDD = V_SYS,
                   DONE = U124 Q, DRV → retry delay (§2.3)
```

- **Set.** TRIP̅ low presets Q = 1, so OC_OK = 0 and U90 turns off through U121. The direct TRIP̅ input to U121 turns U90 off even if U124 fails, but the model does not credit it.
- **Clear (retry).** A rising RETRY_CLK clocks D = 0 in, so OC_OK = 1, but only if TRIP̅ has gone high: a preset held low dominates the clock. There is no firmware path to CLK, PRE̅ or CLR̅.
- **Power-up.** SUP_OK low clears U124 (OC_OK = 1). The branch is still off, because SHED is the reset default. This is the existing cold-boot path.
- **SUP_OK stuck low** (U3 fault). PRE̅ and CLR̅ are then both low, so Q = Q̅ = H and only the direct TRIP̅ input of U121 gates the branch. That is the "clear as soon as TRIP falls" behaviour, which variant V3 of the retry proof covers: 5.085 VA from 1 s, 16.94 VA first second. Bench P-OC8 injects it.
- **TPL5111** (SNAS659B, timer mode).
  - DRV is high from the start of each interval for t_IP − 50 ms, then low for the last 50 ms.
  - A DONE low-to-high transition drives DRV low for the rest of the interval (§7.3.2). Only the first DONE per interval is processed, and the interval itself does not change.
  - **DONE = U124 Q**: every set ends DRV for that interval (§2.3 explains why).
  - **t_IP tolerance** (out §W): R_EXT ±0.26 %, setting ±0.60 %, oscillator ±0.50 %, temperature 400 ppm/K × 65 K ±2.60 %, supply ±0.08 %, life ±0.24 %. Linear sum ±4.02 %, giving **29.12 / 30.55 / 32.00 s**.
  - The first DRV edge comes ≤ 120 ms after the TPL5111 power-up, while SUP_OK still holds U124 clear and SHED is asserted.

### 2.3 Retry clock delay and the DONE reset (state-D causality)

```
TPL5111 DRV ──R102 2.00 M 0.1 % (= R101 MPN)──┬── U139 SN74LVC1G17 (Schmitt) ── RETRY_CLK → U124 CLK
          └──◄─ D23 BAT54 (fast reset) ────────┤
                                               C100 470 nF C0G 5 % (= C99 MPN)
```

- **What the delay does.** The clear, and with it the U90 enable, happens D_EN after each DRV rise:
  - **D_EN = 376 / 680 / 1059 ms** (min / nom / max; out §W);
  - VT+ 1.40–2.10 V [verify SCES351 at 3.3 V; the BOM U38 row gives 1.48–1.92 V at 3.0 V];
  - C ±5 % + 30 ppm/K;
  - residual ≤ 0.32 V after a reset through BAT54.
- **What DONE adds.** A set (Q↑ → DONE) pulls DRV low for the rest of the interval, which discharges C100 through D23. So:
  - a trip at any time before the delayed edge cancels that interval's clock;
  - a trip in the last 50 ms (DRV already low) leaves C100 discharged;
  - **every retry enable comes ≥ D_EN min = 376 ms after the set that preceded it.** The branch is therefore off for at least 376 ms before every retry enable. That is more than the 200 ms window, so the enable's 200 ms window does not contain branch load at P_CAP (state D, §3.4).
  - Without DONE, a set in the D_EN interval could be followed by a clear within milliseconds. Variant s in §3.4 scores that DONE-failed case.
- **Companion frame pre-hold.** The companion reads DRV, OC_OK and WIN on three FT inputs through 100 k series resistors [verify DS11453 injection and spare pins]. Its rule is FW-RADAR-WIN, rev 9:
  - **no frame start while (OC_OK = 0 ∧ DRV = 1) or WIN = 1**;
  - **a held frame starts at WIN fall and re-phases the schedule: frame starts are always ≥ 1 frame period apart** (FW-FR-SPACING). Without it, a frame deferred to WIN fall can be followed by the next fixed-phase frame a few ms later. That double frame was the worst case of the first rev 9 run (14.0 mVA at b0ee4bc, ψ −200 ms against W 796 ms);
  - DRV rises ≥ D_EN min before the retry enable, so frames are held ≥ 376 ms before it and through WIN after it;
  - **hold per retry ≤ D_EN max + WIN max = 2.07 s.** Under a persistent fault DRV is high for only about D_EN per interval, because DONE ends it at the re-trip.
  - This rule is firmware. If it fails, state D falls to the frames-anywhere row of §3.4. The bench covers it (RAD-VA9).

### 2.4 Radar island: decoupled from the OC latch (UX question 1)

- The contract (§8, U117 row) has **U117 CLR̅ = BRANCH_ON**, D = PRE̅ = V_SYS and CLK = RADAR_EN (GPIO56). Rev 8 planned to move CLR̅ to BRANCH_ON′; **rev 9 keeps the contract wiring.**
- An OC trip therefore leaves the radar island powered. Presence keeps running through trips and retries, apart from the held frames in §2.3 and §2.5. The island stays on VBUCK, upstream of R96, so its current is inside the trip sense. The A proof bills it through every trip.
- **S3 (confirmed radar enable).** A shed (low line, AC loss, boot) clears U117. Only a fresh RADAR_EN edge powers the island again. Firmware raises RADAR_EN only after the branch has held through the confirmation window, ≥ 1.3 s after the enable; this is FW-RADAR-S3. FW-RADAR-BOOT-QUIET (≥ 235 ms after the island power-up) is unchanged.
- The island power-up therefore never shares a 200 ms window with the U90 inrush (variant h). Variants g and n score early-RADAR_EN sensitivities.
- No new parts: the decoupling exists already.

### 2.5 WIN: enable-window ceiling and frame hold (S3, UX "reduced ceiling on every enable ≥ 100 ms")

```
U138 TLV1821 (open drain, 100 k pull-up to BRANCH_ON′) = WIN
  IN+ = 0.635 × BRANCH_ON′ (100 k / 174 k 0.1 %)
  IN− = C99 470 nF C0G charged from BRANCH_ON′ via R101 2.00 M 0.1 %;
        D22 BAT54 + 1 k discharge it when BRANCH_ON′ falls
WIN → Q98 BSS138 → R_C on the U92 throttle set-point tap (−1.75 % nominal, ≥ 20 mW)
WIN → companion FT input; WIN → U123 status bit
```

- **WIN is high from every U90 enable**, whatever the cause: boot, DU8, AC return or retry. It lasts **796 ms** min (re-enable after ≥ 10 ms off), 947 ms nominal (from cold) and 1006 ms max.
- While WIN is high:
  - the throttle ceiling is P_CAP − ≥ 20 mW;
  - the companion starts no frame.
- WIN max < the 1.3 s confirmation, so WIN never delays the backlight.
- A re-enable < 10 ms after a fall can leave residual charge on C99 and shorten WIN [verify on the bench; P-OC10]. The retry path cannot do this (off ≥ 376 ms). DU8 cannot either (FW-DU8-GAP ≥ 208 ms).
- **Cost-down option, not taken.** 1 % R and an X7R C would do, because only 100 ms ≤ WIN ≤ 1.3 s matters. Keeping the 0.1 % / C0G parts lets R102 / C100 reuse the same MPNs.

### 2.6 BL_HOLD: no backlight flash on a retry (UX condition 1)

- **U131 SN74LVC1G74** (rev 8 had it as the STARVE latch; rev 9 repurposes it):
  - PRE̅ = OC_OK, D = GND, CLK = BL_EN (raw);
  - Q = BL_HOLD → **Q99 BSS138** pulls BL_PERMIT low.
- While tripped, BL_HOLD = 1. After a retry clears OC_OK, BL_HOLD stays 1 until firmware makes a **fresh BL_EN rising edge**. Firmware does that only after the confirmation, and only if a session is live (§6).
- So a retry into a persistent fault, which re-trips within milliseconds, can never light the LED, even if firmware is hung with BL_EN high. U130 CTRL = BL_PWM ∧ BL_EN_out still cuts the LED directly.
- BL_HOLD is UX-only and earns no VA credit.
- The rev 8 BL_PERMIT node is unchanged (10 k pull-up, 47 k pull-down, companion pin, Q99), apart from Q99's gate moving from U124 Q to BL_HOLD. BL_HOLD is a superset: it is high whenever Q is.
- **DU8 interaction.** The DU8 SHED clear uses a raw BL_EN↑. While the backlight is held dark after a retry, firmware keeps BL_PWM = 0 during any DU8 pulse, so the BL_HOLD clear it causes cannot light the LED (FW-BL-HOLD).

### 2.7 S2a: the store never drives the backlight below V_RES

- The existing **U96 TLV7011** BUF_LOW comparator is re-thresholded to **V_RES 1.06 V, with hysteresis** [verify the U96 divider values and the hysteresis resistor]. It already disables the U94 store boost. Rev 9 changes its threshold only and routes its output to a U123 status bit as STORE_OK. **Zero new parts.**
- Below V_RES the backlight runs from the line only. A shed then blanks it until the DU8 re-arm: ≤ 373 ms clean, ≤ 816 ms worst. Above V_RES, DU8 "no blank" is unchanged.
- DU1 entry is keyed to STORE_OK = 0, as read by firmware. That removes the per-session DU6 ledgers, STARVE, IL5 and FW-POLL-LEDGER. The 0.779 J DU6 reserve keeps only its hang role: the TPS3430 WDO bound of 0.2223 J, once.
- **Inconsistency to resolve at apply.** BUF_LOW is 1.10 V in contract DU5 but 1.00 V in `energy-buffer.md`. Rev 9 sets 1.06 V = V_RES and both documents change to match.
- **Alternative, priced only:** a separate STORE_OK comparator (U140 TLV1821) leaving BUF_LOW alone (§5).

### 2.8 Status (observe only)

- U123 (third SN74HC165, the far end of the existing chain) carries **OC_OK, WIN, BL_HOLD, STORE_OK and TRIP̅** (raw), plus spare bits.
- The STAT_LD poll only reads, and nothing on the latch depends on it.
- **Trip count.** OC_OK stays 0 for ≥ D_EN min after any set, so every trip is visible to polls at ≤ 20 ms.

### 2.9 Removed from rev 8

| Removed | Was for |
|---|---|
| U127 PCA9536 (UI_ALLOW, STARVE_CLR̅, CLR_ARM, TRIP_SEEN_CLR̅) | firmware clear, lock and witness control |
| U125 NOR, U126 NAND3, U128 NOR, U129 OR, U133 1G14, U134 2G08 | level-set clear, FORCE, poll-clocked clear, supply preset |
| U132 1G123 + C98 | poll one-shot / reset inhibit |
| U135, U136 1G74 | TRIP_SEEN and SUPPLY_SEEN witnesses |
| U120 TLV4041 + C97, R_T, R_D, Q97 | T_off timer |
| Firmware: FW-UI-LOCK (READY / ARMING / LOCKED / STUCK_OFF / SUPPLY_WAIT), retry counters, status byte 3, FW-WIFI-TXCAP-WIN, FW-POLL-LEDGER, DU6 ledgers / STARVE / IL5, P-OC8 pin-quiet for STAT_LD / CLR_ARM | — |

**Kept:**
- R96 (MPN changed), U118, U119 (MPN changed), C96, U121, U123, U124, U130, U131 (repurposed), Q99;
- RILIM 64.9 k (I_OS 360 / 406 / 459 mA);
- the BL_PERMIT interlock (IL1–IL4, IL8);
- FW-RADAR-BOOT-QUIET and FW-DU8-GAP.

**Pin-quiet.** P-OC8 pin-quiet is still needed for GPIO23 BL_EN, because DU8 and BL_HOLD clock on it. STAT_LD no longer clocks anything.

## 3. Behaviour

### 3.1 No nuisance trip (out §T)

- **Worst legal normal filtered peak at τ min: 531.9 mA.** This is the inrush separated from the bursts and swept; it is 526.6 mA with the inrush on a block start. Against trip min 583.1 mA that is **+9.6 %** headroom.
  - Sensitivity S1 (every throttle settle 19 ms): 552.5 mA, +5.5 %.
  - Stress S2: 519.4 mA, +12.3 %.
- **What the ruling asks.** The study's ≥ 15 % aim was an S1 (latch-forever) criterion, and S1 is out. The ruling does not set a headroom number. It sets the release-blocking ≥ 1000-enable soak with 0 trips (P-OC3).
- **What a nuisance trip costs under S1r.** The display returns in ≤ t_IP + D_EN max + 1.3 s ≈ 34.4 s. Presence keeps running throughout.

### 3.2 Persistent single fault with the retry, VA from 1 s (out §A)

**Setup:**
- trip max 622.8 mA, release = trip, τ max 31.79 ms;
- the branch goes off 3 ms after the set and on at once after a clear;
- the enable is credited only through Q;
- the fault is any branch load up to I_OS max 459 mA. BL_HOLD and the dark backlight are not credited;
- the radar island is on VBUCK through the trips;
- 28 fault shapes (VS shapes_for at the rev 9 trip) × 2 onset phases × 24 corners.

| Variant | Retry clock | Sets | Worst VA from 1 s |
|---|---|---|---|
| base | none in the run (latch) | 1 | **5.085** (extremal 0.9999 TX+RAD) |
| V1 | one edge 0.5 / 2 / 5 / 20 / 100 / 300 ms after the first set (P ≥ 28 s: one edge per run) | 1–2 | **5.085** at every offset |
| V2 | retry from rest: tripped ≥ 1.2 s, edge at +0 / +5 / +100 ms | 1 | 4.882 / **4.952** / 4.611 |
| V3 | edge every 1 ms (TPL5111 or SUP_OK fault: clear as soon as TRIP̅ rises) | 349 | **5.085** |
| V4 | late set 10 ms, edge 20 ms after the set | 2 | **5.085** |
| V4d | double fault: late set + edge every 1 ms | 119 | 5.341 (not scored) |

- **Period and on-time used.**
  - Retry period = t_IP, **≥ 29.12 s**.
  - On-time per retry = from the enable to the next set, taken from the simulation rather than assumed.
  - The worst case (5.085 VA) is the extremal fault just under trip max. It **never** sets, so its on-time is unbounded and the retry does not matter. Every fault that does set gives the same or lower VA.
- **V1 and V3 cover edges at any phase.** DONE makes edges < D_EN min after a set impossible in practice, so V1 at 0.5–300 ms and V3 are stricter than the design.

### 3.3 First second (out §F)

| Shape | Clock | First second | From 1 s |
|---|---|---|---|
| hard | every 1 ms (V3) | **16.94** | 4.943 |
| hard | edges at 0.3 s / 0.6 s | 16.67 / 16.74 | 3.695 |
| extremal | every 1 ms | 16.91 | 4.831 |
| extremal | edges at 0.3 s / 0.6 s | 16.65 / 16.71 | 3.695 |

**Worst 16.94 VA** (limit 17.0). The fault runs from the event, and the power-up hold is not credited.

### 3.4 State D: every enable with the ceiling (UX question 3; out §D)

**Setup:**
- 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 (stage A); neighbours × 24 corners (stage B);
- enable phase e 0–8 ms; burst phase τ 0–198 ms;
- frame phase ψ on 24 points, including the hold edges;
- **21 dBm bursts, no TX cap**; inrush I_OS max for 3 ms;
- island peak 311 mW for 8.02 ms per frame, with the throttle not credited;
- load at P_CAP outside the branch-off gap, and at the rest load REST_RX inside it.

| Variant | Gap before EN | Ceiling / WIN hold / pre-hold | VA from 1 s | Margin |
|---|---|---|---|---|
| Variant | Branch-off gap before the enable | Ceiling / WIN hold / pre-hold | Worst VA from 1 s | Margin to 3.25 |
|---|---|---|---|---|
| a: reference (frames anywhere) | 0 | no / no / no | 3.27152 | −21.5 mVA (fails) |
| **p: rev 9 retry enable** | **376 ms (D_EN min, DONE = Q)** | **yes / yes / 376 ms** | **3.20803** | **+42.0 mVA** |
| q: p without the ceiling | 376 ms | no / yes / 376 ms | 3.23347 | +16.5 mVA |
| s: p with the DONE path failed | 0 | yes / yes / 376 ms | 3.23242 | +17.6 mVA |
| r: pre-hold and gap 210 ms | 210 ms | yes / yes / 210 ms | 3.20817 | +41.8 mVA |
| k: W at the UX floor 100 ms (sensitivity; W min is 796 ms in hardware) | 376 ms | yes / yes / 376 ms | 3.24015 | +9.8 mVA |
| **h: rev 9 boot / DU8 / AC-return enable (island POR at +1.30 s)** | **208 ms (FW-DU8-GAP)** | **yes / yes / —** | **3.20868** | **+41.3 mVA** |
| m: h with FW-DU8-GAP broken (100 ms) | 100 ms | yes / yes / — | 3.20868 | +41.3 mVA |
| g: h with RADAR_EN early (island POR +0.10 s) | 208 ms | yes / yes / — | 3.20825 | +41.8 mVA |
| n: h with S3 broken (island POR at the enable) | 208 ms | yes / yes / — | 3.20828 | +41.7 mVA |

**Reading the table:**

- **Retry enable (p).** DONE makes the branch-off gap ≥ D_EN min, and the companion holds frames over the same span. Margin +42.0 mVA.
- **Boot / DU8 / AC-return enable (h).** The shed cleared U117, and RADAR_EN comes only after the confirmation. The gap is FW-DU8-GAP for DU8; boot and AC return are off much longer. Margin +41.3 mVA.
- **Sensitivities:**
  - without the ceiling (q);
  - DONE failed (s);
  - the 200 ms-plus-frame minimum hold (r);
  - WIN at the UX floor (k);
  - FW-DU8-GAP broken (m);
  - RADAR_EN early or at the enable (g, n);
  - the gap-0 / no-hold reference (a).
- **Note on the model.** These numbers differ from the study's +48.8 mVA (S3 + ceiling). The study lowered the cap for the whole run. Rev 9 lowers it only during WIN, and adds the decoupled island's frames at any phase.

### 3.5 Luminance at the ceiling (UX question 2; out §E)

Line-only means the store is below V_RES, or there is no store. The minimum panel gives 4.25 cd/m² per mA (595 cd/m² at 140 mA); 300 cd/m² needs 70.6 mA.

| Set point | Rest | LED mA | cd/m² (min panel) |
|---|---|---|---|
| P_CAP 1.30 W | awake 679 mW | 62.7 | 267 |
| P_CAP 1.30 W | max 855 mW | 41.2 | 175 |
| **ceiling −20 mW** | awake | 60.4 | **257** |
| **ceiling −20 mW** | max | 39.0 | **166** |
| ceiling −22.75 mW (nominal 1.75 %) | awake / max | 60.1 / 38.7 | 256 / 164 |

**For UX:**
- (a) The ceiling lasts only WIN (≤ 1.006 s), and the backlight is dark through it in normal sequencing. The rise comes after the ≥ 1.3 s confirmation and ramps over ≥ 1 s (UX).
- (b) Above V_RES the boost supplies the deficit, so luminance is unchanged and the store pays ≤ 20 mW × 1.006 s ≈ 20 mJ.
- (c) Line-only cannot reach 300 cd/m² with or without the ceiling (267 at best). The 300 floor is met only store-assisted, which is unchanged from P-BUF1.
- (d) Below V_RES, DU1 holds 45 cd/m².
- Net: the ceiling has no visible luminance cost. The question does not come back to UX unless UX wants the line-only figures reconsidered.

### 3.6 Store

- No rev 9 VA result credits the store.
- Store energy per enable ≤ 20 mJ (ceiling).
- S2a removes the DU6 per-session ledgers. DU2, DU3, DU5, DU7 and DU8 stay.

## 4. Firmware rules (observe-only)

| Rule | Content | Credited for VA? |
|---|---|---|
| FW-RADAR-S3 | RADAR_EN rises only after the branch has held for the confirmation, ≥ 1.3 s after BRANCH_ON′ rose (OC_OK = 1, no SHED) | state D variant h (g / n show the effect of breaking it) |
| FW-RADAR-WIN (companion) | no frame start while WIN = 1, or while OC_OK = 0 ∧ DRV = 1; a running frame completes; a held frame starts at WIN fall and re-phases the schedule (FW-FR-SPACING: frame starts ≥ 1 period apart) | state D p (gap-only rows show the effect of breaking it) |
| FW-RADAR-BOOT-QUIET | unchanged (≥ 235 ms) | yes (as rev 8) |
| FW-DU8-GAP | unchanged: the SHED clear ≥ 211 ms after the first poll that read SHED = 1 | state D h (m shows the effect of breaking it) |
| FW-BL-HOLD | on OC_OK = 0: BL_EN low, BL_PWM = 0. After OC_OK = 1 has held through the confirmation: raise BL_EN only if the session is live (UX B2), then ramp over ≥ 1 s | UX only |
| FW-OC-REPORT | count OC_OK 1→0 edges (trips_24h); log last_trip_context = time since the last enable, enable type, BL level, TX state, WIN, STORE_OK; HA `display_fault` (cause `display_overcurrent`) | no |
| FW-CEIL-LOG | WIN never seen to fall (stuck) → diagnostic; the backlight stays at the reduced level (fail-safe) | no |

No firmware path can clear U124, raise U90 EN while OC_OK = 0, or change t_IP.

## 5. Parts, stock and cost

Stock and prices are from Octopart, captured 2026-12-14 PT. They are not purchases.

| Ref | Part | Role | Stock / price 1 / 10 / 100 (USD) | Flag |
|---|---|---|---|---|
| R96 | Vishay **WSLP1206R0200DEA** 20 mΩ 0.5 % 75 ppm/K | shunt | Mouser 3,990 @ 2.38 / 1.66 / 1.33 | TCR 75 ppm/K (not 50); R90 could share it, flagged for #6 |
| U118 | TI INA186A3IDCKR | sense amp | unchanged (JLC 0.62 / 0.55; LCSC 429, thin) | thin LCSC |
| U119, U138 | TI **TLV1821DBVR** (open drain) | trip and WIN comparators | DK 5,697 @ 1.33 / 0.968 / 0.777 | — |
| U137 | TI **TPL5111DDCR** | retry timer | DK 17,118 @ 1.21 / 0.874 / 0.698; Mouser 22,879 | — |
| R100 | Yageo RT0603BRD0716K9L 16.9 k 0.1 % 25 ppm | R_EXT | Mouser 9,330 @ — / 0.078 / 0.073 | — |
| U139 | TI SN74LVC1G17DBVR (existing BOM U38 line, +1) | retry clock Schmitt | DK 735 @ 0.150 / 0.101 / 0.075; Mouser 2,039 | thin DK |
| C99, C100 | Murata GRM31C5C1E474JE01L 470 nF C0G 5 % 25 V | WIN C, retry delay C | Newark 15,184 @ — / 0.925 / 0.430 | — |
| R101, R102 | Vishay TNPW12062M00BEEA 2.00 M 0.1 % 25 ppm | WIN R, retry delay R | Mouser 6,176 @ — / 0.432 / 0.409 | — |
| D22, D23 | Nexperia BAT54,215 | C99 / C100 discharge | Arrow 109 + Avnet reel @ 0.060 / 0.059 | thin Arrow |
| Q98, Q99 | onsemi BSS138 | ceiling step; BL_PERMIT pull-down | Newark 14,068; JLC 0.071 / 0.059 | — |
| U124, U131 | SN74LVC1G74DCUR (BOM line 28, +2) | OC latch; BL_HOLD | Arrow 1,179 | — |
| U121 | SN74LVC1G11DBVR (+1) | BRANCH_ON′ AND3 | (line 30) | — |
| U130 | SN74LVC1G08DBVR (+1) | CTRL gate (rev 2) | (line 29) | — |
| U123 | SN74HC165PWR (+1) | status byte | LCSC 15 (thin); alt SN74LV165APWR 6,057 | thin |
| C96 | GRM31C5C1H104JA01L 100 nF C0G | filter | JLC 0.207 / 0.155 | — |
| R97, R98 | RT0603BRD07 54.9 k / 51.1 k 0.1 % | T2 divider | JLC 0.039 | — |
| U8 | TI REF3125AIDBZR (existing) | T2 reference (shared) | **Mouser 89 (thin franchised)** | **flag:** existing part, low authorised stock; LCSC authenticity [verify] |
| MISC34 | R_F 302 k 0.1 %, WIN divider 100 k / 174 k 0.1 %, 1 k, 100 k pull-ups, 10 k TRIP̅ pull-up, 3 × 100 k companion series, R_C, 4 × 100 nF | passives | est. 0.11 / 0.07 | estimate |
| RILIM | 76.8 k → 64.9 k 1 % | value change | — | — |

**Cost** (frozen estimator `bom_totals.py`, variant e, live `bom-v0.csv`; out §C):

| Build | qty 1 | qty 2 | qty 10 | qty 100 | unique ext. parts | added SMT joints |
|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 105 | 191 |
| **rev 9** | **+56.37** | **+28.18** | **+13.99** | **+8.44** | **101** | 130 joints, 23 parts |
| **rev 9 − rev 8** | **−6.32** | **−3.16** | **+1.38** | **+1.49** | | |
| rev 9 with a separate STORE_OK comparator | +61.81 / +30.90 / +15.40 / +9.38 (102 unique, 145 joints) | | | | | |

**Why it costs more at volume.** Rev 9 is cheaper at qty 1–2, because it has fewer unique parts. It costs more at qty 10–100: the 0.5 % shunt, two TLV1821, the TPL5111 and the 0.1 % / C0G timing parts replace cheap logic.

**Cost-down options, each priced in the model only by difference:**
- 1 % R and X7R C for WIN and the delay: about −0.8 USD at qty 100, but +2 unique parts;
- a 1 % shunt: costs nuisance headroom.

**Availability unverified:** TPL5111 and TLV1821 stock is deep. BAT54 (Arrow) and the 1G17 at Digi-Key are thin. REF3125 is an existing part with thin authorised stock. INA186A3 and HC165 are thin at LCSC. Nothing has been ordered.

## 6. UX conditions → rules and tests

| UX condition (#8 7696075664, adopted by the ruling) | Implementation | Test |
|---|---|---|
| No backlight flash on a retry; light only after the branch holds through the confirmation | BL_HOLD (hardware) + FW-BL-HOLD; U130 CTRL gate | P-OC11 |
| A retry lights the screen only if a session is live (B2 carried over) | FW-BL-HOLD | P-OC11 |
| HA `display_fault`, `trips_24h`, `last_trip_context`; repair at ≥ 3 trips / 24 h or dark > 10 min; device text after recovery | FW-OC-REPORT; the texts are UX's (#8 7696075664 §S1r 3) | P-OC12 |
| Presence `unknown`, never `away`, while the radar is down | radar is not down during an OC trip (§2.4). Held frames = held output, not away and not RADAR_FAULT. Sheds use the existing RADAR_FAULT handling | RAD-VA9 |
| S3 reduced ceiling on every enable ≥ 100 ms | WIN hardware, ≥ 796 ms on every U90 enable | P-OC10 |
| ≥ 1000-enable soak at the worst corner, 0 trips, release-blocking | P-OC3 | P-OC3 |
| S2a blanks only below V_RES; ≤ 1 per 10 s, then step down; ≤ 6 / min; `display_blanks_24h`; degraded label after ≥ 3 | STORE_OK gate (hardware) + FW-S2A-RATE (step the BL level down to the line capacity when sheds come faster than 1 / 10 s) | P-S2A |
| Ceiling cd/m² stated against 300; ramp ≥ 1 s | §3.5; FW-BL-HOLD ramp | P-OC10 |
| No confirmation → stay at the reduced level, log it | FW-CEIL-LOG | P-OC10 |

## 7. What depends on the store S5 (#9)

**Store-dependent:**
- V_RES 1.06 V and the U96 STORE_OK threshold and hysteresis (S2a); DU1 entry keyed to STORE_OK;
- how often a store sits below V_RES, which sets how often the S2a blank can occur. The blank length (DU8 re-arm 373 / 816 ms) does not depend on S5;
- luminance during WIN with BL_EN high above V_RES (the boost covers 20 mW), and the store debit per enable ≤ 20 mJ;
- the U94 TPS61021A input range against the new STORE_OK threshold;
- the DU6 hang term (0.2223 J), if S5 changes the cut-off.

**Store-independent:** the T2 window, the retry proof (§3.2–3.3), WIN, D_EN and state D (§3.4). None of them credits the store.

## 8. Bench rows (to add to the bench delta at apply; none run)

| Row | Procedure | Pass | Stop |
|---|---|---|---|
| P-OC1 trip threshold | electronic load after R96, ramp 1 mA/s from 450 mA; 25 °C and chamber corners | trip 583–623 mA | VBUCK < 3.30 V |
| P-OC2 trip time / latch | steps to 1.002 / 1.05 / 1.2 × trip max and to I_OS max | one set per step; time within model +10 % | — |
| **P-OC3 nuisance soak (release-blocking, UX)** | ≥ 1000 enables per type (boot, DU8 re-arm, retry), worst corner (33 VAC, C −20 %), max requested BL, 21 dBm iperf TX, radar running; C96 −5 % part | **0 trips**; log the filtered peak | any trip |
| P-OC4 retry timer | t_IP at −20 / 25 / 70 °C; D_EN; DONE forcing DRV low; no clock < D_EN after a set (sweep the set phase over the interval) | 29.1–32.0 s; D_EN 376 / 680 / 1059 ms; min gap ≥ D_EN min | — |
| P-OC5 persistent-fault VA | near / slow / hard / pulsed / extremal faults held ≥ 3 retry periods; line VA in every sliding 200 ms window | ≤ 5.1 VA from 1 s; ≤ 17 VA first second | > 5.1 VA |
| P-OC7 RILIM and state D | I_OS at 64.9 k; state D per enable type with real frames and TX, no cap | ≤ 3.25 VA | > 3.25 |
| P-OC8 latch faults and pin-quiet | lift / jumper U124 PRE̅, CLR̅, CLK, DONE, U139, U121 inputs; SUP_OK stuck low; GPIO23 quiet through ROM / bootloader | per §2.2 / §2.3 failure table; dark or bounded | lit branch with OC_OK = 0 |
| P-OC9 R96 drop | 0.70 A and 1.18 A | ≤ 24 mV; V_SYS ≥ 3.176 V | V_SYS < 3.15 V |
| **P-OC10 WIN and ceiling** | WIN width from cold and after 10 ms / 100 ms / 1 s off; U92 step size; no-confirmation case | 796–1006 ms; ≥ 20 mW; stays reduced and logged | WIN < 100 ms |
| **P-OC11 no flash** | persistent fault for 5 retries, awake and asleep; photodiode on the panel; hung-firmware variant with BL_EN high | **no LED current** on any retry; lit only after the confirmation with a live session | any light pulse |
| P-OC12 reporting | 3 trips in 24 h (time-compressed test build); dark > 10 min | HA `display_fault`, `trips_24h`, context, repair | — |
| **P-S2A** | shed with the store below V_RES; repeated sheds at < 10 s | blank ≤ 816 ms; frame and edits kept; touches discarded; ≤ 1 / 10 s, then step down; never > 6 / min | blank above V_RES |
| RAD-VA9 companion hold (release-blocking) | scope WIN, DRV, OC_OK and the A121 frame current over 100 retries and 100 normal enables | no frame start in the held spans; presence state held | frame inside a hold |
| IL1–IL4, IL8 | unchanged from rev 8 (BL_PERMIT interlock) | as rev 8 | as rev 8 |

## 9. Apply touch list (after approval)

1. **Contract:**
   - §8 / §11a: U118, U119, U121, U123, U124, U130, U131, U137, U138, U139 and the nets TRIP̅, OC_OK, RETRY_CLK, WIN, BL_HOLD;
   - U117 unchanged;
   - §11b DU1 keyed to STORE_OK; DU6 ledger text replaced by the hang term;
   - DU5 BUF_LOW → V_RES;
   - firmware rules FW-RADAR-S3, FW-RADAR-WIN rev 9, FW-BL-HOLD, FW-OC-REPORT, FW-CEIL-LOG and FW-S2A-RATE;
   - companion pin list.
2. **Parts-selection:** rows for §5; REF3125 stock flag.
3. **BOM:** rows per out §C; RILIM value.
4. **`energy-buffer.md`:** BUF_LOW → 1.06 V.
5. **Bench delta:** §8 rows; delete the rev 8 IL5, IL9, IL10 and P-OC4 (T_off) rows.
6. **Retire the rev 8 model files:** `va_fault_plan.py` stays as a library. Its rev 8 sections and `consistency.py` checks for the removed parts are retired at apply.

## 10. Open items and [verify]

- **State D margin against the 32 mVA team target:** see §3.4. Met. The retry enable (p) has +42.0 mVA and the boot / DU8 / AC-return enable (h) has +41.3 mVA, both ≥ 32 mVA. The binding dependencies are the WIN hold with FW-FR-SPACING (a: −21.5 mVA without the hold) and the ceiling (q: +16.5 mVA without it). A failed DONE path (s, +17.6 mVA) and W at the UX floor (k, +9.8 mVA) still pass 3.25 VA but miss the 32 mVA target; neither is the design point. The first run at b0ee4bc gave p +14.0 mVA because a frame deferred to WIN fall could be followed by the next fixed-phase frame; FW-FR-SPACING fixes that (75aa7ac).
- **SN74LVC1G17 VT+ at 3.2–3.45 V.** Widened to 1.40–2.10 V; check SCES351.
- **TPL5111:**
  - the DRV low duration and its tolerance;
  - DONE timing relative to the DRV rise (a DONE inside the first ms of an interval);
  - V_IH 0.7 × VDD on DONE from LVC Q.
- **BAT54 V_F at µA–mA** (residual 0.32 V assumed).
- **Companion FT inputs:**
  - three spare pins on the STM32L431;
  - injection with the island unpowered (DS11453).
  - Note: the island is powered through trips, but not after a shed.
- **WIN shortening on sub-10 ms re-enables.** Not reachable on the retry or DU8 paths; bench P-OC10.
- **U92 set-point tap value R_C** against the U92 divider; **U96 values** for 1.06 V with hysteresis.
- **REF3125:** franchised stock and LCSC authenticity.
- **R96 TCR** 75 ppm/K; the R90 shared-MPN note for #6.
- **Availability:** BAT54 at Arrow, 1G17 at Digi-Key, INA186A3 and HC165 at LCSC.
- **Not covered:** none of this is measured, and it is not an electrical-safety claim.
