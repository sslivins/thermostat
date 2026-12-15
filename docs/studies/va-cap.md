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

`run.log` holds the sha256 of each script and output for this run.
