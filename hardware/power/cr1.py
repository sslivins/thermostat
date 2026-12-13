#!/usr/bin/env python3
"""CR-1 (contract v0.8m, lead #5 7665626318, Q-FW-56): does a CH1 V_bus reading above a firmware level for 100 ms
imply LL_OK = 1 (U78 TLV7011 output high) across all tolerances?

Method (worst-case linear sums, no RSS):
- U78 compares a 0.1 % divider tap of V_bus with the same 2.5 V REF3125 (U8) that is the ADS7953 REFP. A reference
  error therefore moves the comparator threshold and the CH1 reading by the same ratio, so it cancels when the two
  are compared. Everything below is in the reference frame V' = V x 2.500 / V_REF,actual.
- CH1 terms: contract §11a E_VBUS table (bus-referred at 16.62 V); proportional terms rescaled to the level used.
- U78 rising threshold: parts §16.3 stack (divider ratio 0.2 %, VIO 8 mV, VHYS/2 7.5 mV at a 2.5 V node), plus the
  divider TCR and ageing at the same values as the CH1 divider [E; the V_LL divider TCR is not specified in the BOM].
- An absolute-frame check covers the minimum supported line (17.5 VAC, valley >= 17.84 V true, parts §17.5).
"""

V_LL_NOM = 16.5            # V, U78 nominal trip (contract L4)
V_BAND_TOP = 16.62         # V, CH1 budget evaluation point
# CH1 budget (contract §11a), mV at 16.62 V
CH1_REF = {"REF3125 initial": 33.2, "REF3125 drift": 8.3}
CH1_PROP = {"Divider ratio": 31.7, "Divider TCR": 19.8, "Divider ageing [E]": 15.9, "ADS7953 gain": 8.1}
CH1_ABS_BOTH = {"ADS7953 offset": 47.0, "ADS7953 INL": 20.1, "Quantisation": 6.7, "Input leakage [E]": 10.5}
CH1_ABS_HIGH = {"Filter lag (reads high)": 5.4, "Valley sampling (reads high)": 22.7}
REF_PATH = 0.4             # mV bus-referred [E]: allowance for a buffer offset between U8 and REFP / U78 (topology at schematic)
# U78 rising threshold, fractions of the nominal (reference frame)
LL_DOC = {"Divider ratio (two 0.1 %)": 0.0020, "TLV7011 VIO 8 mV / 2.5 V": 0.0032, "VHYS/2 7.5 mV / 2.5 V (rising)": 0.0030}
LL_EXTRA = {"Divider TCR 2 x 25 ppm/K x 25 K [E]": 0.00125, "Divider ageing 2 x 0.05 % [E]": 0.0010}
REF_ABS = 0.002 + 20e-6 * 25  # REF3125 initial + drift, absolute frame only
V_VALLEY_MIN_LINE = 17.84  # V true valley at 17.5 VAC (parts §17.5)
LEVELS = (16.85, 16.90)
CHOSEN = 16.90


def prop_frac():
    return sum(CH1_PROP.values()) / (V_BAND_TOP * 1000)


def abs_high():
    return (sum(CH1_ABS_BOTH.values()) + sum(CH1_ABS_HIGH.values()) + REF_PATH) / 1000


def true_min(level):
    """Smallest true V' consistent with a CH1 reading above `level` (reference frame)."""
    return (level - abs_high()) / (1 + prop_frac())


def rising_max(extra=True):
    f = sum(LL_DOC.values()) + (sum(LL_EXTRA.values()) if extra else 0.0)
    return V_LL_NOM * (1 + f)


