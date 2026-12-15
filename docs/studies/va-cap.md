# Universal line-VA cap study (issue #12)

> **plan_review, 2026-12-15 (Pacific). Calculation only:** nothing was measured, built, ordered or energized. Models: `hardware/power/vacap/` (`zsr_load.py`, `cap.py`, `impact.py`; outputs `*.out.md`). They ran on builder.mi in Docker `python:3.12-slim` (image `sha256:5b5fe805d367`, Python 3.12.16) as container `elec-vacap-run` with `--rm`, rc 0, 10:53 Pacific. No `elec-vacap-*` container remains. `impact.py` imports the stdlib #8 models read-only at hw/cr3-radar `8d29cda` (rev 11e on fa5ceb3). The #9 values are quoted from study/store-upsize `10f5221` (round 10f).
>
> Tags: **[D]** datasheet or manufacturer page (source and access date in §8), **[C]** calculated here, **[C#8] / [C#9]** calculated by that model and quoted here, **[E]** estimate (basis stated), **[L]** lead or brief.

## 0. Answer

| Question | Result |
|---|---|
| ZSR own load, all zones calling | ZSR104 **2.1 / 5.0 / 9.3 VA**, ZSR106 **2.8 / 6.3 / 11.1 VA** (low / likely / high) [C from D + E]. Caleffi publishes no figure. **A measurement is needed.** |
| Largest universal cap (ZSR104 12 VA binds in every case) | **1.87 / 1.14 / 0.08 VA** (low / likely / high ZSR load) [C]. With zero ZSR load it is 2.40 VA. |
| Lead's 2.0 VA | **Fails the ZSR104 at every ZSR-load estimate.** It needs the ZSR104 to draw ≤ 1.6 VA and the ZSR106 ≤ 4.0 VA [C]. |
| 1.5 VA | Passes both sites only if the ZSR104 draws ≤ 3.6 VA and the ZSR106 ≤ 7.0 VA. That is only the low ZSR104 case [C]. |
| Thermostat today | It cannot go below about **3.2 VA** without an architecture change. State D is 3.16 VA in this model (3.17–3.20 VA in rev 11d) and does not respond to P_CAP [C, C#8]. |
| At 2.0 VA, with the whole board behind the throttle | No line-only display (0 cd/m²). Must at 255 cd/m² is **8.9 min** (−365 s), so the store must be **1.79×**. Recharge (a) 16.1, (b) 142, (c) 115 min ✗. Wi-Fi RX and the radar frame peak no longer fit the dark headroom [C]. |
| Smallest cap that keeps every #9 outcome | **3.02 VA** with the whole board behind the throttle; 3.21 VA with today's architecture [C]. |
| First second, all units at once | 6 × 9.97 = **59.8 VA** on a 20 VA ZSR106 (3.0×); 4 × 9.97 = 39.9 VA on a 12 VA ZSR104 (3.3×) for ≤ 1 s [C from C#8]. |
| ecobee / Nest under the same rule | ecobee 3.5 VA [D] fails both sites even with zero ZSR load. Nest 2 VA standby is the lead's figure with no primary source found [L/E]; it passes only if the ZSR104 draws ≤ 1.6 VA. |
| **Recommendation** | **1.5 VA as the universal cap, conditional on a measured ZSR104 load ≤ 3.6 VA.** The study stops before implementation: 1.5 VA (and 2.0 VA) need an architecture change and new store and recharge requirements that are Stefan's call (§7). |

**Option 2** (Stefan's choice: keep the 3.25 VA hard ceiling and add a universal firmware average budget with a stagger) is in **§11**. Short answer: the largest universal budget is **B = 1.87 VA** at the low ZSR104 load (1.14 at the likely load). The lead's "about 2 VA" fails the ZSR104. The meter should be an EWMA of VA² with τ 30 s. Below 2.1 VA, the 15-min Must and the recharge targets fail [C].

## 1. The rule and the sites

Stefan's rule [L]: there is one cap, with no site settings. N × cap + ZSR own load ≤ 0.8 × nameplate, at:
- a ZSR106: 6 thermostats, 20 VA → 16.0 VA;
- a ZSR104: 4 thermostats, 12 VA → 9.6 VA.

The cap is a 200 ms sliding-window VA, the same metric as #8.

**Nameplate conflict [D].**
- The 2016 Caleffi brochure (01285_NA) gives "Maximum transformer load: 12 VA (ZSR103/4), 20 VA (ZSR106)". The brief uses these figures.
- The 2023 installation manual (NA10334), the 2026 catalogue (03619_NA) and the current ZSR106 page give **40 VA** for ZSR103/104/106.
- Caleffi does not say whether "maximum transformer load" includes the ZSR's own relays and logic. This study takes the conservative reading: it does.
- If the installed units carry 40 VA transformers, the current 3.25 VA limit passes both sites. The cap would be 4.28 VA at the ZSR106 and 6.74 VA at the ZSR104 with the likely ZSR load (`cap.out.md` §6).
- **The label on the installed transformers is therefore the first fact to confirm.**

Sums are arithmetic VA. RMS currents on one winding add at most linearly, so the arithmetic VA sum is an upper bound [C].

## 2. ZSR own load (`zsr_load.out.md`)

Caleffi gives no coil, logic or LED draw. It does state the following [D CAL16, CAL23]:
- "heavy duty sealed relays";
- one pump relay per zone (120 VAC 5 A), plus the XX, Zone 1 ES and AUX dry contacts (120 VAC 2 A);
- an LED front display;
- a resettable fuse on the 24 V side.

The bound uses Omron sealed PCB power relays as the class reference. They are not claimed to be the part Caleffi fits.

| Case | Per relay | Relays on (N zones +) | Logic + LEDs | ZSR104 | ZSR106 |
|---|---|---|---|---|---|
| low | 0.25 W DC coil [D G2RL high-sensitivity] × 1.3 VA/W [E] = 0.325 VA | + XX | 0.5 VA [E] | 2.12 | 2.77 |
| likely | 0.40 W DC coil [D G2RL standard] × 1.6 VA/W [E] = 0.64 VA | + XX + one of ES / AUX | 1.2 VA [E] | 5.04 | 6.32 |
| high | 24 VAC coil 0.9 VA [D G2R] | + XX + ES + AUX | 3.0 VA [E] | 9.30 | 11.10 |

**Bench or field measurement: required.** The range is wider than the cap step that matters (§3). The measurement is a true-RMS current reading on the transformer secondary, with every zone calling and with none calling, at a ZSR104 and at the Sun Peaks ZSR106. That is work on installed equipment. It needs Stefan's approval and a person on site.

## 3. Derived cap (`cap.out.md` §1–2)

| Site | 0.8 × NP | cap at low / likely / high ZSR load | ZSR load that still allows 2.0 / 1.5 VA |
|---|---|---|---|
| ZSR106, 6 units | 16.0 VA | 2.20 / 1.61 / 0.82 VA | ≤ 4.0 / ≤ 7.0 VA |
| ZSR104, 4 units | 9.6 VA | **1.87 / 1.14 / 0.08 VA** | **≤ 1.6 / ≤ 3.6 VA** |

The ZSR104 binds. **2.0 VA fails it in every case**, because 4 × 2.0 = 8.0 VA leaves only 1.6 VA for the ZSR, below the low estimate of 2.1 VA. **1.5 VA** passes both sites at the low ZSR load and fails the ZSR104 at the likely load (11.0 VA against 9.6 VA). Only **1.0 VA** passes both at the likely load. That is below the thermostat's own dark floor (§4).

## 4. What the thermostat needs (`impact.out.md` §1–2)

#8 throttles only the display and store branch. The rest of the board is fed from the line directly: V_SYS, Wi-Fi, the radar and the BT1 hold-up charge. Its line VA does not move with P_CAP [C]:

| State (today's architecture) | Line VA incl. 49 mVA aux [C] |
|---|---|
| D: screen on, continuous RX, hold-up recharge, radar, 21 dBm bursts, TPS2553 inrush | **3.161** (rev 11d full model 3.172–3.198 [C#8]; this model reads 37 mVA low) |
| E2: boot, BT1 charging | 3.071 (#9 quotes 3.022 [C#9]) |
| ACT: #9 session rest (store carries the backlight) | 2.841 |
| AWAKE: screen on, Wi-Fi power-save | 2.045 |
| DARK: screen off, Wi-Fi power-save, radar DARK | **1.358** |

So any cap below about 3.2 VA needs an **architecture change**: the whole board behind the throttle, with the store supplying the rest. Firmware Wi-Fi power-save cannot be credited, because #8 bounds the cap in hardware. Even then, the **dark floor of 1.36 VA** is the lowest cap at which the thermostat can idle on the line. That is above the 1.14 VA likely-case universal cap.

With the whole board behind the throttle, the allowed set point is [C]:

| Cap VA | P_CAP W | Guaranteed line W |
|---|---|---|
| 3.25 | 1.311 | 1.204 |
| 2.5 | 0.947 | 0.865 |
| 2.0 | 0.713 | 0.647 |
| 1.5 | 0.488 | 0.438 |

(The flat model puts 3.25 VA at 1.311 W; rev 11e uses 1.236 W because State D carries non-throttled bursts.)

## 5. Impact at 2.0 VA, 1.5 VA and the derived caps (`impact.out.md` §3–4)

The #9 Must is scaled first-order. The effective cell energy at the Must corner (0.645 W × 1003.3 s = 647 J [C from C#9]) is held, and the session deficit (ACT − guaranteed line W) is added at η 0.80. Recharge scales with the guaranteed dark charge current; #9 is 154 mA, charger-limited, at 3.25 VA. These are first-order scalings of #9 results, not a #9 model re-run.

| Cap VA | Line-only cd/m² (#8 basis / #9 ACT basis) | Must at 255 cd/m² | Store size for +60 s | Dark I_CHG | (a) / (b) / (c) min | Wi-Fi RX in dark from line |
|---|---|---|---|---|---|---|
| 3.25 | 272 / 50 | 16.7 min (+103 s) | 1.00× | 154 mA | 6.0 / 53.0 / 43.0 ✓ | yes |
| 2.5 | 96 / 0 | 11.5 min (−209 s) | 1.39× | 105 mA | 8.9 / 78 / 63 ✗ | yes |
| 2.2 | 28 / 0 | 9.8 min (−312 s) | 1.63× | 76 mA | 12.2 / 107 / 87 ✗ | no |
| **2.0** | **0 / 0** | **8.9 min (−365 s)** | **1.79×** | 58 mA | 16.1 / 142 / 115 ✗ | no |
| 1.87 | 0 / 0 | 8.4 min | 1.90× | 46 mA | 20 / 179 / 145 ✗ | no |
| 1.61 | 0 / 0 | 7.6 min | 2.10× | 22 mA | 42 / 367 / 298 ✗ | no |
| **1.5** | **0 / 0** | **7.3 min (−460 s)** | **2.18×** | 13 mA | 74 / 652 / 529 ✗ | no |
| 1.14 | 0 / 0 | 6.5 min | 2.45× | 0 | ∞ ✗ | no |

**Line-only brightness.**
- The #8 basis is REST_AWAKE with 2 % TX, as in `va_rev11e.lum()`.
- The #9 basis is ACT, with the FW-TX1 radio and radar.
- At 2.0 VA, the line cannot even carry the awake rest, so no brightness runs continuously from the line.

**Recharge thresholds.** On the guaranteed dark current, (a) needs ≥ 84 mA, (b) ≥ 138 mA and (c) ≥ 151 mA [C]. Every cap below about 3.0 VA fails (b) and (c).

**Store and charger.**
- At 2.0 VA, the HSH1840 store needs about **1.8×** its energy to hold the Must at 255 cd/m², and 2.2× at 1.5 VA.
- A larger charger set point does not help, because charging is limited by line headroom, not by R_ISET.
- Recharge cannot meet (b) and (c) at any cap below about 3.0 VA, whatever the store or charger size. Those requirements would have to change.

**Smallest cap that keeps every #9 outcome:** **3.02 VA**. This puts ACT on the line, gives a dark I_CHG ≥ 151 mA and needs the whole board behind the throttle. With today's architecture the figure is 3.21 VA (State D + 50 mVA) [C].

**H-VA-FAULT rows (#8).**
- **State D:** today's 3.16–3.20 VA floor is above every cap below 3.25 VA. A lower cap needs the rest of the board behind the throttle, and then State D is the flat-curve row ≤ cap − 50 mVA by construction. This is a #8 redesign, not a set-point change [C].
- **Persistent fault** (`cap.out.md` §3): a 5.1 VA fault with the other three units at 2.0 VA and the likely ZSR load already gives 16.1 VA at the ZSR104 (limit 9.6 VA). At 1.5 VA, the largest fault limit that keeps the site at 0.8 × nameplate is 2.18 VA (ZSR106) and 0.06 VA (ZSR104), at the likely ZSR load [C]. Whether a single fault must stay inside 0.8 × nameplate, rather than the nameplate or the ZSR fuse, is a lead ruling.
- **Nuisance margin:** today +5.03 % over S1 523.3 mA [C#8]. The averaged trip has to scale down with P_CAP to keep the fault DP inside a scaled fault limit. Whether the 5 % ratio survives depends on the #8 trip divider and offsets at the lower current. **This needs a #8 re-run** [E].

**Wi-Fi and radar.**
- At 2.0 VA, the dark headroom is 0.267 W. Continuous RX (0.394 W) and the FW-TX1 average (0.443 W) no longer fit; they fit at 2.5 VA but not at 2.2 VA.
- Each 21 dBm burst needs about 1.07 W above the line from the store.
- The radar average (17 mW DARK) fits. Its 311 mW frame peak for 8 ms exceeds the dark headroom at ≤ 2.0 VA and would need the store or a hold-up capacitor on the radar island [C, C#8].

## 6. First second, all units powered together (`cap.out.md` §4)

When the transformer returns after an outage, every thermostat starts at once.

| Per unit | ZSR106, 6 units | × 20 VA | ZSR104, 4 units | × 12 VA |
|---|---|---|---|---|
| rev 11d intact 9.97 VA [C#8] | 59.8 VA | 3.0× | 39.9 VA | 3.3× |
| rev 11d worst single fault 11.88 VA [C#8] | 71.3 VA | 3.6× | 47.5 VA | 4.0× |
| contract 16 / 17 VA [L] | 96 / 102 VA | 4.8 / 5.1× | 64 / 68 VA | 5.3 / 5.7× |

This lasts ≤ 1 s, on top of the ZSR's own relay pull-in. Whether it trips the ZSR's resettable fuse, or sags the line into the thermostats' low-line band, depends on the fuse rating, the trip curve and the transformer regulation. Caleffi publishes none of these [D: not published].

Two options, for the lead:
- **(i)** Keep a first-second allowance and accept the sag. #8 already models low-line recovery, but not a shared, sagging source.
- **(ii)** A universal first-second limit equal to the steady cap. This needs a bulk soft-start in #8.

A random firmware start delay does not help, because the bulk-capacitor charge is not under firmware control.

## 7. Recommendation and what it needs

**One cap: 1.5 VA**, conditional on two facts:
1. the installed transformers are the 12 / 20 VA nameplates (not 40 VA); and
2. a measured ZSR104 load ≤ 3.6 VA with every zone calling (and a ZSR106 load ≤ 7.0 VA).

Why 1.5 VA:
- It is the largest round cap that can pass the ZSR104 under a plausible ZSR load. 2.0 VA cannot pass at any estimate.
- It sits above the thermostat's own dark floor of 1.36 VA + 50 mVA, so the unit can idle on the line.
- 1.87 VA (low case) is possible only if the measurement comes in at the low end.

**What 1.5 VA costs:**
- **#8 architecture change:** the whole board behind the throttle, the store supplying every state above DARK, and a State D / DP / nuisance re-run at P_CAP ≈ 0.49 W.
- **Store about 2.2×** (HSH1840 ×2 or a larger cell) to keep the Must at 255 cd/m². This affects mechanical and #9.
- **Recharge requirements (a), (b) and (c) cannot be met.** At 13 mA, (b) takes 652 min. They would have to be rewritten.
- No line-only display, at any brightness.
- Wi-Fi and the radar frame peak come off the store whenever the screen is on, and Wi-Fi RX in the dark as well.
- A first-second decision (§6).

**Stop conditions:**
- If the ZSR104 measures above 3.6 VA, no cap at or above the thermostat's dark floor satisfies the rule. The rule, the ZSR104 site or the thermostat's dark draw must change.
- If the transformers are 40 VA, keep 3.25 VA. The current design already fits.

A product with a ~1.5 VA C-wire cap and a 15-minute full-brightness session from a store has no precedent among the products checked. ecobee states up to 3.5 VA [D]. Google states only energy (< 1 kWh/month ≈ 1.37 W average) [D], and the lead's 2 / 4 VA Nest figure has no primary source [L/E].

## 8. Sources (accessed 2026-12-15, Pacific)

| Key | Document | URL |
|---|---|---|
| CAL16 | Caleffi 01285_NA ZSR brochure (2016): 12 VA (ZSR103/4), 20 VA (ZSR106); sealed relays; resettable fuse | https://www.caleffi.com/sites/default/files/media/external-file/01285_NA.pdf |
| CAL23 | Caleffi NA10334 ZSR installation manual (2023): 40 VA; six switching relays; XX / ES / AUX dry contacts; LED display | https://www.caleffi.com/sites/default/files/media/external-file/NA10334.pdf |
| CAL26 | Caleffi 03619_NA Z-one catalogue (2026): 40 VA (ZSR103/104/106) | https://www.caleffi.com/sites/default/files/media/external-file/03619_NA.pdf |
| PAGE | Caleffi ZSR106 product page: 40 VA | https://www.caleffi.com/en-us/multi-zone-pump-relay-control-zsr-caleffi-zsr106 |
| G2RL | Omron G2RL datasheet: DC coil approx. 400 mW standard, 250 mW high-sensitivity | https://omronfs.omron.com/en_US/ecb/products/pdf/en-g2rl.pdf |
| G2R | Omron G2R datasheet: 24 VAC coil 37.5 mA at 60 Hz, approx. 0.9 VA | https://omronfs.omron.com/en_US/ecb/products/pdf/en-g2r.pdf |
| ECO-P / E / S | ecobee Smart Thermostat Premium / Enhanced "Up to 3.5 VA"; Essential "Less than 3 VA" | https://www.ecobee.com/en-us/smart-thermostats/smart-thermostat-premium/ , …/smart-thermostat-enhanced/ , …/smart-thermostat-essential/ |
| NEST | Google Store, Nest Learning Thermostat (4th gen) specs: "Less than 1 kWh/month"; no VA figure | https://store.google.com/us/product/nest_learning_thermostat_4th_gen_specs |
| NEST-PC | Nest Power Connector Pro guide: no VA figure | Google Nest support (PDF fetched 2026-12-15) |
| MFR | Bourns MF-R series PTC datasheet REV. AR 09/26: hold/trip current, max time to trip at 5 × I_hold, thermal derating table (used in §11 as the class of the ZSR's resettable fuse; the ZSR's actual part is unknown) | https://www.bourns.com/docs/Product-Datasheets/mfr.pdf |

No primary source for "Nest 4th gen ≈ 2 VA standby / 4 VA startup" was found on the Google Store or the Nest support pages (answers 9230098, 9251212, 10523126, 9250906, 14620053). It is carried as the lead's figure [L/E].

## 9. Open questions

1. **Nameplates:** the transformer labels on the installed ZSR104 and ZSR106 (12 / 20 VA or 40 VA). Does Caleffi's "maximum transformer load" include the ZSR's own draw?
2. **ZSR own load:** measure it (true RMS, all zones calling and none calling) at a ZSR104 and the Sun Peaks ZSR106. Needs Stefan's approval and a person on site.
3. **Fault rows:** must a single-unit persistent fault also fit inside 0.8 × nameplate? This decides the #8 fault limit at a lower cap.
4. **First second:** the ZSR fuse rating and trip curve. Choose between option (i) and (ii) in §6.
5. **Requirement trade:** at any cap below about 3.0 VA, the #9 recharge targets (a), (b) and (c) cannot hold, and the store must grow. Is a lower cap worth that, or does the rule change?
6. The Nest 2 / 4 VA figure is unverified.

## 10. Reproduce

```sh
git archive 8d29cda hardware/power | tar -x -C /tmp/r11e      # #8 models (read-only)
cd hardware/power/vacap
docker run --rm --name elec-vacap-run -v "$PWD":/w -v /tmp/r11e:/r11e:ro -w /w python:3.12-slim sh run.sh
```

`run.log` holds the sha256 of each script and output for this run. `run.sh` also runs `budget.py` (option 2, §11) into `budget.out.md`.

## 11. Option 2: universal firmware average budget (`budget.out.md`)

> **plan_review, 2026-12-15 (Pacific), round 2. Calculation only.** `budget.py` ran on builder.mi with the same image and container rules (`elec-vacap-run`, `--rm`, rc 0, 13:03 Pacific). `budget.out.md` sha256 `3b3045b7…`; the round 1 outputs reproduced byte-identically (hashes in `run.log`). Upstream drift checked: #8 hw/cr3-radar is now `d744b75`, which changes only the plan doc and `va_rev11e.out.md`; the stdlib models are identical to `8d29cda` (P_CAP 1.2360 W). #9 study/store-upsize is now `137c6be` (round 10h); the constants used (Must +103.3 s, recharge scores 362 / 3182 / 2582 s, margins 358 / 418 / 118 s) are unchanged. Brief: Stefan chose option 2 [L]: keep the 3.25 VA / 200 ms hard ceiling, add a universal average budget (about 2 VA, window about 60 s), and stagger recharge after an outage.

### 11.0 Answer

| Question | Result |
|---|---|
| Largest universal B = (0.8·NP − ZSR)/N | ZSR106: 2.20 / 1.61 / 0.82 VA. ZSR104: **1.87 / 1.14 / 0.08 VA** (low / likely / high ZSR load). The ZSR104 binds; universal B = **1.87 / 1.14 / 0.08 VA**, or 2.40 VA with zero ZSR load [C]. |
| Lead's "about 2 VA" | Needs a ZSR104 own load ≤ 1.6 VA, below even the low estimate (2.12 VA) [C]. **Not universal at the 12 VA nameplate.** |
| Averaging window | **EWMA of VA², τ_fw = 30 s** (same mean age as a 60 s box). For any τ_fw ≤ τ_PTC this provably keeps the PTC's filtered site current ≤ N·B + ZSR, whatever the burst coincidence. The shortest PTC τ is about 47 s [C from D + E]. A box mean overshoots: 1.08 (60 s box) to 1.25 (120 s box) × the bound at τ_PTC 47 s [C]. |
| Worst coincident burst, no budget | All N at 3.25 VA, all zones calling: ZSR106 22.3–30.6 VA (1.11–1.53 × NP), ZSR104 15.1–22.3 VA (1.26–1.86 × NP). The PTC reaches its trip threshold in 10–34 s (typical) or 36–128 s (max) [C from D + E]. |
| Worst coincident burst, with budget | All N burst at 3.25 VA together, then regulate: peak filtered site VA = N·B_m + ZSR exactly (peak/bound 1.000) [C]. |
| Screen-on before throttling (B = 1.87, from idle) | Today's full session (3.25 VA) **6 s**; store-fed with Wi-Fi active **8 s**; store-fed with Wi-Fi power-save **30 s**; then dark. Long-run screen-on duty 63 %. No line-only brightness below B = 2.4 VA (74 cd/m² at 2.4) [C]. |
| Sustained screen-on | Needs B ≥ 2.095 VA (AWAKE 2.045 + 50 mVA). Idle needs B ≥ 1.408 VA, so B = 1.14 cannot even idle [C]. |
| 15-min Must at 255 cd/m² | ✗ for every B < 2.095. B = 2.4 gives 22.7 min ✓ [C, first-order from C#9]. |
| Recharge at B = 1.87 (stagger U(0, 60 s)) | BT1 READY 19.9 min (unchanged). Store mean 35 mA: (a) 26.6 / (b) 234 / (c) 191 min, all ✗ (targets 11 / 59 / 44). Outage with both stores empty: 211 min to a full store. (c) needs B ≈ 2.93 VA [C]. |
| Outage return, all units, all zones calling | Meter **preset full at boot**: peak filtered site VA 1.04–1.18 × 0.8 NP (0.83–0.94 × NP), set by the hardware first second (9.97 VA per unit) and boot. Meter empty: up to 1.27 × 0.8 NP (1.02 × NP) [C]. |
| #8 / #9 hardware changes | **None needed** for the meter. #8 has no whole-board current tap for the estimate (see 11.4); an optional ADC route needs a spare channel that #8 has reserved for v2 [C]. |
| **Recommendation** | Mechanism: an EWMA(VA²) meter, τ 30 s, preset at boot, U(0, 60 s) stagger, the shed order in 11.4. **B = min over sites of (0.8·NP − measured ZSR)/N**; provisional **1.87 VA**, valid only if the ZSR104 measures ≤ 2.12 VA. At that B the screen-on session, the 15-min Must and the recharge targets fail (Stefan's call). At the likely ZSR load option 2 fails the ZSR104 just like option 1. With 40 VA transformers the budget does not bind. |

### 11.1 Budget per site (`budget.out.md` §1)

B = (0.8 × NP − ZSR own load) / N. The ZSR loads are the round 1 estimates (§2) [C from D + E]. The meter holds B_m = B − 50 mVA, a margin for estimate error and quantisation [E].

| Site | ZSR low / likely / high VA | B low / likely / high VA | ZSR load allowed at B = 2.0 |
|---|---|---|---|
| ZSR106, 20 VA, 6 units | 2.77 / 6.32 / 11.10 | 2.20 / 1.61 / 0.82 | ≤ 4.0 VA |
| ZSR104, 12 VA, 4 units | 2.12 / 5.04 / 9.30 | 1.87 / 1.14 / 0.08 | ≤ 1.6 VA |

### 11.2 Window and the PTC (`budget.out.md` §3, §5)

The ZSR has a resettable fuse [D CAL16]; its part is unknown. As a class, Bourns MF-R from 0.40 to 1.10 A (the range around 0.8 × NP / 24 V = 0.40 A for the ZSR104 and 0.67 A for the ZSR106) gives a max time to trip at 5 × I_hold of 3.8–7.2 s [D MFR]. A lumped first-order model calibrated to that point gives τ_max 93–176 s. Typical parts trip faster: τ_typ = 0.5 × τ_max = 47–88 s [E] (the typical curves are images and were not digitised). I_hold drops to about 0.8× at 40 °C [D MFR]; that is a reason to keep the 0.8 × NP rule, not to tighten it.

Bursts at 3.25 VA last seconds (6–30 s at B = 1.87), well inside τ_PTC. The meter is chosen so the PTC never sees more than the budget's steady state:

- The site RMS current ≤ the sum of the unit RMS currents (Minkowski on the exponentially weighted L2 norm).
- For τ_fw ≤ τ_PTC, the PTC's filter is a positive, unit-mass smoothing of the firmware's filter.
- So a per-unit sqrt(EWMA_τfw(VA²)) ≤ B_m guarantees the PTC's filtered site current ≤ N·B_m + ZSR, with no coordination between units.

The simulation (all N burst together, then regulate; B = 1.87, low ZSR load) agrees [C]:

| Meter | τ_fw s | Peak / bound, τ_PTC 47 s | Peak / bound, τ_PTC 90 s |
|---|---|---|---|
| EWMA of VA² | 30 | **1.000** | **1.000** |
| EWMA of VA² | 60 | 1.03 | 1.000 |
| Box mean of VA, 60 s | — | 1.08–1.09 | 1.001 |
| Box mean of VA, 120 s | — | 1.25 | 1.09 |

Hence τ_fw = 30 s, not a 60 s box. Raising τ_fw to 60 s lengthens screen-on bursts about 2× but is only safe if the real PTC τ ≥ 60 s; measure it first (11.6).

### 11.3 Behaviour under the budget (`budget.out.md` §2, §4)

State line VAs, today's architecture, worst 200 ms window + 49 mVA aux [C from C#8 models]: D 3.161, E2 3.071, ACT 2.841, boot state E 2.711, AWAKE 2.045, DARK 1.358; DARK + store charger at 154 mA 2.884; DARK + BT1 charge at 40 mA 1.613. The rest of the board (Wi-Fi, radar, V_SYS, BT1 charge) is not behind the #8 throttle, so screen-on cannot go below AWAKE.

**Screen-on before throttling**, from idle, τ_fw 30 s (seconds) [C]:

| B VA | Full session (3.25 VA) | Store-fed, Wi-Fi active | Store-fed, Wi-Fi power-save | Long-run screen-on duty | Line-only cd/m² |
|---|---|---|---|---|---|
| 2.4 | 16 | 27 | ∞ | 100 % | 74 |
| 2.095 | 9 | 14 | 227 | 100 % | 0 |
| 2.0 | 8 | 11 | 54 | 84 % | 0 |
| **1.87** | **6** | **8** | **30** | **63 %** | 0 |
| 1.5 | 1 | 1 | 4 | 11 % | 0 |
| 1.14 | cannot idle | — | — | 0 | 0 |

After throttling: if B_m ≥ AWAKE, the screen stays on with the backlight from the store plus whatever fits on the line. Below that, the screen must go dark until the meter recovers; no brightness level is sustainable, because the board without the backlight already exceeds B_m.

**Store session** (#9 647 J effective at the Must corner, first-order): only B = 2.4 holds 255 cd/m² for 15 min (22.7 min ✓). Every B < 2.095 cannot sustain a session at all ✗. Wi-Fi active during the session needs B ≥ 2.89 VA [C].

**Recharge with the stagger** [C from C#9]. Rates come from duty-cycling CHG_INH (BT1) and UI_CHG_INH (store) under the meter. RMS duty d = (B_m² − DARK²)/(X² − DARK²). BT1 first (contract HU1: no HVAC output before BT1 READY), then the store. The stagger is U(0, 60 s), billed at 60 s.

| B VA | BT1 READY min | Store mean mA | (a) ≤ 11 min | (b) ≤ 59 min | (c) ≤ 44 min | Outage, both empty: to full store, min |
|---|---|---|---|---|---|---|
| no budget (today) | 19.9 | 154 | 6.0 ✓ | 53.0 ✓ | 43.0 ✓ | — |
| 2.4 | 19.9 | 87 | 10.6 ✓ | 93 ✗ | 77 ✗ | 97 |
| 2.0 | 19.9 | 47 | 20.0 ✗ | 175 ✗ | 143 ✗ | 163 |
| **1.87** | **19.9** | **35** | **26.6 ✗** | **234 ✗** | **191 ✗** | **211** |
| 1.5 | 58.5 | 6 | 152 ✗ | 1333 ✗ | 1083 ✗ | 1141 |

Thresholds on the mean store current: (a) ≥ 84, (b) ≥ 138, (c) ≥ 151 mA, i.e. B ≈ 2.93 VA for (c). BT1 READY is unaffected down to B ≈ 1.66 VA (DARK + BT1 + 50 mVA); HVAC outputs wait up to 58 min at B = 1.5.

### 11.4 Firmware rules (no #8/#9 hardware change)

1. **Budget accounting.** Every 200 ms, estimate the line VA for the window and update m ← m + (Δt/τ)(VA² − m), with τ = 30 s. Throttle while m ≥ B_m², B_m = B − 0.05 VA. B is one universal firmware constant (no site setting). The 3.25 VA / 200 ms hard ceiling and #8 P_CAP (1.2360 W) stay unchanged and are enforced in hardware.
2. **Power estimate from existing sense.** #8's whole-board sense (INA190 U118 on R96) feeds only the trip comparator and has no ADC tap. ADS7953 CH14 (INA186 on R90) measures only the UI/throttle branch. So: P_rail = V_BR × I(CH14) + rest-of-board from a firmware state table, billed at each item's max (radio mode, radar, panel logic, BT1 charge on/off). Then VA = the worst-corner VA(P) curve from these models + 49 mVA aux. The estimate must never be below the measured value (11.6). An ADC route for U118 OUT would remove the table, but the only spare channels (CH11, CH15) are reserved for v2; that is a #8 owner call, not needed for the meter.
3. **Preset at boot.** Initialise m = B_m² at every boot, so no unit has burst credit after an outage. This drops the coincident outage peak from 1.27 to 1.18 × 0.8 NP (ZSR104, τ_PTC 47 s) [C].
4. **Stagger after AC returns.** BT1 charge (CHG_INH released) starts at once under the meter; outputs wait for READY as today. The first UI_CHG_INH release waits a random U(0, 60 s) (per-unit seed, e.g. from the MAC), then charges at the metered duty.
5. **Shed order** while over budget:
   1. move the backlight's line share to the store;
   2. duty-cycle the UI store charger (UI_CHG_INH);
   3. Wi-Fi to power-save; defer non-urgent TX;
   4. dim the backlight, then screen off;
   5. BT1 charge (CHG_INH) last.

   **HVAC outputs and the relay drive are never throttled.** A call already on stays on; BT1 READY still gates new outputs.

### 11.5 Outage return (`budget.out.md` §5.3)

All units restart at once onto a warm PTC (a brief dropout, PTC at N·B_m + ZSR); all zones calling; low ZSR load; universal low-case B. Profile per unit: 1 s at 9.97 VA (hardware bulk charge, rev 11d intact [C#8]); then state E 2.711 VA until the firmware meter starts at 5 s [E]; then the meter [C]:

| Site | Meter start | Peak / bound, τ 47 / 90 s | Peak / 0.8 NP, τ 47 / 90 s |
|---|---|---|---|
| ZSR106 | preset | 1.21 / 1.12 | 1.04 / 0.96 |
| ZSR106 | empty | 1.31 / 1.19 | 1.12 / 1.02 |
| ZSR104 | preset | 1.20 / 1.11 | 1.18 / 1.09 |
| ZSR104 | empty | 1.30 / 1.18 | 1.27 / 1.16 |

With the preset, the peak is at t = 5 s and stays below 1.0 × NP (0.83–0.94 × NP), well short of the 5 × I_hold trip region. Firmware cannot remove the first second; that is the #8 bulk inrush (round 1 §6, open question 4). If the ZSR's actual PTC proves tighter, the fixes are a #8 bulk soft-start or budget headroom, not a firmware change.

### 11.6 Bench and site items (all need Stefan's approval and a person; none is authorised by this study)

1. **ZSR own load:** true RMS VA at the 24 VAC terminals, all zones calling and none calling, at a ZSR104 and the Sun Peaks ZSR106. This sets B.
2. **ZSR fuse:** the part number (board marking) and its trip curve; ideally a bench trip-time measurement at 1.25–2 × I_hold on a bench ZSR, not the installed one. This sets τ_fw ≤ τ_PTC and checks 11.5.
3. **Transformer nameplates** on the installed ZSRs (12 / 20 VA vs 40 VA). At 40 VA the budget does not bind.
4. **Firmware VA-estimate accuracy** (on a prototype, when one exists): compare the firmware estimate with a true-RMS line measurement in every state and transition, at 17.5 / 24 / 33 VAC. Pass: estimate ≥ measured in every 200 ms window and in the 30 s EWMA; over-estimate ≤ about 10 %.
5. **Meter and stagger check:** N prototypes on one current-limited bench transformer, simulated outage, log the site RMS; peak filtered site VA ≤ N·B_m + ZSR after the first 5 s.

### 11.7 Recommendation

- **Mechanism (no hardware change):** an EWMA(VA²) meter with τ 30 s, preset at boot, a U(0, 60 s) recharge stagger and the 11.4 shed order. The 3.25 VA hard ceiling stays.
- **Number:** B = min over the two sites of (0.8·NP − measured ZSR own load)/N. Provisional **1.87 VA**, valid only if the ZSR104 measures ≤ 2.12 VA. Do not ship 2.0 VA as universal: it needs ZSR104 ≤ 1.6 VA.
- **Consequences at 1.87 VA:** screen-on ~30 s continuous from idle (63 % long-run duty), then dark; the 15-min Must fails; store recharge (a) 27 / (b) 234 / (c) 191 min. Keeping those requirements needs B ≥ 2.1 (session) to 2.93 VA (recharge (c)). Either the requirements change, or the ZSR104 case is dropped or given a 40 VA transformer. That is Stefan's call.
- **If the ZSR104 measures at the likely 5.0 VA**, B = 1.14 is below idle (1.41 VA) and option 2 fails the ZSR104, as option 1 did.

### 11.8 Open questions (option 2)

1. The installed transformer nameplates (12 / 20 vs 40 VA), and the measured ZSR own load. These decide B.
2. The ZSR's PTC part and trip curve (it sets τ_fw and the outage margin).
3. Below B ≈ 2.1 VA the 15-min Must breaks, and below 2.93 VA the #9 recharge targets break. Change the requirements, or drop the ZSR104 at 12 VA?
4. The outage first second (hardware) is not under the meter: is the preset peak of 1.18 × 0.8 NP (0.94 × NP) acceptable, or does #8 get a bulk soft-start?
5. There is no whole-board ADC tap for the estimate; the state table is conservative. Should #8 route U118 OUT to an ADC (it would use a v2-reserved channel)?
6. The Nest figure is still unverified (§8).
