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

**Per-shed bound:** LL_OK low <= 43 ms [E] + first CH1 burst after recovery <= 80 ms + 100 ms + 150 ms = **373 ms** (was 293 ms). Store cost 0.0451 J per shed (round3: 0.0354 J at 293 ms); DU6 reserve 0.779 J covers **17.3** sheds (sizing basis 1 s per shed unchanged: 6.4).

**Result: PASS.**
