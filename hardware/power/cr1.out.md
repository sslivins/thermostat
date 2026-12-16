# CR-1: CH1 re-arm qualification vs U78 LL_OK (contract v0.8m §11b DU8)

Worst-case linear sums; shared REF3125 cancels (reference frame). Source: contract §11a CH1 table, parts §16.3 V_LL stack.

- CH1 proportional (non-reference) error: 0.4543 % ; absolute reads-high error 112.8 mV (incl. reference path 0.4 mV [E]).
- U78 rising-threshold max: **16.6353 V** (documented band terms) / **16.6724 V** (with divider TCR and ageing [E]).
- U78 falling-threshold max (VHYS >= 0): 16.6229 V.

| CH1 level | True V' min | Margin vs rising max (documented) | Margin vs rising max (full) | Implies LL_OK? |
|---|---|---|---|---|
| 16.85 V | 16.6615 V | +26.2 mV | -10.9 mV | **no** (full stack) |
| 16.90 V | 16.7113 V | +76.0 mV | +38.9 mV | **yes** |

- Smallest CH1 level that implies LL_OK under the full stack: **16.8610 V**. Operative **CC_V_BUS_REARM = 16.90 V** (margin +38.9 mV).
- CC_V_BUS_ABOVE_LL = 16.85 V still clears the falling-threshold max under the full stack by +38.6 mV (its existing use is unchanged).

**Minimum supported line (17.5 VAC, true valley >= 17.84 V; absolute frame, reference not cancelled):** CH1 reading >= **17.630 V**, +0.730 V above CC_V_BUS_REARM; U78 rising max 16.7137 V, true valley +1.126 V above it. The CH1 form therefore re-arms at every supported line and ripple state, and LL_OK is high there.

**Between bursts.** FW-VBUS-BURST samples >= 20 ms of every 100 ms window; a sag inside the 80 ms gap can leave LL_OK low unseen. The latch then stays set (PRE-bar wins over the BL_EN clock), so the failure is fail-safe; DU8 adds an LL_SHED read-back after the pulse and restarts the qualification if SHED is still 1.

**Clean recovery (one attempt, read-back sees SHED = 0):** LL_OK low <= 43 ms [E] + first CH1 burst after recovery <= 80 ms + 100 ms + 150 ms = **373 ms** (was 293 ms). Store cost 0.121 W x 0.373 s = 0.0451 J; DU6 reserve 0.779 J covers **17.3** clean sheds (sizing basis 1 s per shed unchanged: 6.4).

**Retry (read-back sees SHED = 1).** A retry extends the same shed; it is not a new shed. While SHED = 1 U90 is off and the boost (EN has no SHED term) carries the LED from the store at any V_bus, so a retry draws reserve even with V_bus above the re-arm level. Each retry: read-back poll <= 10 ms + next CH1 burst <= 80 ms + 100 ms + 150 ms = **340 ms**, 0.0411 J.
- **Cap N_R = 1 retry with the backlight on.** Worst shed 373 + 1 x 340 = **713 ms**, **0.0861 J**; inside the 1 s sizing basis; reserve covers **9.0** worst-case sheds.
- **After the cap (persistent shed):** firmware drives BL_EN low (boost off: the store carries no LED load), reports UI_SHED_PERSIST to HA and lets the screen sleep (the degraded session ends; DU6 holds reserve only inside a session). Re-arm attempts continue on the same CH1 qualification, each a <= 20 us BL_EN high pulse (the clocking edge) followed by the read-back, at most one per 1 s; BL_EN returns high only after a read-back of SHED = 0. Each attempt costs <= 2.4 uJ of LED time plus the boost start transient [E; bench], so retries after the cap draw no material reserve: the loads stay shed.

**Backlight-on deadline and fail-dark status (v0.8m-r2/r3).** If CH1 keeps dipping to or below 16.90 V inside every 100 ms, the qualification restarts indefinitely and neither the re-arm pulse nor the retry fires, so the N_R cap alone does not bound the shed. Rules:
- (a) **Poll watchdog.** Every valid 165 status poll re-arms a hardware timer (gptimer, IRAM ISR) for 15 ms (Q-FW-54). A missed, invalid or stale status read (no valid poll for > 15 ms) fires the ISR, which drives BL_EN low with no pulse; SHED is then treated as possibly set, and BL_EN rises again only through the DU8 re-arm path (CH1 qualification, pulse, valid fresh read-back of SHED = 0).
- Detection latency: a shed is either seen by a valid poll within 15 ms of the latch setting (this starts T_BL_MAX) or the poll watchdog darks the backlight by 16 ms; no third case while the MCU takes interrupts.
- (b) **Deadline T_BL_MAX = 800 ms** from detection; qualification restarts and retries do not extend it. At the deadline BL_EN goes low unless the latest read-back is valid, fresh (<= 15 ms old, taken after the last pulse) and shows SHED = 0; a pending, missing or stale read-back counts as SHED = 1. SHED is never declared clear without a valid fresh read-back.
- Store-load window per shed: detection <= 15 ms + T_BL_MAX 800 ms + BL_EN-low action <= 1 ms [E] = **816 ms**, **0.0986 J** worst per shed; inside the 1 s sizing basis; reserve covers **7.9** worst-case sheds (DU6: 7).
- No truncation of legal recovery: the clean (373 ms) and one-retry (713 ms) bounds are measured from latch set, and detection is never earlier, so both finish before the deadline (yes; margin 87 ms).
- (c) **MCU fault (interrupts blocked, CPU halted).** The ISR cannot run; the IDF interrupt watchdog (kept enabled, not credited) panics and resets, and the hardware backstop is the TPS3430: WDO <= 1.84 s after the last kick forces BL_EN_out low independent of the MCU (reset leaves BL_EN pulled down). Worst backlight-on time 1840 ms, **0.2223 J**, once per session (the reset ends it); the reserve covers one hang plus **5.6** worst-case sheds.
- Whichever comes first ends the backlight-on shed: the failed retry read-back (N_R = 1), a missed poll, or the deadline. The persistent path is unchanged (UI_SHED_PERSIST, screen sleeps, at most one <= 20 us pulse plus read-back per 1 s; BL_EN raised only after a valid fresh read-back of SHED = 0).

**Result: PASS.**