def main():
    print("# CR-1: CH1 re-arm qualification vs U78 LL_OK (contract v0.8m §11b DU8)\n")
    print("Worst-case linear sums; shared REF3125 cancels (reference frame). Source: contract §11a CH1 table, "
          "parts §16.3 V_LL stack.\n")
    print(f"- CH1 proportional (non-reference) error: {prop_frac()*100:.4f} % ; absolute reads-high error "
          f"{abs_high()*1000:.1f} mV (incl. reference path {REF_PATH} mV [E]).")
    r_doc, r_full = rising_max(False), rising_max(True)
    print(f"- U78 rising-threshold max: **{r_doc:.4f} V** (documented band terms) / **{r_full:.4f} V** "
          f"(with divider TCR and ageing [E]).")
    print(f"- U78 falling-threshold max (VHYS >= 0): {V_LL_NOM*(1+sum(LL_DOC.values())-0.0030+sum(LL_EXTRA.values())):.4f} V.\n")
    print("| CH1 level | True V' min | Margin vs rising max (documented) | Margin vs rising max (full) | Implies LL_OK? |")
    print("|---|---|---|---|---|")
    need = r_full * (1 + prop_frac()) + abs_high()
    for lv in LEVELS:
        t = true_min(lv)
        m1, m2 = (t - r_doc) * 1000, (t - r_full) * 1000
        print(f"| {lv:.2f} V | {t:.4f} V | {m1:+.1f} mV | {m2:+.1f} mV | {'**yes**' if m2 > 0 else '**no** (full stack)'} |")
    print(f"\n- Smallest CH1 level that implies LL_OK under the full stack: **{need:.4f} V**. "
          f"Operative **CC_V_BUS_REARM = {CHOSEN:.2f} V** (margin {(true_min(CHOSEN)-r_full)*1000:+.1f} mV).")
    fall_full = V_LL_NOM * (1 + sum(LL_DOC.values()) - 0.0030 + sum(LL_EXTRA.values()))
    print(f"- CC_V_BUS_ABOVE_LL = 16.85 V still clears the falling-threshold max under the full stack by "
          f"{(true_min(16.85)-fall_full)*1000:+.1f} mV (its existing use is unchanged).")
    # absolute frame at the minimum supported line
    p_lo = prop_frac() + sum(CH1_REF.values()) / (V_BAND_TOP * 1000)
    read_min = V_VALLEY_MIN_LINE * (1 - p_lo) - (sum(CH1_ABS_BOTH.values()) + REF_PATH) / 1000
    r_abs = V_LL_NOM * (1 + sum(LL_DOC.values()) + sum(LL_EXTRA.values()) + REF_ABS)
    print(f"\n**Minimum supported line (17.5 VAC, true valley >= {V_VALLEY_MIN_LINE} V; absolute frame, reference "
          f"not cancelled):** CH1 reading >= **{read_min:.3f} V**, {read_min-CHOSEN:+.3f} V above "
          f"CC_V_BUS_REARM; U78 rising max {r_abs:.4f} V, true valley {V_VALLEY_MIN_LINE-r_abs:+.3f} V above it. "
          "The CH1 form therefore re-arms at every supported line and ripple state, and LL_OK is high there.")
    print("\n**Between bursts.** FW-VBUS-BURST samples >= 20 ms of every 100 ms window; a sag inside the 80 ms gap "
          "can leave LL_OK low unseen. The latch then stays set (PRE-bar wins over the BL_EN clock), so the failure is "
          "fail-safe; DU8 adds an LL_SHED read-back after the pulse and restarts the qualification if SHED is still 1.")
    t_shed = 0.043 + 0.080 + 0.100 + 0.150
    p_st = 0.0354 / 0.293      # W from the store while SHED = 1 (round3: 119 mA at 1.02 V, boost eta 0.80; parts §17)
    reserve = 0.779
    e_clean = p_st * t_shed
    print(f"\n**Clean recovery (one attempt, read-back sees SHED = 0):** LL_OK low <= 43 ms [E] + first CH1 burst "
          f"after recovery <= 80 ms + 100 ms + 150 ms = **{t_shed*1000:.0f} ms** (was 293 ms). Store cost "
          f"{p_st:.3f} W x {t_shed:.3f} s = {e_clean:.4f} J; DU6 reserve {reserve} J covers **{reserve/e_clean:.1f}** "
          "clean sheds (sizing basis 1 s per shed unchanged: 6.4).")
    # retry path: read-back still SHED = 1 -> fresh qualification. While SHED = 1 the UI branch U90 is off and the boost
    # (no SHED term) carries the LED from the store whatever V_bus is, so every retry draws reserve.
    t_retry = 0.010 + 0.080 + 0.100 + 0.150
    n_r = 1
    t_cap = t_shed + n_r * t_retry
    e_cap = p_st * t_cap
    print(f"\n**Retry (read-back sees SHED = 1).** A retry extends the same shed; it is not a new shed. While SHED = 1 "
          "U90 is off and the boost (EN has no SHED term) carries the LED from the store at any V_bus, so a retry "
          "draws reserve even with V_bus above the re-arm level. Each retry: read-back poll <= 10 ms + next CH1 burst "
          f"<= 80 ms + 100 ms + 150 ms = **{t_retry*1000:.0f} ms**, {p_st*t_retry:.4f} J.")
    print(f"- **Cap N_R = {n_r} retry with the backlight on.** Worst shed {t_shed*1000:.0f} + {n_r} x "
          f"{t_retry*1000:.0f} = **{t_cap*1000:.0f} ms**, **{e_cap:.4f} J**; inside the 1 s sizing basis; "
          f"reserve covers **{reserve/e_cap:.1f}** worst-case sheds.")
    print("- **After the cap (persistent shed):** firmware drives BL_EN low (boost off: the store carries no LED load), "
          "reports UI_SHED_PERSIST to HA and lets the screen sleep (the degraded session ends; DU6 holds reserve only "
          "inside a session). Re-arm attempts continue on the same CH1 qualification, each a <= 20 us BL_EN high pulse "
          "(the clocking edge) followed by the read-back, at most one per 1 s; BL_EN returns high only after a "
          f"read-back of SHED = 0. Each attempt costs <= {p_st*20e-6*1e6:.1f} uJ of LED time plus the boost start "
          "transient [E; bench], so retries after the cap draw no material reserve: the loads stay shed.")
    # v0.8m-r2 (#3 7665800275): absolute backlight-on deadline from shed detection. A CH1 reading that keeps dipping
    # restarts the 100 ms qualification indefinitely, so neither the clean pulse nor the retry may ever fire; the
    # N_R cap alone does not bound the shed. T_BL_MAX is not extended by qualification restarts or retries.
    t_poll = 0.015      # 165 poll: 10 ms nominal, a gap > 15 ms is a missed poll (Q-FW-54) -> worst 15 ms
    t_bl_max = 0.800    # T_BL_MAX from shed detection (firmware reads LL_SHED = 1)
    t_off = 0.001       # deadline timer jitter + BL_EN low -> boost EN low -> store load stops [E; bench]
    t_dead = t_poll + t_bl_max + t_poll + t_off
    e_dead = p_st * t_dead
    print(f"\n**Backlight-on deadline (v0.8m-r2, stalled qualification).** If CH1 keeps dipping to or below "
          f"{CHOSEN:.2f} V inside every 100 ms, the qualification restarts indefinitely and neither the re-arm pulse "
          "nor the retry fires, so the N_R cap alone does not bound the shed. Firmware therefore holds an absolute "
          f"deadline **T_BL_MAX = {t_bl_max*1000:.0f} ms** from shed detection (first poll reading LL_SHED = 1); "
          "qualification restarts and retries do not extend it. At the deadline, unless a read-back has already "
          "shown SHED = 0: no new re-arm pulse is issued; if a pulse is already out, its read-back (the next poll) "
          "is awaited; then BL_EN low and the persistent path.")
    print(f"- Store-load window: detection <= {t_poll*1000:.0f} ms after latch set (poll gap limit, Q-FW-54) + "
          f"T_BL_MAX {t_bl_max*1000:.0f} ms + final read-back <= {t_poll*1000:.0f} ms + BL_EN-low transition "
          f"<= {t_off*1000:.0f} ms [E] = **{t_dead*1000:.0f} ms**, **{e_dead:.4f} J** worst per shed; inside the "
          f"1 s sizing basis; reserve covers **{reserve/e_dead:.1f}** worst-case sheds (DU6: 7).")
    no_trunc = t_cap <= t_bl_max
    print(f"- No truncation of legal recovery: the clean ({t_shed*1000:.0f} ms) and one-retry ({t_cap*1000:.0f} ms) "
          f"bounds are measured from latch set, and detection is never earlier, so both finish before the deadline "
          f"({'yes' if no_trunc else 'NO'}; margin {(t_bl_max-t_cap)*1000:.0f} ms).")
    print("- Whichever comes first ends the backlight-on shed: the failed retry read-back (N_R = 1) or the deadline. "
          "The persistent path is unchanged (UI_SHED_PERSIST, screen sleeps, at most one <= 20 us pulse plus read-back "
          "per 1 s; BL_EN raised only after a read-back of SHED = 0).")
    ok = (true_min(CHOSEN) > r_full and read_min > CHOSEN and t_cap <= 1.0 and t_dead <= 1.0 and no_trunc
          and reserve / e_dead >= 7.0)
    print(f"\n**Result: {'PASS' if ok else 'FAIL'}.**")


if __name__ == "__main__":
    main()
