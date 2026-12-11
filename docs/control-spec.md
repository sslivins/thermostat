# Control specification (draft v13.8.1)

Firmware control behaviour for the DIY thermostat (issue #1, Gate 1). Owner:
hw-firmware. Status: draft for the full Gate 1 review.

**v13 (2026-12-10 Pacific)**, on `docs/gate1` @ cd6ae95, answers the full
Gate 1 review RETURNED (issue #1 comment 7605729958), firmware items #2,
#3, #4 and #8, with the lead's rulings:

- one master state/priority table (§2.3.2): cold boot, persisted faults,
  master proof with a bounded first pickup, qualified-sense attribution,
  `heat_on_master` vetoes, safe mode;
- one restart matrix (§3.7): min-off from the latest plausible dropout;
  stale demand re-evaluated;
- watchdog: `WDI` polarity, first service, a self-test that proves `ARM`
  high → low without actuating, no pass on reset reason alone (§1.3, §5.5);
- intent, voltage evidence and inferred source kept apart (`call`/`drv`,
  `out`, `src`; §2.3), and `no_ac` never claims off.

**v13.1 (2026-12-10 Pacific)** aligns v13 to power v7.2 (`docs/power72` @
d52c247, §3.5, §3.6, §4, §5.6, §5.7, §9.1) with the lead's rulings (issue #1
comments 7605954925, 7606133185) and UX v10.3 N3/N4:

- two-polarity terminal sense (`POL`, e classes, `TS_STATE_x` over 6
  cycles; HALF counts as powered; `ambiguous` for 2 s handled as powered);
  `out` now carries `TS_STATE_x` (§2.3);
- the 9.4 MΩ pre-close probe before every `REQ_M` rising edge; new faults
  `F_STUCK_ON_UNKNOWN` (E11), `F_RC_SWAPPED` (renamed `F_UNEXPECTED_LIVE`
  in v13.3), `F_BACKFEED`,
  `F_HALF_OUTPUT_x`, `F_SENSE_AMBIG_x`, `F_SUPPLY_LOW` (§2.3.2, §5.2);
- Q-M1 decided: the Y1 min-off gate stays until bench T5/S2 prove the probe
  (§2.3.2); Q-M2 conditional on bench P3b plus a site check (§3.7);
- watchdog first kick 1200–1300 ms after reset release; boot `ARM` proof
  adds `V_DRV_PG` = 0 (§1.3, §5.5);
- TX airtime ≤ 50 % of any 10 s window and the last-gasp energy admission
  rule (§1.4, §2.4) (both replaced in v13.4);
- A20 renamed "Heat wire powered from outside", HA entity
  `binary_sensor.<name>_w1_external` (N3); `R_ADMISSION` (N4).

**v13.2 (2026-12-10 Pacific)** adopts electronics' Q-W2 answer (power
v7.2.1, `docs/power72` @ 341c287, §9.1): a swap and a calling low-limit
read the same at the probe on a W1-only install (v13.3 replaces its
swap wording; see below).

**v13.3 (2026-12-10 Pacific)**, on `docs/gate1` @ d41a0b8, answers Gate 1
delta review #6 RETURNED (issue #1 comment 7606441004), firmware items #1,
#2, #4, #6 and #8, the lead's ruling on multiple live terminals, and UX
v10.5 N6/N7:

- **#2:** one close procedure for every master close (§2.3.2): close
  types, the set `K` of known shorts and a masked probe (known G short →
  any close; known W1 short → `heat_on_master` only; Y1 → none), probe
  rules a–k, proof aborts on new or unqualified evidence, and the
  effective `PROBE_GATES_CLOSE`. Multiple live terminals are **not** proof
  of R/C reversal: `F_UNEXPECTED_LIVE` / E10 `unexpected_live`, master
  open, the installer checks with a meter (lead, N6). A `single_first`
  terminal that reads off is released without attributing a cause;
- **#1:** protective paths P1–P8 with deadlines that include blanking
  (`T_DETECT`); an `ambiguous` unrequested W1/Y1 opens the master at once
  (§2.3) (v13.4: after `T_AMB`, path B);
- **#4:** MCU-only and planned resets are turned into WDO resets (no
  kicks, no `esp_restart()`); attribution by `WDT_RST` with a verified clear
  each boot (§1.3, §5.5); normal cut-off ≤ 2.0 s, PF-only ≤ 2.24 s (§2.4)
  (v13.4: proof steps 0 and 5; ≤ 1.63 s, backup ≤ 2.6 s);
- **#6:** last-gasp step 2 persists inside one 0.6 s flash budget; energy
  admission with a 25 % reserve and lower-bound `C`/`V`; airtime cap set in
  the radio stack configuration (§1.4, §2.4) (v13.4: 0.6 s + 0.3 s steps,
  `V_STOP`, stack caps only);
- **#8:** sense trust (`REF_OK`, `N_TRUST`; v13.4: validity rules and
  `F_SENSE_REF`), the `unknown` window state (v13.4: folded into `ambiguous`),
  rendering predicates with no affirmative word during blanking; `lost`
  (Y off, W1/G ride through) vs `shutdown` (§2.3, §2.4, §3.4, N7).

**v13.4 (2026-12-10 Pacific)** aligns v13.3 to power v7.3 (`docs/power73`
@ 4c0a52f, §3.2, §4, §5.6, §5.7, §6, §9.1; comment 7606865831) with the
lead's rulings (comment 7606879830). No **(prov)** names remain (Q-W4
resolved):

- `TS_R`/`TS_C` bursts replace `POL`; burst, half-cycle and window
  validity rules; `F_SENSE_REF` (E5) makes every terminal `AMBIGUOUS`;
  `NO_AC` includes `T_BLANK` (3 cycles) (§2.3);
- paths A (≤ 0.22 / 0.25 s), A′ (`T_DETECT` ≤ 0.27 / 0.31 s) and B
  (`T_AMB` 2.0 s, ≤ 2.3 s); `ambiguous` is a diagnosis path, not a
  cut-off (§2.3, §5.2);
- AC loss: hardware cut ≤ 1.63 s; firmware cross-check (no valid ≥ 16 VAC
  peak for 0.1 s) ≈ 1.2 s; PF backup ≤ 2.6 s (§2.4);
- watchdog: no kick on any boot before the proof completes; proof steps 0
  (cold-boot latches) and 5 (`CLR_WDR` 1 → 0; renumbered with a witnessed
  clear in v13.5); no terminal criterion
  (§1.3, §5.5);
- last gasp: flash completion ≤ 0.6 s, persist ≤ 0.3 s, then HA, then
  ntfy; `t_pub` from `C_est`; stop at `V_STOP`; 15 F cell (superseded in
  v13.5: guaranteed persist + HA, guarded stop, no `t_pub`);
  `F_HOLDUP_DEGRADED` below 8.0 F (§2.4);
- the radio stack TX caps are defence in depth; no application airtime
  rule (§1.4).

**v13.4.1 (2026-12-10 Pacific)** merges power v7.3.1 (`docs/power73` @
c8f6858): E5 `sense_ref` text "Thermostat calls stopped" (UX v10.6);
`R_ADMISSION` gains `cause` (N8); Q-W5 answered by power v7.3.1 (§2.3.2);
power now uses `F_UNEXPECTED_LIVE`, so no swap wording remains.

**v13.5 (2026-12-10 Pacific)**, on `docs/gate1` @ cc0d79a, answers Gate 1
delta review #7 RETURNED (issue #1 comment 7607116191), firmware items #2,
#4 and #6, with the lead's ruling on #6:

- **#2:** exhaustive pre-close probe tables per polarity (`ρ+`, `ρ−`) ×
  known-fault mask `M(K)`, then terminals; default no close; no `external`
  attribution under a mask; exhaustive proof rows with validity first and
  `off` ↔ `open` accepted; **one non-passing proof per epoch**, then
  `proof_hold` (installer clear, or changed and qualified readings once per
  24 h) and a Y1 min-off restart; min-off bypass needs PG1 (prov) on a
  named board; `pickup_safe` hook for power's #1 (§2.3, §2.3.1, §2.3.2,
  §3.4, §3.7);
- **#4:** only a witnessed fresh WDO proves `ARM`: a `CLR_WDR` clear seen
  at 0 before the wait, flag admission, one retry, extra and planned WDOs
  counted apart (§1.3, §5.5; tests 10, S5);
- **#6:** guaranteed last gasp = persist + one HA event with ≥ 25 % of the
  true starting energy left at a guarded stop; ntfy best effort; "≥ 3.5 s"
  withdrawn (§2.4; test 26).

**v13.6 (2026-12-10 Pacific)** aligns to power v7.4 (`docs/power73` @
1adb08d, merged; lead rulings 7607373796):

- `TS_SAFE_x` (`safe`) is the only predicate for opposing calls, close and
  re-close: `off` = e ≤ 0.10 ∧ peak ≤ `V_OFF_MAX` 1.5 V, ≥ 5 of 6 valid
  half-cycles per polarity; `open` counts only on an unconfigured
  terminal (new row t6b). Envelope E1–E3; `pickup_safe`, `V_NOPICK`,
  `N_POL_MIN` and `PROBE_LO/HI` are gone (PROBE band e 0.20–0.60,
  provisional to T5);
- boot proof per power §5.6: flag `{proof_seq, WDT_RST=0, GAP=0, ARM=1,
  V_DRV_PG=1}` erased first, `GAP` = 0 in the pass (superseded in v13.7), `PROOF_ATTEMPTS` ≤ 3,
  `WDO_UNPLANNED`;
- last gasp per power §3.2: `V0_meas`, `V_REQ`, `V_STOP`, `E_adm`,
  `LG_GUARANTEED`; HA attempt `T_HA` 0.8 s guaranteed at 15 F (Q-P2);
  `V_STOP_G` dropped; `F_HOLDUP_DEGRADED` at 9.5 F;
- LOWPK 16.0 VAC, PF 13.5 V, PF cross-check 19.0 / 13.0 V.

**v13.6.1:** lead ruling Q-W7: a wired `open` terminal with peak ≤
`V_OFF_MAX` on both polarities (`open_low`) does not block the close; it
raises `F_OPEN_x` and blocks that output only (§2.3, t6b, §3.4, §5.2).
Q-W8 asks electronics whether `open_low` can occur with v7.4's bands.

**v13.6.2:** merged power v7.4.1 (9f6672e). Lead ruling Q-W8: `open_low`
becomes `open_ok`, meaning `open` on both polarities from a valid window
with no peak condition. It does not block the close, a re-close or the
opposing call; `F_OPEN_x` blocks that output only. The opposing-call
residual is recorded in §5.2, §5.6 and §10.1.

**v13.7:** delta review #8 (comment 7607555659) and the lead's routing;
`docs/gate1` @ 941cae0 merged.
- **#2:** proof rows are evaluated on raw evidence in a fixed order (p1,
  p5, p1b, p2, p3, p4, p6, p7), so `F_MASTER_OPEN` cannot be pre-empted;
  p7 covers the deadline. `proof_resv` is written and verified before
  `REQ_M` rises, so an interrupted proof is non-passing on the next boot.
- **#4:** the proof never touches `GAP` (hardware Y1 hold kept through
  min-off); one authoritative witness read immediately before the flag
  commit.
- **#6:** no valid ring → step 4 skipped; HA attempt only on an open
  session, TX pause after its frame, burst allowance `ΔV_TX` (prov); supply
  operation at 17.5 VAC is separate from call availability.
- **#1:** quadrature outside-feed residual recorded beside Q-W8 (§5.2,
  §5.6, §10.1).

**v13.7.1:** power v7.5 (`docs/power73` @ 5ea0d50) merged and adopted:
`ACF_SEEN` (byte 1 bit 1) and the v7.5 proof steps (`PROOF_ATTEMPTS`
incremented first, both latches cleared and read 0, no read after the
commit, pass needs `ACF_SEEN` = 0 ∧ `GAP` = 1); `OFF_COVERAGE` in `off`;
the 70° phase bound in the residual; `RING_VALID` (no history: 2.55 V,
nothing guaranteed), `V_MAX50`, the new `V_STOP` and `E_adm`,
`LG_STOP_EARLY`; `F_HOLDUP_DEGRADED` at 10.0 F; backlight off with no lit
frame. Q-P3 resolved. In the v13.7 paragraph above, "TX pause" and
`ΔV_TX` are superseded.

**v13.8:** delta #9 lead ruling (comment 7607839279); `docs/gate1` @
f35fba9 merged. The last-gasp guarantee is outputs stopped plus the
flash persist with ≥ 25 % reserve at the persist end. The HA event is
one best-effort attempt, still gated by `V_MAX50` / `V_STOP` and never
drawn from the reserve. This supersedes "guaranteed HA" in the v13.5,
v13.6 and v13.6.x paragraphs above and in Q-P2. Wording only; the
admission rules are unchanged.

**v13.8.1:** review #8 item 8 via UX (66f753c). `off_confirmed` (which
accepted `open`) is renamed `not_energised` for timing, release and the
interlock; new `off_verified` (`out` = `off`, qualified; never `open`) is
the only basis for "off" / "all outputs off", the shutdown confirmation
and HA/UI; `close_ok` = `TS_SAFE` ∨ `open_ok` names the close and
interlock gate. Naming and wording only; no behaviour change.

v12.1–v12.5 are in git history (2d2b2e5).

**v12 (2026-12-10 Pacific)**, on `docs/gate1` @ 6b1c158. This is a rewrite for
the lead's rescope ruling (issue #1 comment 7604882437, Stefan 2026-12-10). The
design is now a conventional solid-state one:

- one isolated MOSFET AC switch per output (W1, Y1, G);
- a hardware W1/Y1 lockout in the drive logic that holds **both** off if both
  drives are asserted;
- a master switch in the R feed (**required**, Stefan, lead message after
  UX v10);
- a watchdog IC that cuts every drive;
- an AC-present detector that opens every output within 2.0 s of R/C loss;
- terminal voltage sense;
- an external mechanical low-limit thermostat wired R–W at the furnace or
  zone controller.

There are no relays and there is no electronic frost backstop. Everything v11.1
had for relays, K_S/V_KS, kicks, latch banks and addressed clears, the dynamic
PCT, the backstop (BS_*, NTCs, trip records), TS_HI/F_EXT and the M-row fault
matrix is **removed**. v11.1 is in git history (89176f5) if anything there is
needed for v2.

Kept with no change in meaning:

- modes, setpoints and hysteresis;
- compressor and furnace timing;
- fan sequencing;
- the firmware frost floor (5 °C, admin-only);
- the dew-point backstop;
- BLE sensors;
- the HA WebSocket API;
- ntfy;
- roles and PINs;
- wall time.

Error and alert codes are renumbered (§5.3, with an old-to-new map).
UX-visible changes are in §10.3.

**Signal names and timings** follow power-architecture v7.1 §9.1
(`docs/power7` @ dccae10; issue #1 comments 7605232509, 7605416207). Values marked
[proposal] are firmware proposals with a rationale; [Gate 2] values come
with part selection. Neither is a fact.

**Requirements.** `requirements.md` at 6b1c158 still describes relays, a
hardware backstop and the ≤ 60/80 ms single-fault bounds. This spec follows the
lead's rescope ruling where they differ (§10.2 lists what requirements needs).

---

## 0. Scope

In scope: firmware control behaviour, the shared state map, the scheduler and
watchdog policy, output supervision from terminal sense, AC loss, faults and
alerts, the dew-point backstop, BLE, the Home Assistant contract, ntfy and
tests.

Owned elsewhere:

- **hw-electronics:** the switches and gate drivers, the hardware lockout, the
  master switch, the watchdog IC, the AC-present cut-off, the terminal
  senses, the power supply and hold-up. Firmware's needs are in §9.1.
- **hw-ux:** words and layout. This spec defines signals and reason codes.
- **hw-lead / Stefan:** site facts, policies and installation holds.

**Not assumed:**

- That all outputs off is a safe *thermal* state. It is the safe *electrical*
  state. Freeze protection when the thermostat is dead comes from the external
  mechanical low-limit (§2.7) and from monitoring outside the device (§7.5).
- That Wi-Fi, HA or the cloud is present. No control function depends on them.
- That the equipment runs. Terminal sense shows voltage at the thermostat's
  terminal, not a running furnace or compressor.

**Safety layering** (from the rescope ruling):

| Layer | Provides | Not provided |
|---|---|---|
| Equipment safeties | Furnace high-limit, the condenser's own protections | Anything the thermostat can check |
| Hardware | Drives default off on reset, hang (watchdog) and AC loss (≤ 2.0 s); W1/Y1 lockout in the drive logic | Zero overlap under every fault; detection of anything |
| Firmware | Timers (min-off/min-on, changeover), the W1/Y1 interlock, stuck-on / not-responding detection (≤ 0.25 s to master open), opening the master to tell a stuck switch from outside power, frost floor, alerts | Proof that equipment runs |
| Site | Mechanical low-limit at the furnace or zone controller, monitoring and alert delivery independent of the thermostat, manual R–W override | — |

---

## 1. Firmware structure and scheduler

### 1.1 Layers

```
 sensors ─► [L1 Sensing & selection] ─► T_ctrl, RH, ages, quality
 mode/SP ─► [L2 Demand controller] (replaceable; §8) ─► desired demand + reason
            [L3 Supervisor] state map (§2), timers, prerequisites, interlock,
                            frost, dew point, fault responses (§5)
            [L4 Output driver] REQ_W1/Y1/G, REQ_M, ARM_SET, CLR_GAP, terminal sense
                               evaluation, WDI
            [power manager] AC loss, hold-up, last gasp (§2.4)

 outside the thermostat: mechanical low-limit R–W at the furnace / zone controller
```

- Only L3 writes L4. L2 cannot bypass L3. L3 can remove a demand at any time
  for a protective reason, delay one for a timer or a prerequisite, and add
  heat demand only for the frost floor (§3.6).
- L1–L3 work on **logical channels** W1, Y1 and G. L4 maps each channel to
  its request pin `REQ_W1`, `REQ_Y1`, `REQ_G`. This keeps the v2 adapter
  possible (§2.8).
- Timers use the monotonic `esp_timer` clock, never wall time. Wall time
  (SNTP only; there is no RTC) is used for display, logs, HA command freshness
  and the optional night setback (§2.9).
- L1–L3 are plain C with an injected clock, sensor feed and output model, so
  the same code runs in host tests (§9.2).

### 1.2 Scheduler

| Activity | Period | Work |
|---|---|---|
| **Sense** | ADC stream ≥ 8 scans per half-cycle (DMA); **classification every ≤ 100 ms** (power v7.3 §5.7) | bursts `TS_C`, `TS_R`, `TS_W1`, `TS_Y1`, `TS_G`, `TS_RHSW`, `TS_R`, `TS_C` (power v7.3 §5.7); e per valid burst; read the status bytes; `TS_STATE_x` over the last 6 cycles; update the output supervisor (§2.3). No output changes except a protective drop (§2.3, §2.4). |
| **Fast tick** | every **1.0 s**, re-anchored to the previous WDI edge | One timer step; the interlock check (§3.4); the full-tick age check (≤ 12 s); then one WDI kick (§1.3) |
| **Full tick** | every **10 s** and on events, run inside a fast tick | L1 evaluation, L2 demand, L3 supervisor, L4 command, state-map publish |
| Event ticks | user or HA command, sensor reading, `AC_FAIL` IRQ, a sense mismatch | Full tick at the next fast tick (≤ 1 s); `AC_FAIL` is handled at once (§2.4) |
| Built-in T/RH | 30 s [proposal] | I²C read inside a full tick |
| BLE windows | §6 | Radio |
| Wi-Fi | ESP-IDF light sleep, DTIM 3 | Self-heating (§1.4) |

- The control task is the highest-priority application task. It is the only
  writer of `REQ_x`, `REQ_M`, `ARM_SET`, `CLR_GAP`, `RUN_HOLD` and `WDI`. No ISR, peripheral (LEDC, RMT,
  MCPWM) or GPIO-matrix route drives them. A build-time check enforces it.
- The `AC_FAIL` ISR only timestamps and wakes the control task (Y1 is
  already off in hardware; §2.4).
- **Flash slot.** NVS and OTA flash operations run right after a kick, one
  ≤ 4 KB erase or write per slot. The operation's worst case must leave
  ≥ 300 ms before the next kick (the flash part's maximum erase time is
  HD-5).
- Protection timers are checked every fast tick. A timer ends at most ≈ 1.1 s
  late, which is the conservative direction for min-off, min-on and
  changeover.

### 1.3 Watchdog kick policy

The watchdog is a **TPS3430** (power v7 §5.6): window tWDL 680–920 ms,
tWDU 1360–1840 ms; the kick is a **falling `WDI` edge**. `WDI` has a 10 kΩ
pull-down and idles **low** (review F4). On expiry its WDO
**resets the MCU** (CHIP_PU) **and clears `ARM`**, which drops every EN
(`REQ_M` included, so the master opens) and removes `V_DRV` from every
driver.

| Rule | Firmware |
|---|---|
| Who kicks | Only the control task, as the **last step of a fast tick whose checks passed**. Never a timer ISR, peripheral or other task. |
| Checks before a kick | A full tick ran within 12 s; a terminal classification ran within 200 ms; L3 and L4 agree on every request (the `REQ_x` pin read-back matches the command); the status byte was read this tick; no internal error is pending. |
| Pulse | `WDI` idles low; a kick drives it **high for 10–100 µs** and returns it low, and that falling edge is the kick (power v7.3 §5.6). Interrupts masked for the pulse. A stuck-high or stuck-low `WDI` gives no edges, so the watchdog fires. |
| Spacing | Every 1000 ms; **never < 950 ms or > 1300 ms** edge to edge (v7). Never "catch up" with an early or doubled pulse. |
| Late | If a kick would fall outside the spacing, no pulse is sent and the watchdog is allowed to fire. Firmware also drops every `REQ_x`, `REQ_M` and `BL_PWM` itself (second path). |
| **No kick before the proof** (power v7.3 §5.6) | After **any** reset (POR, WDO, panic, task WDT, ESP32 brown-out, software, OTA, user) firmware sends **no** kick until the boot `ARM` proof (§5.5) has completed, pass or fail. The proof withholds kicks, so WDO fires ≤ tWDU (1.84 s) after the last kick at whatever phase the reset happened (an MCU-only reset does not restart the TPS3430 window, TI TPS3430 §7.4.1). Every session that kicks therefore starts from a WDO or POR edge. No kick from the bootloader or a boot stage |
| First service | On the boot where the proof completes: **1200–1300 ms after the MCU leaves reset** (CHIP_PU high), timed from boot (power §5.6: 970–1300 ms into the 920–1360 ms open window whether WDI is ignored for tRST after release or not). The proof's pass check and `CLR_WDR` step finish before 1200 ms. Bench W9 measures boot-to-first-kick; if the image cannot reach it, Gate 2 lengthens the window with C_WD |
| **Planned resets** (release OTA, user, last-gasp step 5) | Every request low; proof steps 1–3 (§5.5: witnessed clear, `ARM` read, flag written with the planned reason for the log); then kicks withheld, so WDO resets the MCU and serves as the next boot's proof WDO. `esp_restart()` is not used in release images. MCU-only resets (panic, task WDT, ESP32 brown-out, and `esp_restart()` in test images only) are faults or synthetic injections, never a release path |
| Firmware hang | WDO resets the MCU and clears `ARM`: every output and the master off in hardware. Boot rules apply (§3.7). |
| UI-task hang | The ESP-IDF task watchdog covers the UI task and resets the MCU the same way (v7 §9.1). |

**No stale "Calling" on a hung device** (lead, UX v10 §8.2 item 7; v7
§5.6). `BL_PWM` and `PANEL_RST` have pull-downs, so the panel is dark and
held in reset while the MCU is in reset. Firmware's side:

1. At boot `BL_PWM` stays low until a frame has been **drawn from current
   state** (the first one says "Starting up"; never a cached screen).
2. The reset is recorded as `last_reset {reason ∈ power_on, ac_loss,
   watchdog_test, safety_watchdog, panic, task_wdt, brownout, ota, user,
   unexplained; at}`.
   A WDO reset is attributed from the watchdog-reset latch `WDT_RST`
   (power v7.3 §5.6; status byte 1 bit 0; no safety role). The ESP32-S3
   reports a CHIP_PU reset as power-on, so the reason alone cannot separate
   a cold start from a WDO. A cold start reads `WDT_RST` = 0 (the CLR RC
   outlasts tRST; power design limit, bench W8(a)). Attribution:
   - ESP32 reason power-on and `WDT_RST` = 0 → `power_on` (or `ac_loss`
     with a shutdown record), subject to the proof's step 0 check. A 0 at
     power-on is **not** a clear edge and is never used as one;
   - `WDT_RST` = 1 with a self-test flag that passes (§5.5 step 4) →
     `watchdog_test`; the flag carries the reason of the boot that wrote
     it, so a planned or MCU-only reset is reported as that reason with
     `wdo_follow = true` and does not count as a safety watchdog;
   - `WDT_RST` = 1 with no flag → `safety_watchdog` (a hang, or the
     unplanned WDO that follows an MCU-only reset before its flag was
     written; the conservative reading), logged `WDO_UNPLANNED` with the
     ESP32 reason;
   - ESP32 reason panic, task WDT, brown-out or software → that reason; the
     proof then runs on this boot;
   - while `F_WDT_LATCH` holds, `WDT_RST` is not trusted: resets are
     `unexplained` unless the ESP32 reason names them.

   `WDT_RST` = 1 counts as evidence only if this device **witnessed it at
   0** after the flag was written (§5.5 steps 1–2; power v7.4 §5.6). Only a
   clocked `CLR_WDR` edge is a firmware clear; the POR clear proves
   nothing. A latch that will not clear is `F_WDT_LATCH` and the device
   stays unarmed (review #7 F4). The ESP32 reset reason is the cross-check
   (FM29). `panic`, `task_wdt` and `safety_watchdog` count toward A12.
3. The display task shows a call word ("Calling for …", "Waiting",
   "Ending") only from a state snapshot whose control-tick stamp is < 5 s
   old [proposal]; otherwise "Thermostat not responding", with the setpoint
   controls hidden. This covers the seconds before a reset fires.
4. The HA heartbeat carries the same stamp (`ctrl_tick`, §7.2).

### 1.4 Resource envelope

With C power, energy does not limit features. The binding limits are:

- **self-heating** at the built-in sensor: backlight, radio, CPU and the switch
  drivers warm the enclosure (HD-6);
- **input VA**: ≤ 4.5 VA RMS over a sliding 10 s window with no AC
  return, ≤ 4.7 VA with one return, ≤ 6.7 VA over 200 ms [req; lead
  ruling on power v7.3]. Power v7.3 budgets it at **100 % Wi-Fi TX
  airtime** (≤ 4.26 VA predicted, provisional until bench P1), so it does
  not depend on any firmware airtime rule;
- **radio coexistence**: BLE and Wi-Fi share 2.4 GHz.

| Item | Rate / cap [proposal] |
|---|---|
| BLE tracking | 1 window per sensor per R = 2 min; 2 s nominal, ≤ 4 s |
| BLE wide scan | 70 s; ≤ 1 per 30 min per device |
| BLE duty cap | ≤ 10 % of any rolling hour; over the cap a window is skipped and counted as a miss |
| Wi-Fi | Associated, light sleep, DTIM 3; TX power ≤ 19 dBm (stack cap) |
| **Radio stack TX caps** (power v7.3 §9.1; defence in depth only) | `esp_wifi_set_max_tx_power(76)` (19 dBm) and 802.11b rates disabled with `esp_wifi_config_11b_rate(WIFI_IF_STA, true)` where the AP allows it; set in the board revision's build configuration. No limit depends on them (P1(f) records their effect). There is **no application airtime rule** (lead ruling; v13.3's ledger is withdrawn). Reconnect attempts ≤ 1 per 10 s [proposal] for radio coexistence only |
| HA push | `state` deltas ≥ 1 s apart per field; sensor values ≥ 10 s apart; `heartbeat` after 30 s of silence |
| ntfy | Per alert change; the same code ≤ 1 per 30 min; ≤ 10 per hour |
| Display | QSPI panel with frame memory: render on change, then idle |

v11's charge governor, backlight caps and charge inhibit are dropped. Power
v7 needs **no backlight cap in any call state** (v7 §3.3); the only
firmware charge control is `CHG_INH` for a hot cell (§2.4).

**Room-temperature compensation.** A model keyed on backlight level, output
state (the gate drivers draw a little) and radio duty corrects the built-in
reading. Coefficients come from bench TH2 per board revision. Until then the
correction is zero and the quality is `uncompensated`. The dew point uses raw
values (§4.1).

---

## 2. Shared state map (firmware, UI and HA use the same signals)

The UI and HA render these signals and derive nothing themselves.

### 2.1 Top-level signals

| Signal | Values | Set by |
|---|---|---|
| `profile` | `direct`, `demand` | installer |
| `delivery` | `forced_air`, `radiant` | installer |
| `power_source` | `c_direct` (bench: `dc_injected`); `c_adapter` reserved for v2 (§2.8) | installer |
| `terminals` | set ⊆ {W1, Y1, G} | installer |
| `master` | `open{reason ∈ arm, ac_loss, fault}`, `admitting` (gates, including the start-up Y1 min-off wait), `probing`, `proving`, `closed`, `closed{heat_on_master}`, `check{reason ∈ stuck_check, recheck, daily_test}` (§2.3.2); always fitted (required) | L4 |
| `sense` | `qualified`, `unqualified{reason}` (§2.3) | L4 |
| `mode` | `off`, `heat`, `cool`, `fan` (`fan` = fan-only, only if G is configured) | user, HA |
| `fan` | `auto`, `on` (only if G is configured; F6). `auto`: G per §3.2. `on`: G runs for the whole of every heat and cool call, overrun included | admin, HA admin |
| `control` | `normal`, `safe_mode`, `commissioning` | L3 |
| `power` | `dc_injected`, `ok`, `low`, `lost`, `shutdown` (§2.4), with `lost_at`, `last_dip {at, duration_s}` and `dips_24h` | power manager |
| `last_reset` | `{reason ∈ power_on, ac_loss, watchdog_test, safety_watchdog, panic, task_wdt, brownout, ota, user, unexplained; at}` (§1.3) | boot |
| `holdup` | `charging`, `ready`, `degraded`, `hot`, `fault` (§2.4) | power manager |
| `time` | `unknown`, `synced` (§2.9) | time service |
| `frost` | `disabled`, `armed`, `active`, with `setpoint` (°C) and the floor (§2.6) | L3 |
| `w1_external` | `none`, `energised`: shorthand for `src[W1] = external` (§2.3; expected cause: the low-limit) | L4 |
| `low_limit` | `{state ∈ confirmed, not_confirmed; at?; by?; setting_c?}` (§2.7) | installer |
| `wiring_check` | per terminal result and R–C result, with `at` and `by` (§2.7) | L3 |
| `commissioning_check_due` | bool (§2.7) | L3 |
| `ntfy` | `off`, `ok`, `failing{reason}` (§7.6) | push service |
| `pin_lockout` | per PIN `{locked_until?, failures}`; device-local, never published in full | UI |
| `call[ch]` | §2.2 | L3 |
| `drv[ch]` | `0` / `1`: the drive GPIO as read back | L4 |
| `out[ch]` | voltage evidence (§2.3) | L4 |
| `src[ch]` | inferred source (§2.3) | L4 |
| `hold[ch]` | `{kind ∈ timer, condition, none; reason; remaining_s?}` | L3 |
| `source` | `{id, value, age_s, state ∈ fresh, stale, fallback, none}` | L1 |
| `ota` | §2.5 | OTA manager |
| `alerts[]` | §5.3 | L3 |
| `ha_link` | §7.3 | HA API |
| `last_change` | `{origin ∈ local, ha, frost, schedule, installer; role ∈ user, admin, installer; ha_user_id?; at}` | L3 |

The **effect query** `preview(mode', setpoint') → {per-channel call, hold}`
is a pure function of L2 and L3. The UI uses it for the predicted-effect line
(UX §8).

### 2.2 Call state per logical channel

| `call[ch]` | Drive | Meaning | UX word |
|---|---|---|---|
| `NOT_CALLING` | off | No demand | Not calling |
| `WAITING` | off | Demand held only by thermostat timers; `remaining_s` exact | Waiting |
| `HELD` | off | Demand blocked by a condition with no fixed end (reason) | Held |
| `CALLING` | on | Commanded on; evidence in `out[ch]` | Calling for … |
| `ENDING` | on | Demand ended; held on by min-run, `D_MIN_ON` or fan overrun; `remaining_s` exact | Ending |
| `FAULTED` | off | Channel latched by a fault (§5) | Output fault |

- If a timer and a condition both hold a demand, the state is `HELD`. The
  condition is what the user can act on. `hold` carries the condition reason
  and, as a secondary field, the longest remaining timer.
- When the condition clears, the state is `WAITING` if a timer still runs,
  otherwise prerequisites are checked (§3.5).
- If demand drops while `WAITING` or `HELD`, the state is `NOT_CALLING`. If
  it returns, timers are re-evaluated, not restarted.
- **Condition reasons never carry a primary time.** `remaining_s` belongs to
  timer reasons only (`R_BOOT`, `R_ADMISSION`, `R_MIN_OFF`, `R_CHANGEOVER`, `R_CYCLES`). `R_ADMISSION {remaining_s, cause ∈ boot, ac_return, check, release}` is the Y1 min-off wait of §2.3.2 close step 3 (`master` = `admitting`).
  Condition reasons: `R_NOT_READY`, `R_FAULT`, `R_NO_AC`, `R_OTHER_ON`,
  `R_W1_EXTERNAL`, `R_Y1_EXTERNAL`, `R_NO_TEMP`, `R_DP_RISK`, `R_DP_INPUT`, `R_FROST`,
  `R_FAN_FAULT`, `R_FAN_FIRST` (transient), `R_CHECKING` (transient,
  ≤ `T_CHECK`, §2.3.1).
- **`R_MIN_OFF` cause** (F11): optional `cause ∈ {call_end, boot,
  power_dip, protective_stop, fault}` so the UI can say why ("after power
  dip"). It never changes the timer.
- `R_NOT_READY` is never the only signal for safe mode or setup; those are
  published as `control`.

### 2.3 Output supervision from terminal sense

**Topology** (power v7.3 §5, §5.7):

```
R ─ F1 ─┬─ Q_M ─ Rh_sw ─┬─ Q_W ─ W1     Q_x: back-to-back MOSFETs + TPSI3050
        └── R_probe ──┘ │                R_probe 9.4 MΩ: Rh_sw readable with Q_M open
         (TS_RHSW)      ├─ Q_Y ─ Y1     TS_x: terminal side, both polarities
                        └─ Q_G ─ G
EN_W = REQ_W1 ∧ ¬REQ_Y1 ∧ ARM          EN_G = REQ_G ∧ ARM
EN_Y = REQ_Y1 ∧ ¬REQ_W1 ∧ ARM ∧ ¬AC_FAIL ∧ ¬GAP      EN_M = REQ_M ∧ ARM
LOCKOUT_BOTH = REQ_W1 ∧ REQ_Y1 (status)
```

- Every `REQ_x` has a 10 kΩ pull-down: a reset, floating or shorted pin
  leaves outputs off. Both W1 and Y1 requested → **both off**.
- `ARM` is a latch: set by an `ARM_SET` rising edge only while WDO is high,
  the V_SYS supervisor is OK, `HOLD_TRIP` = 0 and `AC_FAIL` = 0; cleared by
  WDO, brown-out or `HOLD_TRIP`. Both hardware cut paths act **through**
  `ARM`. Q_M is closed only when `ARM` ∧ `REQ_M`; hardware never closes it.
- **After a software reset or panic without WDO, `ARM` may still read 1**
  with every output open (REQ pull-downs) and `GAP` unchanged (power §3.5).
  Firmware treats that as "previous session armed", never as proven: the
  boot `ARM` proof (§5.5) and the pre-close probe (§2.3.2) run before
  `REQ_M`.
- `REQ_M` is decided only by the master table (§2.3.2).
- The **status bytes** are read at every classification. Byte 0: `ARM`,
  `AC_FAIL`, `GAP`, `HOLD_TRIP`, `PF`, `LOCKOUT_BOTH`, `CELL_OV`,
  `V_DRV_PG`; byte 1 bit 0: `WDT_RST`.
- **Terminal sense** (power v7.3 §5.7). Each burst samples C, R, W1, Y1,
  G, Rh_sw, R, C (`TS_C`, `TS_R`, `TS_W1`, `TS_Y1`, `TS_G`, `TS_RHSW`,
  `TS_R`, `TS_C`) in ≤ 80 µs, ≥ 8 bursts per half-cycle; R and C are
  interpolated to each terminal's sample time. Per sample
  **e = (v_T − v_C) / (v_R − v_C)**, polarity = sign(v_R − v_C), so e ≈ 1
  means "at R" and e ≈ 0 "at C" on **both** polarities, wherever the bridge
  holds logic ground. Error ± 0.04 [calculated].
- **Validity** (power v7.3): a burst is valid only if |R2 − R1| and
  |C2 − C1| are ≤ slope + 1 % FS, no channel is within 1 % of a rail, and
  |v_RC| ≥ 70 % of the half-cycle peak and ≥ 8 V. A half-cycle is valid
  with ≥ 4 valid bursts; a window with ≥ 10 of its 12 half-cycles valid.
  Invalid bursts and half-cycles are no evidence.
- **`F_SENSE_REF`** (FM34): the half-cycle |v_RC| peak differs from `V_AC`
  by more than ± 10 % for 3 half-cycles. Every terminal is then
  `AMBIGUOUS`; `sense` is unqualified; nothing closes or re-closes until it
  clears (E5, path B).
- Per terminal, polarity and valid half-cycle (e_max, e_min over the valid
  bursts): **POWERED** e_min ≥ 0.80; **CONFIRMED_OFF** e_max ≤ 0.10;
  **OPEN** 0.15 ≤ e_max ≤ 0.70 ∧ e_min ≥ 0.05 (provisional, bench T1);
  otherwise **AMBIGUOUS**.
- **`TS_STATE_x`** from `T_WIN` = 6 consecutive cycles (100 ms at 60 Hz,
  120 ms at 50 Hz), re-classified every ≤ 100 ms: `FULL` (POWERED on both
  polarities), `HALF_POS` / `HALF_NEG` (POWERED on one polarity in every
  valid cycle), `OFF` (CONFIRMED_OFF on both polarities in a valid
  window), `OPEN` (likewise), `AMBIGUOUS` (anything else, **including an
  invalid window or `F_SENSE_REF`**) and `NO_AC` (`AC_FAIL`, `V_AC` < 16
  VAC, or within **`T_BLANK` = 3 cycles** of a command on that terminal or
  on Q_M). **`AMBIGUOUS`, an invalid window, `NO_AC` and `F_SENSE_REF` never
  satisfy `OFF`, verified-off, a `PROBE` pass, a release or any close**
  (power v7.3 evidence rule). No prior state is carried.
- With Q_M open and every EN low, Rh_sw sits in the **PROBE** band (e ≈
  0.2–0.6 on both polarities; provisional, Gate 2, bench T5): `TS_RHSW` =
  `PROBE`.
- The low-limit closes R–W at the furnace or zone controller, so W1 reads
  powered while it calls.

**Sense qualification.** `sense` = `qualified` only when, for the current
window: both status bytes read and every request read-back matches the
command; the window valid and no `F_SENSE_REF`; `TS_RHSW` is neither
`NO_AC` nor `AMBIGUOUS`; `TS_RHSW` agrees with the master (closed → `FULL`; open →
`PROBE`, or the masked pattern of the known shorts `K`, §2.3.2); and no
E5/E6 is active. e is a ratio to
|v_RC|, so `power = low` does not unqualify it. Otherwise `sense` =
`unqualified{reason}`. A `TS_RHSW` that does not read `PROBE` with the
master open is a probe finding (§2.3.2), never attribution evidence.
Nothing is attributed, confirmed off or classified as a fault from
unqualified sense.

Three layers per channel, never merged into one word (review F8):

| Layer | Field | Values |
|---|---|---|
| Intent | `call[ch]` (§2.2) and the raw request `drv[ch]` (0/1, read back) | What firmware wants and drives. Proves nothing at a terminal |
| Voltage evidence | `out[ch]` | below |
| Inferred source | `src[ch]` | below |

**`out[ch]`, voltage evidence** (`TS_STATE_x`, lower case):

| `out[ch]` | Meaning |
|---|---|
| `full` | R (from somewhere) on the terminal, both polarities. Not that equipment runs |
| `half_pos` / `half_neg` | R on one polarity only: a single-FET short, one FET open while driven, or an outside half-wave. **Counts as powered** |
| `off` | Held at C by a load: `CONFIRMED_OFF`, e_max ≤ 0.10 **and** per-half-cycle peak \|v_T − v_C\| ≤ `V_OFF_MAX` = 1.5 V (power v7.4; volts = e × \|v_R − v_C\| from the same burst, δ ≤ 0.9 V) **and `OFF_COVERAGE`** (power v7.5: a valid burst ≤ 24° after the window start and ≤ 24° before its end, no gap > 46° between valid bursts). A low-e reading above 1.5 V, or without coverage, is `ambiguous` |
| `open` | No load seen. Master closed: configured → `F_OPEN_x` (best effort, below); master open: "not powered". On a configured terminal `open` is **not** `TS_SAFE`; from a valid window on both polarities it is `open_ok` (below; lead rulings Q-W7/Q-W8, §2.3.2 t6b) |
| `ambiguous` | None of the above, an invalid window, or `F_SENSE_REF`. Never off, never open. Unrequested W1/Y1: treated as possibly powered (§2.3.1) |
| `no_ac` | `AC_FAIL`, `V_AC` < 16 VAC or the AC-loss cross-check (§2.4): **no evidence**. W1/G may be riding through and an outside feed may be live |
| `unknown` | `T_BLANK` after a command (power's `NO_AC` for that reason), no complete window yet since it, or `sense` unqualified. Previous values withdrawn; nothing affirmative is shown (§2.3.2 rendering) |
| `not_present` | Channel not configured |
| `bench` | `power = dc_injected` |

**`src[ch]`, inferred source:**

| `src[ch]` | Inferred from |
|---|---|
| `none` | `off`/`open`, not requested |
| `thermostat` | Powered, `drv` = 1, master closed |
| `unrequested` | Powered (or `ambiguous` on W1/Y1 for `T_AMB`), `drv` = 0, before the check (G: while deferred) |
| `checking` | §2.3.1 in progress |
| `stuck_on` | Fell to `off`/`open` with the master open (§2.3.1) |
| `external` | Stayed `full` with `TS_RHSW` = `PROBE` on both polarities, unmasked, and no other terminal `full` |
| `unresolved` | Any other check outcome: handled as `stuck_on`; `cause` ∈ {`backfeed` (`F_BACKFEED`), `ambiguous` (`F_SENSE_AMBIG_x`), `masked` (powered under a masked probe)} |
| `not_responding` | `off` with `drv` = 1, master closed, qualified, ≥ `T_NO_OUT` |
| `unknown` | `out` ∈ {`ambiguous` (requested, or before a result), `no_ac`, `unknown`} |

**Derived predicates** (used throughout this spec):

- `powered(ch)` ≡ `out` ∈ {`full`, `half_pos`, `half_neg`}. HALF counts as
  powered for every stuck-on rule.
- `not_energised(ch)` ≡ `out` ∈ {`off`, `open`} ∧ `sense` = `qualified`.
  Never true during `no_ac`, `ambiguous` or `unknown`. Used for timing
  origins, release and the interlock's `energised_or_unknown`; it is
  **not** a "verified off" claim, because it accepts `open` (v13.8.1;
  was `off_confirmed`, renamed with no behaviour change).
- `off_verified(ch)` ≡ `out` = `off` ∧ `sense` = `qualified` (the
  `TS_SAFE` reading; never `open`). The **only** predicate behind any
  "off" / "all outputs off" status, the shutdown confirmation, and
  anything HA or the UI reads as off (review #8 item 8).
- `on_confirmed(ch)` ≡ `drv` = 1 ∧ `out` = `full` ∧ `src` = `thermostat`.
- `energised_or_unknown(ch)` ≡ ¬`not_energised(ch)`. The interlock uses
  this, so a missing reading blocks the other channel.
- `safe(ch)` ≡ **`TS_SAFE_x`** (power v7.4 §9.1): `out` = `off` from a
  valid window (≥ 5 of 6 valid half-cycles **on each polarity**), or `open`
  only on a terminal **configured as not wired**. Never during `T_BLANK`,
  `no_ac`, `ambiguous`, `unknown`, an invalid window or `F_SENSE_REF`.
  **It is the only predicate** for opposing-call authorization (§3.4 rule
  2), a close after the probe, and any re-close (§2.3.2). Power v7.4: an
  E1–E3 input (≤ 47 kΩ, pickup ≥ 3.6 V peak) that has picked up reads
  ≥ 2.7 V, so it is never `off` (1.2 V margin) [calculated]. Display words
  use `off_verified`, which never accepts `open`.
- `close_ok(ch)` ≡ `safe(ch)` ∨ `open_ok(ch)`: the interlock and close
  gate wherever this spec says "`TS_SAFE` or `open_ok`" (unchanged
  behaviour). `open_ok` is an accepted residual, never "off".
- `open_ok(ch)` (lead rulings Q-W7, Q-W8; power v7.4.1 §9.1): a
  **configured** terminal reading `open` on **both** polarities from a
  valid window (≥ 5 of 6 per polarity). No peak condition: a true open wire
  reads e ≈ 0.4, about 11 V peak (power v7.4.1). For the master close, a
  re-close and opposing-call authorization it counts like `TS_SAFE`; the
  channel itself is `FAULTED` (`F_OPEN_x`, alarm) and its own calls are
  blocked; the other outputs run. Any `full`, `half_*` or `ambiguous`
  reading still blocks. Power v7.4.1: an E1–E3 load with no outside feed
  never reads `open` (≥ 0.10 margin in e); a shorted own switch reads
  `full`/`half`, never `open`. **Residual (accepted by the lead for
  opposing calls)**: an outside partial feed of ≈ 20–270 kΩ into a
  supported electronic input reads `open` while picked up (§5.2, §10.1).
  The supported load
  envelope is E1–E3; E4/E5 inputs need an installer bleed (lead ruling on
  power v7.4).

Map from v13 `out` (for UX): `dead` → `off`; `open` → `open`; `not_live` →
`off` or `open`; `live` → `full` (or `half_*`); `between` → `ambiguous`;
`settling` → `unknown`; the rest unchanged. `src` `ambiguous` →
`unresolved`. **Installer view** (power §9.1): connected = `off`; not
connected = `open`; powered = `full`/`half_*`; unknown = `ambiguous`,
`no_ac` or `unknown`. Nothing reads "off" while AC is failing.

**Requested channel** (master closed, qualified, `AC_FAIL` = 0), not `full`
for `T_NO_OUT` = 1.0 s [proposal] after `T_BLANK`: `off` (or `V_DRV_PG`
low) → `F_NO_OUTPUT_x`; `half_*` → `F_HALF_OUTPUT_x` (one FET open; the
load may chatter); `ambiguous` → `F_SENSE_AMBIG_x`. Each drops the call and
is `src = not_responding` with that `cause`.

**Protective paths: one endpoint and one deadline each** (review #6 F1;
power v7.3 §5.7). Each deadline runs from **physical onset** (terminal
voltage) to **Rh_sw dead** (Q_M off, load current decayed); load release
adds ≤ 0.1 s [assumption, bench S3]. Power's three evidence paths:

- **A**, onset outside `T_BLANK`: ≤ 0.22 s (60 Hz) / 0.25 s (50 Hz);
- **A′**, onset inside `T_BLANK` (≤ 3 cycles after a command on that
  terminal or Q_M): ≤ **0.27 / 0.31 s**. Firmware calls this bound
  `T_DETECT` and uses it for every clear-evidence path, since an onset may
  coincide with a command;
- **B**, the waveform is `AMBIGUOUS` (partial or high-impedance feed,
  invalid windows, `F_SENSE_REF`): first `AMBIGUOUS` window, then
  **`T_AMB` = 2.0 s** (lead ruling), ≤ **2.3 s**.

| # | Trigger | Endpoint | Deadline (60 / 50 Hz) |
|---|---|---|---|
| P1 | Unrequested W1/Y1/G powered, at idle or after its own request drops | `REQ_M` low (master open); during a W1/Y1 call a G trigger is deferred (§2.3.1) | `T_DETECT` from onset (or from the drop): 0.27 / 0.31 s (A/A′) |
| P1B | Unrequested W1/Y1 `ambiguous` for `T_AMB` → `F_SENSE_AMBIG_x`, handled as powered | `REQ_M` low, then §2.3.1 | ≤ 2.3 s (B) |
| P2 | W1 powered during a Y1 call | `REQ_Y1` low | `T_DETECT`; W1 `ambiguous` during a Y1 call: ≤ 2.3 s (B) |
| P3 | Master closed: `TS_RHSW` `OFF`/`OPEN`/`PROBE` (E7) | `REQ_M` low | `T_DETECT` |
| P3B | Master closed: `sense` unqualified (invalid windows, `TS_RHSW` `AMBIGUOUS`) for `T_AMB`, or `F_SENSE_REF` | `REQ_M` low (row 5) | ≤ 2.3 s (B) |
| P4 | Proof sees an unexpected powered reading, or any `ambiguous`/invalid/`NO_AC` reading (§2.3.2 step 5) | `REQ_M` low (abort) | `T_DETECT` from the close |
| P5 | Requested channel not `full` | its request low (`not_responding`) | `T_BLANK` + `T_NO_OUT` + one classification ≤ 1.16 s (availability, not protection) |
| P6 | AC loss with the AC detector working (`AC_FAIL` from DEAD or LOWPK) | Y1 off in hardware; W1/G requests and `REQ_M` low by firmware; `ARM` cleared by `HOLD_TRIP` | Y1 ≤ 10 µs; firmware ≤ `T_C_LOST` + 0.1 s = 1.1 s; hardware alone ≤ **1.63 s** (power §4). Requirement ≤ 2.0 s for thermostat-fed calls with R live |
| P7 | AC detector stuck "present" (FM15) | firmware cross-check: no valid `TS_R`/`TS_C` half-cycle peak ≥ 16 VAC for 0.1 s → treated as `AC_FAIL` (§2.4), `F_AC_SENSE` | firmware ≈ **1.2 s**; hardware backup bound (PF + `HOLD_TRIP`, only if firmware also fails) ≤ **2.6 s**, a backup bound, not the requirement (lead) |
| P8 | MCU hang or kicks withheld | WDO: MCU reset, `ARM` cleared, every output and the master off | ≤ tWDU = 1.84 s after the last kick (§1.3) |

**Path B is a diagnosis path, not a cut-off** (lead ruling on `T_AMB`).
While `T_AMB` runs, nothing is confirmed off, released or closed, and a
new opposing call is blocked by the interlock (`energised_or_unknown`);
a running call continues until the path B endpoint. Requirement wording
(power §9.1): ≤ 1.0 s onset to load release on A/A′, ≤ 2.5 s on B. Bench
pass: FX-RC onset to FX-CM release ≤ 0.6 s on A/A′ and ≤ 2.5 s on B (T6,
F1, F1h; §9.3 S2). A short on a **requested** channel is invisible until
the request drops; P1 then runs from the drop. The classifier judges
whole 6-cycle windows, so a transient shorter than a half-cycle cannot by
itself produce a fault.

**Idle open-wire check** (power §5.7, best effort): every configured
terminal, W1, Y1 and G alike, at idle with the master closed and sense
qualified. `F_OPEN_x` after 10 s `open`. It finds a wire missing at or
near the thermostat; a far-end open on a long cable may read `off` or
`ambiguous` and is **not** detected (bench T1 at 0, 3 and 15 m). An open
wire during a call is not visible; A14 is the cover. Terminal sense never
proves that equipment runs.

#### 2.3.1 Unrequested powered terminal: stuck switch or outside power

Runs when an undriven terminal is `powered` for one window (`T_STUCK`;
P1, paths A/A′), or W1/Y1 is `ambiguous` for `T_AMB` = 2.0 s (P1B, path
B: `F_SENSE_AMBIG_x`, handled as powered), outside `AC_FAIL`, with
`TS_RHSW` and the status bytes readable. On G `ambiguous` is an alarm
only.

1. `src = unrequested`. Drop the opposing call: x = W1 → `REQ_Y1`; x = Y1
   → `REQ_W1`; x = G → deferred to a moment with no W1/Y1 call
   (`F_G_UNREQUESTED` meanwhile). Drop `REQ_M` (`master = check`); `src =
   checking`. This is the P1 action (≤ `T_DETECT`; P1B ≤ 2.3 s).
2. Blank `T_BLANK`, then read one `T_WIN` of every `TS_x` and `TS_RHSW`.
3. Decide (power v7.3 §5.7). Outside power is **never** inferred from
   `TS_x` alone:

| `TS_x` | `TS_RHSW` | Other terminals | Result |
|---|---|---|---|
| `off` / `open` | `PROBE`, or `off` (a short into a load pulls Rh_sw to C) | — | `stuck_on`: `F_STUCK_ON_x`, class = the state that triggered (`FULL`, `HALF_POS`, `HALF_NEG`) |
| `full` | `PROBE` on both polarities, **unmasked** (`K` = ∅) | none `full` | `external` |
| `full` | masked (`off` exactly on `M(K)`, §2.3.2) | — | `unresolved`, cause `masked`: a known short hides other paths, so isolation is not proven (review #7 F2a); never `external` |
| `half_*`, persisting | `PROBE` | — | `F_SENSE_HW` (E5): a single-FET short cannot feed through a probe-fed Rh_sw, but a stuck TS buffer reads exactly this way |
| `ambiguous` (or any terminal `ambiguous`) | — | — | re-read every window with the master open; still `ambiguous` after `T_AMB` with the master open → `unresolved`, cause `ambiguous` (`F_SENSE_AMBIG_x`) |
| `full` | `PROBE` | ≥ 1 other `full` | `F_UNEXPECTED_LIVE` scope `multiple` (row 3); master stays open; installer checks with a meter |
| anything else: `TS_RHSW` `full`/`half_*`; sense lost, an invalid window, `F_SENSE_REF`, `NO_AC` or `AC_FAIL` in the window | | | `unresolved`, cause `backfeed` (`F_BACKFEED`), handled as internal (`stuck_on`). With `TS_RHSW` powered also `F_MASTER_SHORT` |

An outside feed back-fed through a shorted output switch pulls Rh_sw to
`full` (powered), never into `PROBE`, so it is `F_BACKFEED`, never
`external`.

Results (the master's response is in §2.3.2):

- **W1 `external` = `LOW_LIMIT_CALLING`**, A20. The evidence is "W1 powered
  from outside with the master open". Firmware **infers** the low-limit as
  the expected cause but does not know it, nor that the furnace heats
  (review F7). Cooling `HELD (R_W1_EXTERNAL)`; G allowed. A20 is info while
  the room is cold, warning if T_ctrl > `A20_WARM` = 10 °C [proposal] for
  10 min (Q-E5 default: the low-limit senses in its zone).
- **Y1 `external` = `F_EXT_ENERGISED_Y1`** (E2 `ext_energised`, alarm,
  INSTALLER). `REQ_W1` blocked (`R_Y1_EXTERNAL`) while `TS_Y1` is `full`
  or `half_*`, and for **3 cycles** after it reads `off`; G available.
- **G `external` = `F_EXT_ENERGISED_G`** (E3 `ext_energised`); G `FAULTED`.
- **`stuck_on`** = `F_STUCK_ON_x` (E1/E2/E3 `stuck_on`, INSTALLER), with its
  class; **persisted in NVS** in the next flash slot after the master
  response.
- **`unresolved`** = `F_BACKFEED` or `F_SENSE_AMBIG_x` (E1/E2/E3
  `unresolved` with `cause`): handled as
  `stuck_on` for the master table and persisted. The thermostat cannot
  remove R from that terminal; equipment safeties are relied on.
- **Re-check of `external`:** every `T_RECHECK` = 10 min [proposal] at a
  moment with no W1/Y1 call (after 60 min without one, a G call may be
  interrupted ≤ `T_CHECK`). It ends when the terminal is `not_energised`
  with the master closed (A20 clears; E2/E3 `ext_energised` need installer
  ACK, §5.1). Its end is a Y1 dropout for §3.7.
- **G deferred**: a powered, unrequested G does not interrupt a heat or
  cool call. `F_G_UNREQUESTED` (E3 `unrequested`, alarm) at `T_STUCK`; the
  check runs at the first moment with no W1/Y1 `CALLING`/`ENDING`. Until
  then G is `FAULTED` and not requested.
- **G `stuck_on`** (lead): the master is **never** kept open for G; it
  re-closes through the close procedure (type `recheck`, masked probe,
  Y1 min-off gate; §2.3.2) after the check, the fan runs, W1/Y1 stay
  available.
- **Alarm fields:** `{channel, fault, class, master_open, confirmed_off
  (`off`/`open` with the master open), heat_on_master, since}`.
- Two powered unrequested terminals: one check tests both. W1 and Y1 both
  powered: `REQ_Y1` drops at once, then the check.

#### 2.3.2 Master state and priority

`master` ∈ {`open{reason}`, `admitting`, `probing`, `proving`, `closed`,
`closed{heat_on_master}`, `check`}. Evaluated at every classification.

**One close rule** (review #6 F2). `REQ_M` **rises only at step 5 (proof)
of the close procedure below**, for every close: boot, AC return, after a
check or the daily test, after an installer clear, `heat_on_master`, after
sense trust returns, and after a held `F_UNEXPECTED_LIVE` releases. The
hold/force table can only hold `REQ_M` at 1 or force it to 0; no row and no
other paragraph closes the master.

**Hold/force table** (the first matching row decides):

| # | Condition | `REQ_M` | `master` |
|---|---|---|---|
| 1 | `ARM` = 0 (POR, WDO, brown-out, `HOLD_TRIP`), or `ARM` = 1 not yet proven this boot (software reset, §5.5) | 0 | `open{arm}` |
| 2 | `power` = `shutdown` | 0 | `open{ac_loss}` |
| 3 | **Blocking fault, persisted or active:** Y1 `stuck_on`/`unresolved`; `F_STUCK_ON_UNKNOWN`; `F_UNEXPECTED_LIVE`; fault record unreadable (E8) | 0. Only the installer clears it (lead), except `F_UNEXPECTED_LIVE` `single_first`, which firmware releases (below). **This also stops W1 heat**; accepted, alarm with the E-code | `open{fault}` |
| 4 | W1 `stuck_on`/`unresolved`, persisted or active | 0, except while closed by a `heat_on_master` close and no veto holds | `open{fault}` / `closed{heat_on_master}` |
| 5 | Master closed and `sense` unqualified for `T_AMB` = 2.0 s (P3B: invalid windows, `TS_RHSW` `AMBIGUOUS`), or `F_SENSE_REF`, or E5/E6 active. (`proving`: any such reading aborts at once, step 5) | 0 | `open{fault}` |
| 6 | E7 `stuck_open` | 0 (keep commanding open) | `open{fault}` |
| 7 | §2.3.1 check or the daily master test running | 0 for ≤ `T_CHECK` / 1 s | `check` |
| 8 | Master `closed` (reached only through step 6) and rows 1–7 do not apply | **1 (hold)** | `closed` / `closed{heat_on_master}` |
| 9 | Master open and rows 1–7 do not force 0 | the close procedure | `admitting` → `probing` → `proving` |

`power = lost` (0 to `T_C_LOST`): row 5 and the close procedure are
suspended; a closed master stays closed so W1/G ride through (`out` =
`no_ac` is not a sense fault); an open master stays open. Row 2 applies
from the shutdown commit.

A row-5 open with no E5/E6 (a transient loss of trust) starts a new close
only after `sense` has been qualified for 10 s [proposal]; 3 such opens in
1 h → `F_SENSE_HW` (E5).

**Close types.** Each runs steps 1–6 in full; none skips the probe or the
proof.

| Close type | Extra prerequisite |
|---|---|
| `boot` | `ARM` proven this boot (§5.5) |
| `ac_return` | `AC_FAIL` clear ≥ 1 s and `V_AC` ≥ 19.2 VAC (§2.4) |
| `recheck` | the §2.3.1 result, daily test or `T_RECHECK` result permits it: G `stuck_on`, any `external`, `F_MASTER_SHORT`, nothing found |
| `installer_clear` | the clear is recorded (role, time, code) |
| `trust_return` | sense qualified for 10 s after a row-5 open without E5/E6 |
| `released` | `F_UNEXPECTED_LIVE` `single_first` released (below) |
| `heat_on_master` | a W1 known short, heat wanted, no veto (below) |

**Known shorts and the mask.** `K` is the set of persisted or active
`stuck_on`/`unresolved` channels, each with its class (`FULL`, `HALF_POS`,
`HALF_NEG`). With the master open, a short in `K` on a loaded terminal
pulls Rh_sw to C through that load. Its **mask** `M(K)` is the set of
Rh_sw polarities expected to read `off`: both for `FULL`; for `HALF_*`
the **conducting** polarity only, while the **blocking** polarity reads
`PROBE` or above (power v7.3.1 Q-W5, FM1h; estimate, bench T5). `M(K)` is
the union over `K`. A masked probe hides any further short on another
channel and **never proves isolation**: no outside-power attribution is
made under a mask (§2.3.1; review #7 F2a). Permitted closes with `K` ≠ ∅
(review #6 F2):

- `K` contains Y1: none (row 3).
- `K` = {G} (lead): every close type. The fan runs; **service continues**
  rather than containing G. A further Q_W/Q_Y short is not visible to the
  probe; the proof finds it (step 5) within `T_DETECT`, and step 3's Y1
  min-off gate applies whatever `PROBE_GATES_CLOSE` says.
- `K` ∋ W1 (alone or with G): `heat_on_master` only.

**Close procedure** (row 9):

1. **`ARM`**: proven this boot (§5.5) and set by a non-actuating `ARM_SET`
   (every `REQ_x` and `REQ_M` low, read back).
2. **Fault gate**: no row 3 fault; with a row 4 fault only a
   `heat_on_master` close; the close type's prerequisite holds; no
   `proof_hold` (step 5). Fault records are read from NVS at boot (§5.5).
3. **Y1 min-off gate** (Q-M1, kept): if Y1 is configured and the
   **effective** `PROBE_GATES_CLOSE` is 0, or `K` ≠ ∅, or the last proof in
   this epoch did not pass, wait until `Y_MIN_OFF` (`D_MIN_OFF`) has run
   from Y1's latest plausible dropout (§3.7). Throughout, `master` =
   `admitting` and each waiting channel shows `R_ADMISSION` with
   `remaining_s` (UX N4) and **`cause`** (UX N8): `boot` (close type
   `boot`), `ac_return` (`ac_return`), `check` (`recheck`, `trust_return`,
   `installer_clear`, `heat_on_master`) or `release` (`released`).
4. **Pre-close probe** (`probing`; power v7.3 §5.7). Every `REQ_x` and
   `REQ_M` low, `AC_FAIL` = 0; blank `T_BLANK`, read one `T_WIN`. Raw
   observations are logged as such; the tables below turn them into the
   result. **Default: anything not listed is no close.**

   **Per-polarity reading** of `TS_RHSW`, `ρ+` and `ρ−` (R-positive and
   C-positive half-cycles), each from that polarity's own half-cycles in
   the window, valid with ≥ 5 of 6 valid half-cycles on that polarity
   (power v7.4 §9.1):

   | ρ | Meaning |
   |---|---|
   | `X` | invalid: fewer than 5 of 6 valid half-cycles on that polarity, `NO_AC` beyond the step's own blanking, `F_SENSE_REF`, `AC_FAIL` or a status-read failure |
   | `O` | `CONFIRMED_OFF` (e_max ≤ 0.10 ∧ peak ≤ `V_OFF_MAX` 1.5 V ∧ `OFF_COVERAGE`) |
   | `A` | `AMBIGUOUS` below the PROBE band (including e ≤ 0.10 above 1.5 V) |
   | `P` | the PROBE band, e 0.20–0.60 (power v7.4 §9.1, still provisional; HD-2, bench T5 sets it per board revision) |
   | `H` | above the PROBE band, below `POWERED` |
   | `W` | `POWERED` (e ≥ 0.80) |

   **Stage 1, Rh_sw** (first matching row; `M` = `M(K)`; "blocking
   polarity" = the non-conducting polarity of a `HALF_*` member of `K`):

   | # | ρ+, ρ− | Result |
   |---|---|---|
   | r1 | either `X` | none; retry next window; still so after 10 s → `F_SENSE_HW` (E5); `F_SENSE_REF` for `T_AMB` → E5. No close |
   | r2 | `O` on a polarity not in `M` | **`F_STUCK_ON_UNKNOWN`** (E11), persisted; no close. A new short into a load, either FET (Q-W5 conducting polarity). With one configured terminal firmware names it |
   | r3 | `A` on either polarity | none; retry every window; for `T_AMB` → `F_STUCK_ON_UNKNOWN` (E11) cause `ambiguous`, persisted; no close. An E4-class load behind a single-FET short reads so (power Q-W5); this is the E4 result, not E11-by-default |
   | r4 | a polarity in `M` reads `P`, `H` or `W` | **mask changed**: the known short no longer pulls Rh_sw to C (load or wire gone, or reading wrong). No close; `K` kept; the `K` fault gains `cause = mask_changed`; only an installer clear |
   | r5 | `W` or `H` on either polarity and any terminal `full` | `F_BACKFEED` on that terminal (`unresolved`, row 3/4); no close |
   | r6 | (`W`, `W`), `M` = ∅ | `F_MASTER_SHORT` (E7 `stuck_closed`, class `FULL`), persisted → stage 2. The proof does not depend on Q_M opening; it checks every output is still off |
   | r7 | `W` on one polarity, `P` on the other, `M` = ∅ | `F_MASTER_SHORT` class `HALF_*` (Q_M single FET; power FM1h) → stage 2 |
   | r8 | `H` on a polarity that is not a blocking polarity (no `O`, no terminal `full`) | none; retry every window; for `T_AMB` → `F_STUCK_ON_UNKNOWN` (E11) cause `unexplained`, persisted; no close |
   | r9 | (`P`, `P`), `M` = ∅ | **clean** → stage 2 |
   | r10 | `O` exactly on `M` (≠ ∅); every other polarity `P`, or `P`/`H` if it is a blocking polarity | **masked** → stage 2 if the close type is permitted for `K`; otherwise none and `master` stays `open{fault}` |
   | r11 | any other combination | no close; retry every window; for `T_AMB` → E11 cause `unexplained`, persisted |

   **Stage 2, terminals** (configured terminals not in `K`; first match):

   | # | Terminals | Result |
   |---|---|---|
   | t1 | any `X` (as above) or `ambiguous` | none; retry every window; after `T_AMB` `F_SENSE_AMBIG_x`: W1/Y1 → `unresolved` (cause `ambiguous`; row 3/4); G → alarm, G excluded from this close and not requested |
   | t2 | any `half_*` | `F_SENSE_HW` (E5); no close. With Rh_sw at most probe-fed, a single-FET short cannot feed a terminal; a stuck TS buffer reads so |
   | t3 | ≥ 2 `full` | **`F_UNEXPECTED_LIVE`** scope `multiple` (E10 `unexpected_live`), persisted; no close |
   | t4 | exactly one `full`, Q_M not yet closed this boot, and it is the **only** configured loaded terminal | **`F_UNEXPECTED_LIVE`** scope `single_first`, persisted; no close (released below) |
   | t5 | exactly one `full`, stage 1 **clean** (r9) | `external` on it (§2.3.1 results); expected powered or `off`/`open` at the proof |
   | t6 | exactly one `full`, stage 1 masked (r10) or master short (r6/r7) | `unresolved` cause `masked` (row 3 for Y1, row 4 for W1, G alarm); no close this attempt; never `external` |
   | t6b | a configured terminal `open` on both polarities (no `full`, `half_*` or `ambiguous`) | **`open_ok`**: `F_OPEN_x` (E1/E2/E3 `open`, alarm) at once, that channel `FAULTED` and its calls blocked; it counts as safe for this close, so go on to t7. `open` on one polarity only is `ambiguous` (t1). `F_OPEN_x` releases when the terminal reads `off`; the installer may instead mark it not wired (lead rulings Q-W7/Q-W8) |
   | t7 | every configured terminal `TS_SAFE` (`off`) or `open_ok` (t6b); unconfigured terminals `off` or `open` | step 5 |

   **Probe current** (power v7.3 §2.3): < 1 µA into a healthy terminal
   with Q_M open, ≈ 17 µA with an output switch shorted (≤ 20 µA with one
   probe resistor also shorted). The supported envelope is **E1–E3** (≤ 47
   kΩ, pickup ≥ 3.6 V peak; lead ruling on power v7.4); E4 and E5 inputs
   need an installer bleed. Bench T5/C2 confirm no pickup inside the
   envelope; firmware makes no pickup claim of its own.
   The probe takes ≈ 0.25 s.

5. **Proof** (`proving`). **Reservation first** (review #8 F2b): before
   `REQ_M` rises, firmware writes `proof_resv {epoch, attempt, cause,
   at}` to NVS and reads it back. A failed write or read-back → no close
   (E8). Then `REQ_M` = 1 with every `REQ_x` low for `T_PROOF` =
   `T_BLANK` + `T_WIN` + one classification (≤ 0.27 / 0.31 s, path A′).

   The proof uses **raw** evidence only: per-polarity window validity
   (≥ 5 of 6), `F_SENSE_REF`, `NO_AC` beyond the proof's own blanking,
   `AC_FAIL` and the status read. The generic `sense` qualification
   (§2.3), which expects Rh_sw `full` whenever the master is commanded
   closed, is **not** evaluated while proving, so it cannot pre-empt p5
   (review #8 F2a). At every classification the rows are evaluated **in
   this order**, and the first match decides; any row but p6 sets `REQ_M`
   = 0 at once (≤ `T_DETECT`):

   | Order | # | Seen during the proof | Result |
   |---|---|---|---|
   | 1 | p1 | `TS_RHSW` `X` on either polarity, or `ambiguous`; `F_SENSE_REF`; `AC_FAIL`; a status-read failure | **abort**, no channel fault; a non-passing proof (below) |
   | 2 | p5 | `TS_RHSW` valid on both polarities and not `full` (`off`, `open`, PROBE band, `half_*`) | `F_MASTER_OPEN` (E7 `stuck_open`; class `HALF_*` if half), row 6. Checked before any terminal row, so a terminal's state cannot hide it |
   | 3 | p1b | any configured terminal `X` or `ambiguous` (Rh_sw `full`) | **abort**; a non-passing proof |
   | 4 | p2 | a terminal not in `K` and not found `external` reads `full`/`half_*` | `F_STUCK_ON_x` (class), persisted, `found_at = proof`, `probe_read ∈ {off, open, masked}`. `off` at a clean probe = **probe miss**: effective `PROBE_GATES_CLOSE` forced to 0 (persisted) |
   | 5 | p3 | a terminal in `K` not powered at its class | **mask changed** (as r4); a non-passing proof |
   | 6 | p4 | a terminal found `external` at step 4 reads `half_*` | `F_SENSE_HW` (E5) |
   | 7 | p6 | `TS_RHSW` `full`; `K` terminals powered at their class; `external` terminals `full` or `off`/`open`; every other configured terminal `off` **or** `open` | continue; pass when `T_PROOF` ends with at least one complete valid window |
   | 8 | p7 | **deadline**: `T_PROOF` ends with no complete valid window, or a valid window matched no row | **abort**, cause `incomplete` or `unexplained`; a non-passing proof |

   **`off` ↔ `open` is not a change** for p6 (review #7 F2b): a loaded
   terminal should read `off` in both, so a shift to `open` during the
   proof is logged and left to the idle open-wire check (`F_OPEN_x`) and to
   the next close, which needs `TS_SAFE` or `open_ok` (t6b).

   **Proof bound** (review #7 F2c, #8 F2b): a load must not be pulsed
   repeatedly.
   - **One non-passing proof per epoch.** An epoch runs from a reset or an
     AC return to the next. A non-passing proof is p1, p1b, p3 or p7, **or
     a `proof_resv` found at boot or AC return** (a reset, WDO, AC loss or
     power loss between `REQ_M` rising and the outcome commit). p2, p4 and
     p5 raise persisted faults that already block the master.
   - **Outcome commit:** on a non-passing proof, firmware writes
     `proof_hold` and reads it back, **then** erases `proof_resv`. On a
     pass it erases `proof_resv` and reads back the erase **before** §3.5
     admits any call. An interruption at any point leaves `proof_resv` or
     `proof_hold`, so the next boot treats it as non-passing; the cost is a
     possible false hold, never a second unbudgeted pulse.
   - **At boot or AC return**, before any probe: `proof_resv` present →
     write `proof_hold` (cause `interrupted`), verify, erase `proof_resv`;
     an unreadable record → `proof_hold` and E8.
   - **`proof_hold`** (persisted, survives reset and AC return): no
     `REQ_M` rising edge. It lifts only by an installer clear, or once the
     readings have **changed and qualify**: the abort cause has been
     absent with `sense` qualified for 10 min [proposal] and two probes
     1 min apart are clean (r9) or permitted-masked (r10) with t7. The
     second way is allowed once per 24 h of op_time [proposal]; a second
     non-passing proof inside that 24 h holds until the installer clears.
     `master` = `open{fault}`, `cause = proof_hold`.
   - It also **restarts Y1's conservative min-off** from the abort time (a
     possible pickup; §3.7); after an interrupted proof the origin is the
     boot or AC return (§3.7), whichever is later. The next close takes
     the step 3 gate, whatever `PROBE_GATES_CLOSE` says.
   - A passing proof always follows a clean or permitted-masked probe with
     every configured terminal `TS_SAFE` or `open_ok`, so passing proofs
     need no budget.

   A short can be energised by a close only if the probe could not see it
   (`open` read, or masked) and only for ≤ `T_DETECT`, once per hold.
6. → `closed` (or `closed{heat_on_master}`). Calls are then admitted by
   §3.5 on re-evaluated demand.

**Releasing `F_UNEXPECTED_LIVE` `single_first`** (power v7.2.1 Q-W2, kept in v7.3; lead,
Q-W3: W1, Y1 or G). With R and C reversed, the terminal's load ties it to
the "R" label, so it can never read `off`. While the fault is held, the
master stays open and firmware classifies that terminal every window. Once
it reads **`off`** (not `open`, `ambiguous` or an invalid window) for one
full window under qualified sense with `AC_FAIL` = 0, firmware clears the fault, logs
`released {terminal, at}` and starts a close of type `released` (from
step 2, with a fresh probe). The release says only that the terminal is
off now; it does **not** establish what powered it (review #6 F2), so no
A20 or `ext_energised` history is written. If the fresh probe sees the
terminal `full` again, rule d applies again. The check also runs at boot
from the persisted record. Scope `multiple` never releases itself.

**Cost of the hold** (not free): while `F_UNEXPECTED_LIVE` holds the master
open, every thermostat call (heat, cooling, fan) is unavailable. On a
W1-only install heat then depends on whatever powers W1 (expected: the
low-limit); A13 and A1 still run. The thermostat never tells anyone to
swap wires: the installer checks with a meter (lead).

**`heat_on_master`** (lead rulings Q-E6 and review F2; power v7.3 §9.1).
The master is closed over a stuck W1 (any class) only while heat is wanted
(mode heat with demand, or frost `active`), with `W_MIN_RUN`/`W_MIN_OFF`
(`D_MIN_ON`/`D_MIN_OFF`), through a `heat_on_master` close, and with **none
of these vetoes**:

- a protective stop for W1 (§3.4 precedence 5): `power` ≠ `ok`, invalid
  T_ctrl without a valid frost source, configuration change, commissioning;
- `sense` unqualified (the masked pattern counts as qualified with the
  master open), or W1 not observed powered while the master is closed for
  it;
- `out[Y1]` ≠ `off` (OFF on both polarities) when Y1 is configured;
- any terminal `ambiguous`;
- any active INSTALLER-class fault other than this E1 and E9 itself (E2,
  E4, E6, E7, E8, E10, E11).

Every Y request is vetoed while the master is closed for it (the hardware
lockout sees requests, not terminals); G is never requested either. In
**safe mode** `heat_on_master` continues only while sense is qualified and
no veto is active; otherwise the master is open. A veto opens the master at
once (min-run ignored). With no valid T_ctrl, only frost demand on a valid
frost-eligible source counts as heat wanted.

State map while it runs (F2): `drv[W1]` = 0; `out[W1]` = `full` (or the
fault's `half_*`) while the master is closed, `off` while open; `src[W1]` =
`stuck_on`; `master` = `closed{heat_on_master}`. `call[W1]` = `CALLING`
while the master is closed for heat, `ENDING` / `WAITING (R_MIN_OFF)` per
the W1 timers, `NOT_CALLING` when heat is not wanted. HA `hvac_action` =
`heating` while the master is closed and `TS_W1` is powered, with
`call_reason`. Screen and HA: "heating continues".

**Q-M1 decision (firmware, recorded; revised in v13.3).** The probe finds
a Q_Y short into a load the probe can see before Q_M closes, but the Y1
min-off gate stays. The **effective** `PROBE_GATES_CLOSE` is 1 only when
all hold:

1. the board revision is qualified: bench T5 (PROBE band), C2 (probe
   matrix) and **PG1** (prov ID; not in bench v8.4, Q-PG1: an injected Q_Y short,
   either FET, into each named contactor family, found at the probe with
   no pickup) pass for **that named board revision** (board constant);
2. the installation's Y1 load is qualified: the installer records
   `y1_load = contactor_qualified` (an electromechanical contactor of a
   family covered by PG1, named in the record), **or**
   `y1_restart_protection = verified`
   (documented OEM anti-short-cycle, or the Q-M2 site check confirms it).
   `y1_load` ∈ {`contactor_qualified`, `electronic`, `unknown`}, default
   `unknown`; electronic or unknown loads never qualify (review #6 F2);
3. no probe miss is recorded on this device;
4. the probe is not masked (`K` = ∅).

Default 0, and it stays 0 until a named board and exact load/OEM evidence
close it (review #7 F2). The cost is accepted (MI heat waits ≤ 5 min after a boot or AC
return; Sun Peaks is unaffected). With it at 1, the residual is a Q_Y short
into a Y1 that reads `open`: energised ≤ `T_DETECT`.

**Persistence:** `proof_resv` (§2.3.2 step 5), `F_STUCK_ON_x`, `F_BACKFEED`, `F_STUCK_ON_UNKNOWN`,
`F_UNEXPECTED_LIVE`, `F_EXT_ENERGISED_x`, `F_MASTER_SHORT`,
`F_MASTER_OPEN`, `proof_hold` (with its epoch and 24 h window), the
probe-miss flag and the `y1_load` /
`y1_restart_protection` record are written (A/B, CRC) in the first flash
slot after the protective action, and survive reset and AC return. Only
the installer clears row 3 and row 4 faults (except the `single_first`
release).

**Unknown shorts with the master closed** (arising in operation): found by
§2.3.1, onset to master open ≤ `T_DETECT`, or at the end of a call on that
channel.

**Rendering predicates** (one schema for screen, HA and ntfy; UX owns the
words; review #6 F8):

| Shown | Only when |
|---|---|
| "Calling for …" (affirmative) | `on_confirmed(ch)` in the current window |
| "Off" / "All outputs off" | every configured channel `off_verified` (`open` never counts; a terminal reading `open` gives "thermostat calls stopped" and its E1–E3 `open`) |
| Intent only ("call sent", "call stopping", "checking") | `out[ch]` ∈ {`unknown` (blanking, checking, probing, proving), `ambiguous`} or `sense` unqualified. The previous word is **never** kept |
| "Power interrupted" | `power` ∈ {`lost`, `shutdown`} or `out` = `no_ac`. Never "off": W1/G may be riding through and an outside W may be powered |
| "Powered from outside" | `src = external`; the cause (for W1 the low-limit) is "expected", never stated as known |
| Fault kind | E1–E3 kind = the `src` value that raised it (`stuck_on`, `unresolved`, `ext_energised` for `external`, `unrequested`, `not_responding`), plus `open`; sub-causes are a `cause` field, not new kinds (§5.3) |

- With the master open and no short, every thermostat-fed terminal is
  unpowered (`F_STUCK_ON_UNKNOWN`'s "all equipment is switched off" is true
  for thermostat-fed loads).
- `unknown`, `ambiguous`, `no_ac` (device) and `offline` (integration)
  never read as off or as calling.

### 2.4 Power: AC loss, ride-through, last gasp

Hardware (power v7.4 §4): `AC_FAIL` = DEAD ∨ LOWPK ∨ PF (status bit and IRQ); LOWPK 16.0 VAC ± 3 %, PF 13.5 V ± 3 % on `V_BUS` (v7.4).
On `AC_FAIL`, **Y1 opens in hardware ≤ 10 µs** (EN_Y) and the `GAP` latch
sets (also set at power-on); **W1 and G ride through** on the hold-up.
`HOLD_TRIP` (an integrator, 1.30–1.60 s of accumulated `AC_FAIL`) clears
`ARM` independently of the MCU. **Cut time** (paths P6/P7, §2.3; power
v7.3 §4): the requirement is ≤ 2.0 s from AC loss for **thermostat-fed
calls with R live** (through Q_M and the output switches). With the AC
detector working, firmware cuts at ≤ 1.1 s and hardware alone (MCU hung)
at ≤ **1.63 s**. With the detector stuck "present" (FM15), firmware's
cross-check below cuts at ≈ 1.2 s; the PF + `HOLD_TRIP` path, which acts
only if firmware also fails, is a **backup bound ≤ 2.6 s** (lead ruling),
not the requirement. Neither path can turn off an independent R–W branch
(the low-limit) or an outside feed on any terminal.

**AC loss** for firmware = `AC_FAIL`, **or** the sense cross-check: no
valid half-cycle with a `TS_R`/`TS_C` |v_RC| peak ≥ 16 VAC rms-equivalent
for 0.1 s (power v7.3 §4 3a, FM15). The cross-check is treated as
`AC_FAIL` for `lost`, `T_C_LOST` and the shutdown; firmware drops
`REQ_Y1` itself (EN_Y does not see it), and `F_AC_SENSE` (E6) is raised if
the hardware `AC_FAIL` disagrees.

| `power` | Entry | Outputs | Device |
|---|---|---|---|
| `dc_injected` | Bench: logic from isolated DC (configuration flag) | `out` = `bench` | Normal; "Bench power" |
| `ok` | `AC_FAIL` = 0 and `V_AC` above the `low` band | Normal | Normal |
| `low` | `V_AC` < 18.7 VAC for 10 s with `AC_FAIL` = 0; back to `ok` above 19.2 VAC (power v7.2 §3.4). **Supply operation** (the device stays up, no `AC_FAIL`, LOWPK or PF) is guaranteed ≥ 17.5 VAC (power v7.4: 1.0 VAC margin to LOWPK, 1.1 V to PF); below 16.5 VAC the supply may be treated as lost. **Call availability** is narrower: new calls need `power` = `ok` (above 18.7 VAC, back above 19.2 VAC) and a re-arm after `HOLD_TRIP` needs ≥ 19.2 VAC (review #8 F6) | New calls refused (`R_NO_AC`); running calls continue | A6 |
| `lost` | AC loss (`AC_FAIL` rises, or the cross-check); `lost_at` = the IRQ or cross-check time | Y1 off in hardware; firmware drops `REQ_Y1`; **W1 and G ride through** | On the cell; backlight off; no new flash operations or OTA restart |
| `shutdown` | AC loss for `T_C_LOST` = **1.0 s** (unchanged in v7.3) | Ordered all-off ≤ 0.1 s: `REQ_W1`, `REQ_G`, then `REQ_M` | Shutdown sequence below |

**`AC_FAIL` rises (`ok` → `lost`).** The ISR timestamps the edge and wakes
the control task, which:

1. drops `REQ_Y1` (hardware has already opened Y1) and sets Y1's call to
   `WAITING (R_MIN_OFF, cause power_dip)`; Y1's min-off and `CHANGEOVER`
   origins move to the **AC return** (§3.7), not `lost_at`;
2. keeps `REQ_W1` and `REQ_G` as they are (ride-through);
3. sets `BL_PWM` low.

**AC returns before `T_C_LOST`** (a dip; `AC_FAIL` = 0): W1 and G continued.
`power` = `ok` once `AC_FAIL` has been clear 1 s. **`CLR_GAP` is pulsed only
after `Y_MIN_OFF` (`D_MIN_OFF`) has elapsed from the AC return** (Y1's
restart origin, §3.7) and with `AC_FAIL` = 0; then Y1's demand is
re-evaluated and re-sequenced through §3.5. The dip is
recorded as `last_dip {at, duration_s}` (exact), counts toward `dips_24h` and
A5. A `HOLD_TRIP` read with accumulated `AC_FAIL` well under 1.30 s is
`F_HOLD_TIMER` (E6).

**Shutdown sequence** (`AC_FAIL` for `T_C_LOST`). Once committed, steps
1–4 always complete. `RUN_HOLD` is held high from step 1 so the boost stays
on the cell (v7 §3.1):

| Step | Action | Budget |
|---|---|---|
| 1 | Ordered all-off: `REQ_W1`, `REQ_G` low, then `REQ_M` low (`master = open{ac_loss}`). Every min-off origin is set by §3.7 (AC return or boot) | ≤ 0.1 s (v7) |
| 2 | **Flash completion** (power v7.3 §3.2): no new flash operation starts in `lost`, so normally none is in flight; one that is finishes; any OTA write is abandoned. Every flash operation is shorter than this budget (HD-5, a Gate 2 datasheet check on the fitted flash part) | ≤ 0.6 s |
| 3 | **Persist** if `LG_GUARANTEED`, or `E_adm` ≥ 0.41 J: one shutdown record (≤ 512 B: A4 `not_sent`, `lost_at`, power history and wall-time anchor, op_time, dip counters, any fault/NVS commit pending) **programmed into a pre-erased shutdown sector**, page writes only, no erase; the sector is erased again at the next boot after it is read. The `V_STOP` stop is not applied here (a flash operation is never cut); over 0.3 s, firmware stops between page writes and the record is abandoned (its CRC fails) | ≤ 0.3 s, before any publish |
| 4 | **Last gasp** (power §3.2; lead ruling on delta #9): **one HA event attempt, best effort** (`alert` on the already-open session) if `LG_GUARANTEED`, or `E_adm` ≥ 0.67 J; never guaranteed, and never drawn from the reserve (the `V_STOP` stop ends it first); **then ntfy**, one POST on the warm connection (§7.6), best effort, only if enabled and `E_adm` ≥ 1.56 J; no retries, no new association or TLS handshake. Backlight off. The `V_STOP` stop applies here (below) | HA ≤ `T_HA` 0.8 s; ntfy ≤ 2.5 s |
| 5 | Drop `RUN_HOLD`. Without AC the device turns off. If input has returned, firmware withholds kicks 1.0 s after this step (power §3.6 row 5), so WDO resets the MCU and clears `ARM` (a planned reset, §1.3) | — |

**Energy admission** (power v7.5 §3.2, whose code block is normative;
lead ruling on delta #9; **15 F** cell). **Guaranteed**, when
`LG_GUARANTEED`: outputs stopped (ride-through ends, ordered all-off),
flash completion and the **persist** of state, fault and cause, leaving
≥ 25 % of the actual starting usable energy (½ C (V² − 1.75²)) at the
persist end with every error adverse. **The HA event is best effort**:
one attempt of up to `T_HA` = 0.8 s on the already-open session, a
design target gated by `V_MAX50` / `V_STOP`, which ends it before the
reserve is touched. No requirement, test pass criterion or UI text may
claim it. HA already sees the loss through availability / heartbeat
timeout; the event only adds a cause. Contiguous radio burst timing
against the 50 ms `V_MAX50` sample is a Gate 2 bench characterisation
(power v7.6 / bench v8.6). Power sizes the energy
at the worst corner (cold, end of life, −10 %, 0.15 Ω ESR, ready floor
2.27 V) with a **+4.5 %** margin (power v7.5) [calculated]. ntfy is best effort. No
duration is promised; `t_pub` and "≥ 3.5 s" are withdrawn.

```
V0_meas    V_SUP 10 ms mean taken 50–60 ms before the AC_FAIL edge (100 ms ring, sampled every 10 ms)
RING_VALID ≥ 6 consecutive valid 10 ms means covering 0–60 ms before the AC_FAIL edge
V0_hi      = V0_meas + 0.021 if RING_VALID, else 2.55 V
C_low      = C_est / 1.1, × 0.95 if CELL_NTC < 5 °C
V_REQ      = √(1.75² + 0.25 × (V0_hi² − 1.75²))
V_STOP     = V_REQ + 0.020 + 0.15 / (C_low × 1.75)
V_MAX50    = the highest of the last five 10 ms means of V_SUP
E_adm(V)   = 0.85 × 0.5 × C_low × ((V − 0.020)² − (V_STOP + 0.077)²)   rail J; V = V_MAX50
LG_GUARANTEED = (holdup = ready) ∧ ¬F_HOLDUP_DEGRADED ∧ RING_VALID
```

- **Order:** step 2 flash completion always (≤ 0.6 s); step 3 persist if
  `LG_GUARANTEED` or `E_adm` ≥ 0.41 J; step 4 HA if `LG_GUARANTEED` or
  `E_adm` ≥ 0.67 J, then ntfy only if `E_adm` ≥ 1.56 J; step 5. `E_adm` is
  evaluated at the start of each step from `V_MAX50`.
- **Stop:** during the HA attempt and ntfy, `RUN_HOLD` is released at once
  when `V_MAX50` < `V_STOP`. `V_MAX50` and the ESR term in `V_STOP` keep
  a TX burst's sag from ending an admitted attempt (power v7.5 replaces the
  v13.7 `ΔV_TX`/TX-pause proposal; no application TX rule). If the stop
  does end the HA attempt, log **`LG_STOP_EARLY`** (expected only with
  continuous TX). The stop is never applied inside a flash operation
  (steps 2–3 are bounded and budgeted).
- **No valid ring** (power v7.5): assume `V0_hi` = 2.55 V; nothing is
  guaranteed (`LG_GUARANTEED` false); steps 3–4 run by `E_adm` only, and
  "no history" is logged.
- **HA attempt** (review #8 F6, F8): one frame on an **already open** HA
  session; no session → no attempt (A4 goes out later). It is an
  attempt, not delivery.
- **Backlight** off for the whole last gasp; no lit "power lost" frame
  (power v7.5, lead decision).
- **Not guaranteed** (below ready, `F_HOLDUP_DEGRADED` or no valid ring):
  step 2 still runs; steps 3–4 by admission only; the log records
  "not guaranteed". A persist not admitted → A4 at boot with
  `outage = unknown`; a persist without HA → A4 after AC returns or at
  boot.
- `V_SUP` uses the 0.1 % divider (± 20 mV; lead ruling on power v7.4).

**AC returns after the shutdown commit or `HOLD_TRIP`** (`ARM` = 0, or the
device still up): if the shutdown sequence ran, the step 5 WDO reset
(kicks withheld) applies; after a `HOLD_TRIP` alone the MCU carries on. Re-arm only
after `AC_FAIL` has been clear ≥ 1 s and `V_AC` ≥ 19.2 VAC (v7), through
the §2.3.2 close procedure (close type `ac_return`: non-actuating
`ARM_SET`, persisted-fault gate, Y1 min-off gate, pre-close probe, proof). Then W1/G per **re-evaluated**
demand after their min-off from the AC return, and Y1 after its min-off and
`CLR_GAP` (§3.7). A4 is raised with `outage = exact` and `outage_s`.

- The publish never extends a call: every output is already off.
- A4 reaches `ha_acknowledged` only if `alert_received` arrives inside the
  time-box (§7.3). Otherwise it goes out in the first `snapshot` after AC
  returns or the next boot.
- A loss before the shutdown persist can run (early boot, or a cell that is
  not `ready`): the device goes dark; A4 at the next boot with
  `outage = unknown`.
- After a reboot, POR gives `ARM` = 0 and `GAP` = 1; every min-off starts at
  boot (§3.7).

**Detector cross-checks** (E6; power §3.4 bands): `AC_FAIL` = 1 with
`V_AC` ≥ 19.0 VAC for > 1 s, or `AC_FAIL` = 0 with `V_AC` < 15.0 VAC →
`F_AC_SENSE`; no calls. The same for `PF` against `V_BUS`: `PF` = 1 with
`V_BUS` ≥ 19.0 V for > 1 s, or `PF` = 0 with `V_BUS` < 13.0 V (power
v7.4 §3.4).

**Hold-up** (one **15 F** EDLC, lead ruling on power v7.3; `V_SUP`, `CELL_NTC`):

| `holdup` | Condition | Effect |
|---|---|---|
| `charging` | `V_SUP` < 2.39 V (2.5 V charge target; not ready again below 2.30 V; power v7.2 §3.4) | None; calls are never delayed. Not ready after 30 min (M17) → A7 `F_HOLDUP_CHARGE` |
| `ready` | `V_SUP` ≥ 2.39 V | — |
| `degraded` | Charge-time capacitance estimate `C_est` < **10.0 F** (power v7.5, lead ruling; may flag a cell near its datasheet end of life) | A7 `F_HOLDUP_DEGRADED`. `LG_GUARANTEED` false: the last gasp runs by admission only |
| `hot` | `CELL_NTC` ≥ 57 °C measured (power §3.4) | Firmware asserts `CHG_INH`; A7 `F_CELL_HOT` |
| `fault` | `CELL_OV` (hardware latch opened the cell) | A7 `F_CELL_OV` |

### 2.5 OTA

| `ota` | Meaning |
|---|---|
| `idle` | — |
| `downloading(pct)` | Writing to the inactive slot through flash slots (§1.2) |
| `ready_wait_idle` | Verified; waiting for no-pending-demand idle |
| `restarting` | All calls off; rebooting |
| `verifying` | New image running, self-test not yet passed (§5.5) |
| `rolled_back(ver)` | Previous image restored; A8 |

- Download is allowed in `ok` and `dc_injected`.
- **Restart only at no-pending-demand idle:** every channel `NOT_CALLING`, no
  demand pending (frost and fan overrun included), no commissioning step in
  progress, `w1_external = none`.
- No download or restart in `low`, `lost`, `shutdown`, `safe_mode` or with an
  INSTALLER-class fault latched, except safe-mode recovery by the installer.
- AC loss during a download abandons it; the partial image is never
  bootable. AC loss during `verifying` rolls back at the next boot (A8).
- Every boot, including after an update, applies all min-off timers (§3.8).

### 2.6 Off, frost floor and safe mode

Temperatures are stored and computed in °C at 0.1 °C. Setpoints are shown in
the device unit, converted for display only: whole °F, or 0.5 °C steps.

**Frost settings** are `frost_enabled` and `FROST_SP`.

- **Default:** enabled, `FROST_SP` = **5.0 °C / 41 °F** at both sites
  [req F9].
- **Who:** only an **admin** or the **installer** (§2.7). A user (guest)
  cannot change or disable frost protection, on the device or from HA.
- **Floor:** `FROST_SP_MIN` = **5.0 °C / 41 °F**, a fixed constant. It no
  longer derives from a backstop threshold (there is none). It is
  **provisional until bench TH3** measures the room-air reading of the
  built-in sensor at low temperature (review #4 F7 carry-over). The screen,
  HA and the API all use this one value.
- **Range:** 5.0 °C ≤ `FROST_SP` ≤ 12.0 °C. Values outside are refused, never
  clamped. API: `rejected_below_floor` (< 5.0 °C) and
  `rejected_out_of_range` (> 12.0 °C).
- **°F:** the device offers whole °F steps whose °C value is inside the
  range: **41–53 °F**. 54 °F (12.2 °C) through the API →
  `rejected_out_of_range`; 4.9 °C → `rejected_below_floor`. A stored value
  displays rounded towards the range (12.0 °C shows as 53 °F).
- **Boot check:** a persisted `FROST_SP` below the floor is used as the floor
  and raises A15. The stored value is rewritten only when an admin or the
  installer confirms.
- **Disabling** (admin or installer) turns off the firmware frost call. It
  has no effect on the external mechanical low-limit (§2.7), which is outside
  the thermostat.

| Situation | Firmware heat calls | Cool / fan calls | Shown |
|---|---|---|---|
| `mode = off`, frost `disabled` | none | none | "Off" |
| `mode = off`, frost `armed` | only if the floor triggers (§3.6) | none | "Off · frost protection 5 °C" (or the set value) |
| frost `active` | W1 `CALLING`, `R_FROST` | cooling `HELD (R_FROST)`; G stays on in fan mode | "… calling for heat (frost protection)" + A13 |
| `w1_external = energised` | W1 not driven by firmware (already energised) | Y1 `HELD (R_W1_EXTERNAL)`; G allowed | A20 |
| `control = safe_mode`, an all-scope E-code, commissioning | **none** (firmware frost included); only `heat_on_master` per §2.3.2 | none | the E-code; "thermostat calls stopped" |
| `power` = `lost` (0 to `T_C_LOST`) | no new call; a running W1 rides through | Y1 off (hardware); no new call; a running G rides through | "Power interrupted" |
| `power` = `shutdown` | none (all off from the commit) | none | "Power lost" / A4 |
| W1 `stuck_on`, heat wanted, no veto (§2.3.2) | W1 heat through the master (`heat_on_master`) | none | E1 + "heating continues" |

- Safe mode drives no output switch. There is no firmware frost-only path;
  the external low-limit is the cover (§5.6). The one exception is
  `heat_on_master` with W1 stuck on, only while sense is qualified and no
  veto is active (§2.3.2).
- **HA representation while Off:** `hvac_mode` stays `off`; `hvac_action` is
  `heating` while the firmware frost call runs, with the mandatory attribute
  `call_reason` ∈ {`demand`, `frost`}. `binary_sensor.<name>_frost_protection_active`
  (device class `heat`) exists on every profile with W1. A low-limit call is
  not reported as `hvac_action` (the thermostat is not calling); it is
  `binary_sensor.<name>_w1_external` and A20.

### 2.7 Roles, commissioning, the low-limit

**Roles** (the only role names used):

| Role | How | May change |
|---|---|---|
| **User** (guest) | No PIN | Mode (including fan-only) and setpoint (Q-HA2; within installer limits); display and brightness (F5); acknowledge ACK-class alerts |
| **Admin** (household) | Device **admin PIN**; in HA, **HA admin users** | Everything a user can, plus the `fan` on/auto setting (F6), the temperature source (F5), frost settings, the A13 cold limit, night setback, lock options, HA pairing and the primary client, ntfy, "HA may acknowledge" |
| **Installer** | **Installer PIN**, on the device only | Wiring and commissioning (profile, terminals, delivery, `power_source`, units, dew-point configuration), re-arm of INSTALLER-class faults, frost, A13 and ntfy; can reset the admin PIN |

- Every change records role and origin (`last_change`). HA can never act as
  the installer.
- PINs are stored as salted hashes, never sent over the API or logged.

**PIN lockout.** Separate counters per PIN. After 5 consecutive wrong
entries, 30 s lockout, doubling per further wrong entry to a 15 min cap.
Counter and lockout end (op_time) are persisted. A correct entry resets the
counter. 10 consecutive failures raise **A18** (warning; ntfy per `level`),
cleared by the next correct entry. Lockout never affects control or alerts.

**PIN recovery.** The installer can reset the admin PIN. The installer PIN
is reset with the **recessed reset button** (a readable, non-strapping GPIO,
the v7 §9 reset/recovery button GPIO, reaching only the MCU), accepted only if all hold:
`power = ok`; pressed within the first 120 s after boot; held continuously
10 s. Effect: **both PINs cleared, nothing else**. The event raises **A17**
(warning, ACK). The button never touches outputs or other settings.

**Commissioning validation:**

- Direct profile needs at least one of W1/Y1. Demand profile rejects G.
- `power_source` is `c_direct` (or `dc_injected` on the bench).
- **Wiring check** (UX v10 §4.7.1; idle, every drive off, master closed,
  `AC_FAIL` = 0 for ≥ 1 s; runs at commissioning and, without the blocking, on every
  boot as part of §5.5). Results are stored as `wiring_check{at, by,
  rc, terminals[]}` and published (§7):

  | Item | Result | Meaning | Blocks finishing |
  |---|---|---|---|
  | R–C | `present{v}` | 24 VAC seen (`V_AC`) | — |
  | R–C | `low{v}` | `V_AC` < 18.7 VAC: `F_SUPPLY_LOW` (A6, "check the C wire": a call wire on C puts the thermostat's supply through that equipment, power FM30) | No (warning) |
  | R–C | `absent` | `AC_FAIL` = 1 with the device on C ("R or C not connected") | **Yes** |
  | R–C | `unexpected_live` | `F_UNEXPECTED_LIVE` at the pre-close probe (§2.3.2): a terminal powered before the thermostat switched anything. "Check the wiring with a meter"; never "swap R and C" (UX N6) | **Yes** |
  | per terminal | `wire_seen` | Configured, `off` (loaded) | — |
  | per terminal | `no_wire_seen` | Configured, no load seen | **Yes** (fix, or un-configure the terminal) |
  | per terminal | `wire_seen_not_set_up` | Not configured, but a load is seen ("a wire is connected to G but G is not set up") | **Yes** (configure it, or remove and insulate the wire) |
  | per terminal | `energised_idle` | Powered (or `ambiguous` 2 s) with no drive. The §2.3.1 master check runs: `stuck_on` → E1–E3; `external` → "powered from outside" (on W1: likely the low-limit; see below) | **Yes**, except W1 `external` when the installer records "low-limit calling now" (the check repeats once it clears) |
  | per terminal | `not_present` | Not configured, nothing seen | — |

  A finished commissioning requires no blocking result. At later boots the
  same observations raise the normal faults (§5.2) or alerts, not a block.
  If the **sensed wiring changes** later (a configured terminal becomes
  `no_wire_seen`, or an unconfigured one `wire_seen_not_set_up`, stable for
  10 min at idle [proposal]), firmware raises E10 kind `wiring_changed` and
  re-enters commissioning; calls on the affected channel stop (any change
  to W1/Y1 stops all calls).
- The switches themselves are proven on the first real call (`not_responding`
  detection) and by the observation check. No switch is pulsed for a test:
  a short Y1 pulse would short-cycle a compressor.

**Equipment observation check** (direct profile; prompted, can be skipped).
It drives `fan`, then cooling, then W1 heat, one at a time, while an observer
at the equipment confirms "blower only", "condenser + blower" and "furnace,
no condenser".

- Evidence per step: `on_confirmed` **and** the observer. It is the only
  check for swapped W/Y conductors at the furnace.
- Step durations 5 / 10 / 10 min defaults (installer-editable). A good
  result ends at the duration or when recorded, never before min-run.
- **Protective abort:** Stop, an unexpected observation, missing
  `on_confirmed`, any output fault, or leaving the step (explicit navigation
  or the installer session ending; not a display timeout or alert overlay)
  ends the step at once. Min-run is ignored, there is no fan overrun, and
  min-off and `CHANGEOVER` start at the stop.
- Record `commissioning.observation`: `result` ∈ {`passed`, `failed`,
  `skipped`, `not_applicable`} (demand profile), per-step evidence, `by`,
  `at` (`(boot_no, op_time)` + `date_pending` until synced).
- `commissioning_check_due` is true after a skip or a configuration change
  that voids the record, false after a pass. A skip raises **A16** (info);
  acknowledging it hides it from the main screen for 30 days. A failed check
  is **E10** kind `observation`.
- Running it on live equipment is physical work that needs Stefan's
  authorization for the identified site, revision and equipment.

**Mechanical low-limit** (rescope ruling; installer-fitted, outside the
thermostat). A low-limit thermostat wired R–W at the furnace or zone
controller closes on cold and calls heat without the thermostat.

- Firmware does not and cannot test it; the installer tests it at each site
  (installation hold, §5.6).
- With that wiring, the thermostat's W1 terminal reads live while it calls
  (lead). Firmware sees `src[W1] = external` (§2.3.1) and reports
  `w1_external = energised` and A20 kind `w1`, blocks Y1, and stores a
  **low-limit record** per event: `{start, end, duration_s, room_start_c,
  room_min_c, room_end_c}` (last 20 kept; UX v10 §8.2 item 4). It is not a
  fault.
- **Installer confirmation** (UX v10 §8.2): a commissioning step records
  `low_limit{state ∈ confirmed, not_confirmed; at; by; setting_c}`, where
  `setting_c` is the dial value the installer types. `not_confirmed` (the
  default, and after a factory reset) raises **A21** "Low-limit not
  confirmed" (warning; installer clears it by confirming). Confirmation is a
  record, not a firmware test.
- The low-limit's setting must be below `FROST_SP`, so the firmware frost
  call acts first. A `setting_c` ≥ the current `FROST_SP` is refused at entry
  (`rejected_low_limit_above_frost`); so is a later `FROST_SP` lowered to
  ≤ `setting_c`.

**Configuration change** (profile, terminals, `power_source`, board
revision) returns the device to `control = commissioning`: all calls off,
except the commanded output of an observation step. A13 (room cold) is never
suppressed by commissioning. Leaving commissioning applies the boot rules
(§3.8).

### 2.8 Furnace adapter: v2 (deferred)

The adapter is deferred to v2 [req F7]. v1 has no adapter mode, no
`c_adapter` and no adapter commissioning. So that v2 is not precluded,
L1–L3 work on logical channels (only L4 maps them to drives), `power_source`
stays an enum, and `capabilities` (§7.2) can grow an `adapter` entry.

### 2.9 Wall time (no RTC)

Wall time comes only from SNTP.

| `time` | Entry | Behaviour |
|---|---|---|
| `unknown` | Every boot | Persisted mode and setpoint kept. No night-setback transitions. HA command freshness is `transport_only` (§7.3). Logs stamped `(boot_no, op_time)` |
| `synced` | First SNTP success this boot | Valid for the rest of the boot; resync hourly; a failed resync keeps `synced` |

- Nothing safety-related uses wall time. Protection timers are monotonic and
  start at every boot.
- **op_time** (accumulated powered time, persisted at least every 10 min and
  at shutdown) measures rolling windows across reboots: 24 h escalations, the
  reboot-loop window, `Y_CYCLES`. It does not advance while dark, so windows
  are never shorter than in wall time.
- On sync: back-fill stamps from op_time; bound A4 (below); night setback
  applies the current period if nothing changed since boot, otherwise the
  manual change holds until the next transition.
- `unknown` for > 10 min after boot raises **A9** (info); it clears on sync.

**A4 outage bound:**

- While synced, every persist stores the anchor `(wall_time, op_time)`.
- A4 is raised at boot with `outage = unknown`.
- On the first sync of a boot: `outage_max = sync_wall − anchor_wall −
  (op_time_now − anchor_op_time)`, an upper bound on all dark time since the
  anchor. A4 is updated in place (`outage = bounded`, `outage_max_s`).
- Several boots without a sync: the first sync computes one bound; the
  latest A4 carries it with `combined_count: N`; each earlier one gets
  `outage = combined` and `combined_into: <latest alert id>`.
  Acknowledging the latest acknowledges those combined into it.
- No sync this boot, or no anchor ever: A4 stays `unknown`. No bound is
  invented. There is no `outage_s`; "Off for up to N min" is the only
  figure.

---

## 3. Control behaviour per profile

### 3.1 Modes

| Mode | Direct | Demand |
|---|---|---|
| Heat, Cool, Off | ✓ | ✓ |
| Fan (fan-only) | ✓ only if G is configured | — (no G) |
| Auto | not in v1 | not in v1 |

### 3.2 Direct equipment profile (Mercer Island)

v1 needs a real C conductor [req F7]. Mercer Island is assumed to have a
spare conductor (to be confirmed on site); otherwise it waits for v2.

Hysteresis, forced air [proposal]:

| Parameter | Value |
|---|---|
| Heat demand on / off | T_ctrl ≤ SP − 0.3 °C / T_ctrl ≥ SP + 0.2 °C |
| Cool demand on / off | T_ctrl ≥ SP + 0.3 °C / T_ctrl ≤ SP − 0.2 °C |

Protection timers [proposal; replace with OEM values, Q-T1]:

| Timer | Value | Applies |
|---|---|---|
| `Y_MIN_OFF` | 5 min | From Y1's restart origin (§3.7): every Y1 off, AC return, end of an outside feed, regained trust, boot |
| `Y_MIN_RUN` | 5 min | Ends on satisfaction or a user change; never delays a protective stop |
| `Y_CYCLES` | ≤ 3 starts per rolling 60 min (op_time) | Extra starts `WAITING (R_CYCLES)` |
| `W_MIN_RUN` | 4 min | As `Y_MIN_RUN` |
| `W_MIN_OFF` | 2 min | From W1's restart origin (§3.7) |
| `CHANGEOVER` | 5 min after the last W1 or Y1 off before the other starts | Both directions; in addition to `Y_MIN_OFF` |
| `BOOT_HOLD` | 60 s | All channels |
| `FAN_OVERRUN` | 0 s default, 0–300 s | G after a Y1 call ends |

The condensers may have their own anti-short-cycle delay; that is unknown
[assumption], so `Y_MIN_OFF` is mandatory and never shortened.

Fan: the furnace board runs the blower in heat [assumption, Q-T1]. G is
driven for cooling and fan-only; with heat only when the admin `fan`
setting is `on` (§2.1, §2.7; no installer "fan with heat" option). Fan-only
runs until stopped (no end time).

**Mode changes mid-call:**

- Heat→Off and Cool→Off go through `ENDING` until min-run is met.
- Heat↔Cool ends the old call via `ENDING`; the new call is `WAITING` for
  `CHANGEOVER` (and `Y_MIN_OFF` for Y1).
- Fan→Off turns G off at once. Cool→Fan: Y1 goes through `ENDING`, G stays
  on.
- Min-run applies to user changes, never to protective stops.

### 3.3 Demand-signal profile (Sun Peaks)

| Parameter | Value [proposal] |
|---|---|
| Heat demand on / off | T_ctrl ≤ SP − 0.3 °C / ≥ SP − 0.1 °C |
| Cool demand on / off | T_ctrl ≥ SP + 0.3 °C / ≤ SP + 0.1 °C |
| `D_MIN_ON` | 20 min; overridden by user Off and by any protective stop |
| `D_MIN_OFF` | 10 min, from the channel's restart origin (§3.7) |
| Heat ↔ cool changeover | 60 min, subject to the zone controller / ECO-0600 rule (Q-T3); the plant's rule wins |
| `BOOT_HOLD` | 60 s |

There are no compressor timers and no plant protection: upstream owns it
[req].

### 3.4 W1/Y1 interlock and precedence

**Firmware interlock** (in L4, checked every fast tick and before every drive
write):

1. `REQ_W1` and `REQ_Y1` are never both high. A write that would make them
   both high is refused, both are driven low, and an internal error is
   logged (E5; host-tested). `LOCKOUT_BOTH` read as 1 is `F_LOCKOUT_BOTH`
   (E5).
2. A drive for one of W1/Y1 goes high only if the other is
   `TS_SAFE` or `open_ok` (§2.3; valid window on both polarities; `open_ok` raises `F_OPEN_x` and carries the accepted residual, §5.2) and its request has been
   low for ≥ `T_INTERLOCK` = **0.3 s** (switch off ≤ 10 µs plus ≤ 3 ms
   decay; then `T_BLANK` and one `T_WIN` to confirm `off`, ≤ 0.28 s at
   50 Hz). Renamed from v13's `T_DEAD` so it is not confused with the
   power DEAD notch detector. `CHANGEOVER` (5 min) is much longer, so
   `T_INTERLOCK` matters only as a backstop of the rule.
3. **Y1 is never driven while W1 is `energised_or_unknown`** (§2.3: any
   `out` other than `off`/`open` under qualified sense). If W1
   becomes energised during a Y1 call (for example the low-limit closes), Y1
   stops at once as a protective stop (`R_W1_EXTERNAL`), before the §2.3.1
   check starts.
4. **W1 is never driven while Y1 is `energised_or_unknown`** (`R_OTHER_ON`,
   or `R_Y1_EXTERNAL` while `src[Y1]` = `external`).
5. If both terminals read energised together, `REQ_Y1` goes low at once;
   after `T_STUCK` every undriven powered terminal goes through the §2.3.1
   master check.

The **hardware lockout** holds **both** W1 and Y1 off whenever both drives
are asserted (lead). It backs up rule 1 against a firmware fault; a
firmware bug that asserts both therefore loses heat too, which the
reboot/watchdog path and E5 then report. The lockout cannot stop an external
feed or a shorted switch; the master covers a shorted switch (§2.3.1), and
an external feed is outside the thermostat's control. Zero W1+Y1 overlap
under every single fault is no longer a requirement (rescope ruling).

**W1 stuck on in a cold house** (lead, Q-E6; review F2): heat is never
forced off solely to stop heat. `heat_on_master` closes the master over the
stuck switch while heat is wanted, under the vetoes and admission of §2.3.2.
Safe mode keeps it only while sense is qualified and no veto is active.

**Precedence** (highest first):

1. Hardware: reset, watchdog cut, AC-loss cut, the W1/Y1 lockout (both
   off).
2. Power (§2.4; UX N7), in this order: `lost` (`AC_FAIL`, 0 to
   `T_C_LOST` = 1.0 s) → Y1 off (hardware, ≤ 10 µs), no new calls, **W1 and
   G ride through** on their current request, the master keeps its state;
   then `shutdown` (from the commit) → ordered all-off and `REQ_M` low.
   `lost` never means "all off".
3. `control = safe_mode` → all off, except `heat_on_master` under §2.3.2.
4. Latched and persisted faults → off with the scope of §5.2 and the
   master table (§2.3.2).
5. Protective conditions → immediate stop, min-run ignored:
   - W1 `energised_or_unknown` (Y1 only, rule 3);
   - dew-point inhibit (§4);
   - invalid T_ctrl (heat and cool; fan-only continues);
   - G not confirmed during cooling (§3.5);
   - configuration change, commissioning.
6. Frost floor heat demand (§3.6): overrides mode, not levels 1–5.
7. Prerequisites and timers (§3.5, §3.2–3.3).
8. User mode/setpoint (local or HA; last writer wins); night setback only
   while `time = synced`.
9. L2 demand.

### 3.5 Start prerequisites

A channel moves to `CALLING` only when all its rows hold in one full tick.
Otherwise it is `WAITING` (timer rows) or `HELD` (condition rows); the
highest failing row sets the reason.

| Prerequisite | W1 | Y1 | G | Kind | Reason |
|---|---|---|---|---|---|
| `control = normal`; `power` = `ok` (or `dc_injected`); boot self-test passed | ✓ | ✓ | ✓ | condition | `R_NOT_READY` |
| Channel configured, not `FAULTED`; no all-scope fault | ✓ | ✓ | ✓ | condition | `R_FAULT` |
| `power` ≠ `low` (§2.4) | ✓ | ✓ | ✓ | condition | `R_NO_AC` |
| `BOOT_HOLD` elapsed | ✓ | ✓ | ✓ | timer | `R_BOOT` |
| Admission's start-up Y1 min-off wait over (§2.3.2 step 3; `master` = `admitting`) | ✓ | ✓ | ✓ | timer | `R_ADMISSION` |
| Own min-off elapsed from its restart origin (§3.7) | ✓ | ✓ | — | timer | `R_MIN_OFF` |
| `CHANGEOVER` since the other of W1/Y1 last ended | ✓ | ✓ | — | timer | `R_CHANGEOVER` |
| Other of W1/Y1 `not_energised` (qualified), drive low ≥ `T_INTERLOCK` | ✓ | ✓ | — | condition | `R_OTHER_ON` |
| `master` = `closed` and `sense` = `qualified` (§2.3.2) | ✓ | ✓ | ✓ | condition | `R_CHECKING` (check, probe or proof; transient) / `R_FAULT` |
| W1 `not_energised` (not live from any source; `w1_external = none`) | — | ✓ | — | condition | `R_W1_EXTERNAL` |
| Y1 not `external`: `not_energised(Y1)` for ≥ 3 cycles | ✓ | — | — | condition | `R_Y1_EXTERNAL` |
| `Y_CYCLES` not exceeded | — | ✓ (direct) | — | timer | `R_CYCLES` |
| Valid T_ctrl: `fresh` or `stale` (frost: any valid frost-eligible source) | ✓ | ✓ | — | condition | `R_NO_TEMP` |
| Dew-point backstop not inhibiting (if enabled) | — | ✓ | — | condition | `R_DP_RISK` / `R_DP_INPUT` |
| Direct + G: `out[G]` = `full`, qualified, ≥ 1 s **since the later of G's request and G's last restart event** (§3.7; F7) | — | ✓ | — | sequence | `R_FAN_FIRST` (transient) |

**G then Y1** (direct, G configured):

1. With every other Y1 prerequisite met, drive G. Y1 is `WAITING
   (R_FAN_FIRST)`, ≤ 2 s.
2. When `out[G]` has been `full` under qualified sense for ≥ 1 s, request
   Y1 at the next fast tick. A dip (`no_ac`), unqualified sense or a reset
   restarts the 1 s; a G prerequisite met before a restart never carries
   over.
3. If G goes `not_responding`: E3, cooling `HELD (R_FAN_FAULT)`; W1 stays available.
4. If `out[G]` stops being `full` during a Y1 call (other than `no_ac`,
   where hardware has already opened Y1): protective stop of Y1 (min-run
   ignored), then E3 per §5.2.
5. **G `FAULTED` but powered** (F7): with G `stuck_on`, `external` or
   `unrequested`, the fan is powered, so cooling **starts** on that fan
   (G is not requested). If G is `FAULTED` and not powered, cooling is
   `HELD (R_FAN_FAULT)`.
6. End of call: Y1 off first, then G after `FAN_OVERRUN`.

### 3.6 Frost floor transitions

- `frost = armed` when enabled and W1 is configured. Input: the minimum of
  the valid frost-eligible sources (§6.4). Hysteresis ±0.5 °C.
- **armed → active** when T_frost ≤ `FROST_SP` − 0.5 °C:
  - mode heat: nothing beyond the existing heat demand;
  - mode off or fan: W1 demand `R_FROST`, subject to §3.5;
  - mode cool with Y1 calling: Y1 through `ENDING` (min-run honoured), then
    `CHANGEOVER`, then W1; cooling `HELD (R_FROST)` until frost clears. The
    demand profile's 60 min changeover applies unless Q-T3 sets otherwise.
- **active → armed** when T_frost ≥ `FROST_SP` + 0.5 °C and `W_MIN_RUN` /
  `D_MIN_ON` is met.
- **No valid frost-eligible source:** frost cannot act; A1 (§5.6 applies).
- **A13 cold limit** `A13_LIMIT`: default **7.0 °C / 45 °F** (same as HA's
  `T_COLD`, §7.5); admin or installer; range 5.0–15.0 °C [proposal]. Raised
  when T_frost < `A13_LIMIT` for ≥ 5 min or while frost is active; cleared
  at ≥ `A13_LIMIT` + 1.0 °C with frost not active. Evaluated in every mode,
  frost enabled or not, never suppressed by commissioning or a fault.
  Published in `capabilities` as `a13_limit_c`. Provisional until TH3
  (review #4 F7).
- The **firmware** floor never drives W1 in safe mode (it still counts as
  heat wanted for `heat_on_master`, §2.3.2), in `shutdown` (in `lost` a
  running frost call rides through but none starts),
  with an all-scope fault, or with W1 `FAULTED`. A Y1 or G fault blocks only
  that channel. The external low-limit is independent of all of these, except
  that it needs 24 VAC and an intact W path at the furnace.

### 3.7 Restart matrix (reboot, power loss, untrustworthy state)

- Every drive is low through reset and boot (GPIO default, pull-downs,
  `ARM` = 0 and `GAP` = 1 at power-on). Nothing is driven before
  `BOOT_HOLD`, the self-test (§5.5) and the master admission (§2.3.2).
- **Rule** (review F3): a channel's min-off and `CHANGEOVER` origin is its
  **latest plausible actual dropout**. Firmware moves `origin[ch]` to "now"
  at every classification at which the channel is not `not_energised` under
  qualified sense, and at each event below. A command timestamp is not
  evidence that equipment stopped; no persisted timestamp ever shortens an
  origin (there is no RTC).

| Event | Origin (Y1; W1 and G alike) | `R_MIN_OFF` cause |
|---|---|---|
| Commanded or protective drop | First qualified `not_energised` after the drop (≈ `T_BLANK` + `T_WIN`) | `call_end` / `protective_stop` |
| Dip: `AC_FAIL` with the device up (`GAP` set) | **AC return** (`AC_FAIL` clear); `CLR_GAP` only after min-off from it. Never the loss time | `power_dip` |
| Shutdown or `HOLD_TRIP` with the device still up | AC return | `power_dip` |
| Any reset (POR, WDO, brown-out, panic, OTA, user) | **Boot** | `boot` |
| Outside Y1 feed ends | First qualified `not_energised` window of `TS_Y1` (power allows the last POWERED half-cycle; the later point is kept) | `fault` |
| Y1 untrustworthy: sense unqualified, `ambiguous`, `unknown`, `unresolved`, E5/E6 | When trust returns with Y1 `not_energised` | `fault` |
| Installer clears a stuck-on | First qualified `not_energised` after the clear | `fault` |
| Non-passing proof (§2.3.2 p1/p3) | The abort time, or the first qualified `not_energised` after it if later | `fault` |
| Contactor dropout on a notch that does not set `AC_FAIL` | **Not detectable**; assumed not to happen (below) | — |

- **Stale demand is re-evaluated, never resumed.** After any event above,
  L2 recomputes demand from the current T_ctrl, mode and frost state at the
  next full tick. No persisted `CALLING`, `ENDING`, overrun or min-run
  obligation carries over a restart.
- **G prerequisite:** reset by every event above (§3.5); a G that was
  powered before a dip or reset must be seen `full` again for 1 s.
- **Notches that do not set `AC_FAIL`** (Q-M2, conditional; lead ruling).
  The DEAD detector misses a notch up to 3.3 ms (3.0 ms ± 10 %), ≈ 4.8 ms
  of near-zero voltage with the zero crossing (power v7.2 §4.1). A contactor
  needs ≥ 10 ms of de-energisation to release [assumption]. **Default:** no
  dropout below that bound, so no restart is missed and direct cooling is
  not held. Bench P3b (1–6 ms notches every 15° of phase, FX-CM with a
  site-type contactor) verifies it. If any release time is ≤ 2 × 4.8 ms,
  either electronics moves DEAD to the 2.2 ms ± 10 % fallback (largest
  missed notch 2.42 ms) or Mercer Island cooling becomes an installation
  hold (§5.6). **Site check (Stefan):** does the Mercer Island condenser
  have its own anti-short-cycle delay? If it does, the residual risk (one
  missed restart on a notch) is noted and accepted. The demand profile is
  unaffected: the plant owns compressor protection.
- `GAP` blocks the Y request path only; it does not stop a shorted Q_Y
  (§2.3.2 covers that).
- Persisted: mode, setpoints, source selection, alerts, reset reasons,
  power history and the wall-time anchor, boot counter, op_time, cycle
  counters, latched faults with scope and re-arm counts (including the
  §2.3.2 master-gate faults), frost settings, the commissioning record, the
  A20 log, dip counters. Never call states or timer origins as evidence.
- **Reboot loop:** ≥ 3 unplanned resets within 30 min of op_time → A12. An
  unconfirmed OTA image is rolled back; if the loop continues on the
  rolled-back image, safe mode (E9). Resets after AC loss do not count.

### 3.8 Boot rules summary

`BOOT_HOLD` (60 s) → boot self-test (§5.5) → master close procedure (§2.3.2, close type `boot`:
persisted-fault gate, Y1 min-off gate (`R_ADMISSION`), pre-close probe, proof) → wiring
check observations → first drive on re-evaluated demand. Min-off timers run
from boot and dominate (`Y_MIN_OFF` 5 min, `D_MIN_OFF` 10 min).

---

## 4. Dew-point backstop (radiant cooling)

At Sun Peaks the mixing valve keeps supply water above the dew point [req].
The backstop is a second line, and **this spec does not promise that it will
not trip at Sun Peaks**: with a fixed commissioned surface bound it can trip
on humid days the valve handles, and it trips whenever its inputs are too
old. The thermostat cannot guarantee that no surface condenses; the mixing
valve remains the site's protection.

### 4.1 Inputs and maximum ages

| Input | Source | `DP_MAX_AGE` [proposal] |
|---|---|---|
| Air T and RH, raw, from the **same** sensor and read | Built-in SHT4x | 2 min (3 missed 30 s reads) |
| | BLE sensor flagged "humidity source" | 6 min (2 missed 2 min reads) |
| Surface bound T_surf, measured | Wired probe (HD-4) / BLE probe | 2 min / 6 min |
| Surface bound T_surf, commissioned | Installer value + record (value, basis, who, date) | No age; invalid without the record |

The dew point uses raw T and RH (self-heating moves both together and
barely changes it; bench check).

**Stated assumption:** humidity at the chosen sensor represents the air at the
cooled surfaces of the zone. Main-floor humidity is not surface-specific.

### 4.2 Margin, hysteresis, enable

`T_dp = Magnus(T_raw, RH_raw)`, a = 17.62, b = 243.12 °C; `margin = T_surf −
T_dp` (≈ 0.26 °C per %RH at 25 °C, 60 % RH [derived]).

| Parameter | Value [proposal] |
|---|---|
| Inhibit | margin < 2.0 °C |
| Release | margin ≥ 3.0 °C continuously for 15 min |
| Enable | Demand profile with radiant cooling: on by default; installer may disable (logged). Direct/forced air: off and hidden |

### 4.3 Missing or old inputs

Any input past `DP_MAX_AGE`, faulted or missing → cooling `HELD
(R_DP_INPUT)`, alert A11. Margin inhibit → `HELD (R_DP_RISK)`, A10. Neither
can be overridden from the UI or HA. Heating is never affected, and the
backstop never adds demand.

---

## 5. Faults and responses

### 5.1 Classes

| Class | Response | Re-arm |
|---|---|---|
| **untrustworthy** | Every drive low; master per §2.3.2 (open, except W1 `heat_on_master` where no veto applies); all channels `FAULTED` | ACK or INSTALLER per code |
| **channel** | That channel `FAULTED`; others continue within §3.4 | ACK; the 3rd in 7 days of op_time → INSTALLER |
| **degraded** | Control continues with a limitation (named per code) | AUTO when the cause clears |
| **none** | No control effect | AUTO or ACK per code |

Control class (above) and UX severity (`alarm` / `warning` / `info`,
UX v10 §4.14.3; drives the icon, the sound and the ntfy level) are separate
columns in §5.3.

- **ACK:** a user (or HA, if an admin enabled HA acknowledge) acknowledges;
  firmware re-checks the cause before re-arming. **INSTALLER:** the
  installer PIN, one fault per service-menu item.
- A re-arm never shortens a timer: min-off runs from the fault's stop.
- **Safe mode** (E9) is entered on: E8; a reboot loop that persists after
  rollback (A12); a second untrustworthy fault within 24 h of op_time.
  Everything off, master open except `heat_on_master` under §2.3.2; UI and
  HA work; only the installer leaves it.

### 5.2 Output faults from terminal sense

Power v7.2 fault names (§6 FM rows) map to codes:

| Detection | Response | Name → code |
|---|---|---|
| **Requested** channel not `full` for `T_NO_OUT` (§2.3): `off` or `V_DRV_PG` low | Request low; channel `FAULTED`; min-off from now. For G during cooling, Y1 stops first (§3.5) | `F_NO_OUTPUT_x` → E1/E2/E3 `not_responding` (channel) |
| … `half_*` (one FET open) | as above | `F_HALF_OUTPUT_x` → E1/E2/E3 `not_responding`, cause `half_output` (channel) |
| … `ambiguous` | as above | `F_SENSE_AMBIG_x` → E1/E2/E3 `not_responding`, cause `ambiguous` (channel) |
| `TS_RHSW` not `full` with `REQ_M` and `ARM` high, `AC_FAIL` = 0 (in operation or at the proof close) | Master failed open | `F_MASTER_OPEN` → E7 `stuck_open` (untrustworthy) |
| **Unrequested** terminal powered for one window, or W1/Y1 `ambiguous` for `T_AMB` = 2.0 s (G `ambiguous`: alarm only) | Master open ≤ `T_DETECT` (P1, 0.27 / 0.31 s) or ≤ 2.3 s (P1B, path B); §2.3.1 discrimination | → next rows |
| … falls to `off`/`open` | `stuck_on` with class, **persisted**. Master per §2.3.2: Y1 row 3 (no reclose until the installer clears; W1 lost too); W1 row 4 (`heat_on_master` only); **G: master re-closed, W1/Y1 available** (lead) | `F_STUCK_ON_x` → E1/E2/E3 `stuck_on` (W1, Y1 untrustworthy; G channel; INSTALLER) |
| … still `ambiguous` after `T_AMB` with the master open | `unresolved` (persisted) | `F_SENSE_AMBIG_x` → E1/E2 `unresolved`, cause `ambiguous` |
| … > 1 terminal `full`, `TS_RHSW` = `PROBE` | Master stays open (row 3); installer checks with a meter | `F_UNEXPECTED_LIVE` → E10 `unexpected_live`, scope `multiple` |
| … any other outcome (`TS_RHSW` not `PROBE`, sense lost, invalid window, `NO_AC`) | `unresolved`: handled as `stuck_on` (persisted). Not attributed to outside power | `F_BACKFEED` → E1/E2/E3 `unresolved`, cause `backfeed`; with `TS_RHSW` powered also `F_MASTER_SHORT` |
| … `half_*` persists with `TS_RHSW` = `PROBE` | Sense hardware, not a short | `F_SENSE_HW` → E5 |
| … W1 stays `full`, `TS_RHSW` = `PROBE` | Outside power on W1, expected to be the low-limit. Master re-closed; cooling held | `LOW_LIMIT_CALLING` → A20 (info; warning if T_ctrl > 10 °C for 10 min [proposal]) |
| … Y1 stays `full`, `TS_RHSW` = `PROBE` | Outside feed on the compressor. Master re-closed; W1 blocked while `TS_Y1` is `full`/`half_*` and 3 cycles after; G available (Q-E8) | `F_EXT_ENERGISED_Y1` → E2 `ext_energised` (alarm, INSTALLER) |
| … G stays `full`, `TS_RHSW` = `PROBE` | Outside feed on the fan (check deferred until no W1/Y1 call; `F_G_UNREQUESTED` meanwhile). Master re-closed; G `FAULTED` | `F_EXT_ENERGISED_G` → E3 `ext_energised` (channel, INSTALLER) |
| **Pre-close probe** (§2.3.2 step 4): `TS_RHSW` `off` on a polarity outside `M(K)` (r2); `A` for `T_AMB` (r3); unexplained for `T_AMB` (r8, r11) | No close; persisted | `F_STUCK_ON_UNKNOWN` → **E11**, `cause` ∈ {`short`, `ambiguous`, `unexplained`} (untrustworthy, INSTALLER) |
| … a masked polarity no longer `off` (r4), or a `K` terminal unpowered at the proof (p3) | No close; `K` kept | the `K` fault gains `cause = mask_changed` (INSTALLER) |
| … ≥ 2 terminals `full` | No close; persisted | `F_UNEXPECTED_LIVE` → E10 `unexpected_live`, scope `multiple` |
| … before the first close, the only configured loaded terminal `full` | No close; persisted; firmware releases it when the terminal reads `off` (§2.3.2) | `F_UNEXPECTED_LIVE` → E10 `unexpected_live`, scope `single_first` |
| … `TS_RHSW` (`W`,`W`) or `W`/`P`, no terminal `full` (r6/r7) | Close goes ahead to the proof (no effect on Q_M) | `F_MASTER_SHORT` → E7 `stuck_closed` (class) |
| **Proof close** finds a terminal not expected powered now `full`/`half_*` (it read `off`, `open` or masked at the probe) | Master reopened ≤ `T_DETECT`; energised only into a load the probe could not see. `off` at an unmasked probe = probe miss: effective `PROBE_GATES_CLOSE` forced to 0 | `F_STUCK_ON_x` (persisted, `found_at = proof`) |
| … `ambiguous`, invalid, `NO_AC` or unqualified during the proof (p1) | Abort; `proof_hold` (one non-passing proof per epoch; lifts on installer clear or changed, qualified readings, once per 24 h); Y1 min-off restarts | `proof_hold` → E11 `cause = proof_hold` (INSTALLER after the second) |
| **Daily master test:** once per 24 h of op_time at a no-call moment, `REQ_M` = 0 for 1 s; `TS_RHSW` must enter `PROBE` | Outputs still work; the master can no longer cut a shorted switch | `F_MASTER_SHORT` → E7 `stuck_closed` (degraded) |
| **`F_SENSE_REF`** (FM34): \|v_RC\| peak vs `V_AC` beyond ± 10 % for 3 half-cycles; every terminal `AMBIGUOUS` | Path B: master open ≤ 2.3 s (P3B); no close or re-close until valid; heat and cool unavailable | `F_SENSE_REF` → E5 (untrustworthy) |
| `LOCKOUT_BOTH` = 1; request read-back ≠ command; a channel `ambiguous` for 10 s at idle with the master closed; status byte unreadable. (A terminal `full` with `TS_RHSW` = `PROBE` is **outside power**, not E5) | All requests low, master open | `F_LOCKOUT_BOTH`, `F_SENSE_HW` → E5 (untrustworthy; ACK, INSTALLER after 3 in 7 days) |
| Configured terminal `open` for 10 s at idle, master closed; or `open_ok` at the pre-close probe (t6b) | Channel `FAULTED`, its calls blocked; other outputs run | `F_OPEN_x` → E1/E2/E3 `open` (channel) |
| `V_AC` < 18.7 VAC at the wiring check or for 10 s in service | New calls refused | `F_SUPPLY_LOW` → A6 |
| Sensed wiring changed (§2.7) | Affected channel stops (W1/Y1: all) | E10 `wiring_changed` |

**What firmware cannot do here:**

- An outside feed keeps its terminal live whatever firmware does.
- A shorted switch with a master that also failed closed (double fault)
  reads as outside power; the daily test finds the master (E7) within 24 h.
  Until then W1 stuck on means uncontrolled heat (furnace high-limit relied
  on), Y1 stuck on means the compressor runs (condenser protections relied
  on).
- An open wire during a call is not visible (v7 §5.7); A14 is the cover.
- **Accepted residual (lead ruling Q-W8):** `open` on the opposing
  terminal authorizes a W1 or Y1 call (§3.4 rule 2) with `F_OPEN_x`
  raised. An outside partial feed of ≈ 20–270 kΩ into a supported
  electronic input on that opposing wire reads `open` while it is picked
  up (power v7.4.1), so it would not be seen as a call and W1+Y1 could
  overlap. It needs a separate wiring fault; both sites' heating and
  cooling equipment are separate (furnace and condenser; zone boilers and
  heat pumps), so a brief overlap wastes energy rather than causing
  damage; heat with a broken Y1 wire is worth more. A possible Gate 2
  discriminator (phase of the reading) is not relied on.
- **Accepted residual (lead ruling, review #8 F1):** an outside
  **quadrature** (capacitive or phase-shifted) feed can actuate a supported
  input while every sampling phase reads `off`, so it can pass as
  `TS_SAFE`. Same fault class as Q-W8 (an outside feed on a wire, which
  needs a separate wiring fault). **Detecting outside feeds is best
  effort**, not a guarantee. What is guaranteed is that the thermostat
  never energises an opposing call through its **own** switches (hardware
  lockout and master). **Phase bound** (power v7.5 §5.7, lead-accepted):
  `TS_SAFE_x` excludes a picked-up E1–E3 input fed from outside with
  \|φ\| ≤ 70° from R; beyond 70° it may not. Bench T6 measures it.
  `off` is never shown as verified voltage-off for an outside feed.
- Detection: every protective path has one endpoint and deadline (§2.3,
  P1–P8; power v7.3 paths A/A′/B): onset to Rh_sw dead ≤ `T_DETECT` =
  0.27 / 0.31 s when the evidence is clear, ≤ 2.3 s on the ambiguous path
  (`T_AMB` 2.0 s, lead ruling). Requirement ≤ 1.0 s / ≤ 2.5 s to load
  release. The worst single-fault W1 + Y1 overlap has the same bounds; it
  is not a hardware bound.
- A short into a load the probe can see is found before the close. A
  short into a terminal that reads `open`, or one hidden by a known short
  (masked probe), is energised once, ≤ `T_DETECT`, at the proof close
  (§2.3.2). The probe's own current is electronics' bound (≈ 17 µA with a
  shorted output; inputs ≤ 220 kΩ in the envelope), not a firmware claim.
- A call wire landed on C may energise that equipment from power-up; only
  the installation procedure (meter check of C) prevents it (power FM30).

### 5.3 Alert and error codes (renumbered in v12)

`alert{alert_id, rev, code, kind?, class, severity, raised_at, cleared_at?,
acked, ack_role?, report ∈ {not_sent, sent, ha_acknowledged}, reported_at?,
push, pushed_at?, fields{}}` is stored in NVS (A/B with CRC) and survives
restart and power loss. `reported_at` is set only on `ha_acknowledged`
(§7.3). Timestamps are `(boot_no, op_time)` until synced, then back-filled.
hw-ux owns the wording.

| Code | Alert | Class | Severity |
|---|---|---|---|
| A1 | No valid temperature: heat and cool calls off, fan-only continues; the firmware frost floor cannot act | degraded | warning |
| A2 | Built-in sensor fault | degraded | warning |
| A3 | BLE sensor lost | degraded | warning |
| A4 | Power lost; `lost_at`; `outage` ∈ {`exact` (device stayed up; `outage_s`), `bounded`, `unknown`, `combined`} (§2.4, §2.9) | none | warning |
| A5 | 24 V interrupted. Every dip during a call is **logged** (`last_dip`, `dips_24h`); A5 is **shown and pushed only when > 3 dips in 24 h** of op_time (F10). AUTO: clears when the 24 h count is ≤ 3 | none | warning |
| A6 | 24 V low (`V_AC` < 18.7 VAC; `F_SUPPLY_LOW`, "24 V supply abnormal. Check the C wire."): new calls refused | degraded | warning |
| A7 | Hold-up, kind `F_HOLDUP_CHARGE` / `F_HOLDUP_DEGRADED` / `F_CELL_HOT` / `F_CELL_OV`: a power cut may not be reported until power returns | none | info |
| A8 | Update rolled back | none | info |
| A9 | Clock not set: schedule paused | degraded | info |
| A10 | Dew point: cooling held (margin) | degraded | warning |
| A11 | Dew point: input too old or missing | degraded | warning |
| A12 | Repeated restarts; carries `last_reset` | degraded → safe mode | warning |
| A13 | Room cold: T_frost < `A13_LIMIT` (default 7 °C / 45 °F) for ≥ 5 min, or the frost floor active | none | **alarm** |
| A14 | Call not effective, kind `heat` ("Heat call not warming the room") or `cool` ("Cooling call not cooling the room"); §5.4 | none | warning |
| A15 | Frost setpoint raised to the minimum | none | info |
| A16 | Equipment check not done; ack hides it for 30 days | none | info |
| A17 | PINs reset with the reset button; ACK | none | warning |
| A18 | Repeated wrong PIN entries (10 in a row) | none | warning |
| A19 | Push notifications failing (ntfy) | none | info |
| A20 | `LOW_LIMIT_CALLING`: "Heat wire powered from outside" (W1 powered with the master open; expected cause the low-limit; cooling held). The thermostat does not know whether the furnace runs. Carries `since`, `room_c` | degraded | info (warning when warm, §5.2) |
| A21 | Low-limit not confirmed by the installer (§2.7) | none | warning |
| E1 / E2 / E3 | W1 / Y1 / G output fault, kind `stuck_on` (`F_STUCK_ON_x` with class `FULL`/`HALF_POS`/`HALF_NEG`, persisted; W1/Y1 untrustworthy, G channel; fields §2.3.1; same text for a half-wave), `unresolved` (as `stuck_on`; attribution impossible; `cause` ∈ {`backfeed` (`F_BACKFEED`), `ambiguous` (`F_SENSE_AMBIG_x`, unrequested W1/Y1)}), `not_responding` (channel; `cause` ∈ {`no_output` (`F_NO_OUTPUT_x`), `half_output` (`F_HALF_OUTPUT_x`, "output faulty"), `ambiguous` (`F_SENSE_AMBIG_x`, requested)}), `open` (`F_OPEN_x`, channel), `ext_energised` (`F_EXT_ENERGISED_Y1/G`; Y1 and G only), `unrequested` (`F_G_UNREQUESTED`, G only, until the deferred check) | per kind | alarm |
| E4 | Watchdog/ARM fault, kind `F_WDT_SELFTEST` (boot test failed) or `F_ARM_STUCK`: `ARM` is refused, untrustworthy, alarm. Kind `F_WDT_LATCH` (latch stuck or misread, FM29): no fresh WDO can be witnessed, so `ARM` is refused (§5.5 step 1 or 5; power v7.4), alarm (review #7 F4) | per kind | per kind |
| E5 | Drive or sense hardware fault (`F_SENSE_HW`, `F_LOCKOUT_BOTH`, read-back mismatch; `F_SENSE_REF`, kind `sense_ref`: "Wiring sense fault. Thermostat calls stopped. Service needed." (never "off": nothing is confirmed off without valid sense), terminal states shown as unknown) | untrustworthy | alarm |
| E6 | 24 V detector fault (`F_AC_SENSE`, `F_HOLD_TIMER`) | untrustworthy | alarm |
| E7 | Master switch fault, kind `stuck_open` (`F_MASTER_OPEN`, untrustworthy) / `stuck_closed` (`F_MASTER_SHORT`, degraded) | per kind | alarm |
| E8 | Installer configuration invalid | untrustworthy → safe mode | alarm |
| E9 | Safe mode | untrustworthy | alarm |
| E10 | Commissioning / wiring, kind ∈ {`absent` (R–C), `unexpected_live` (`F_UNEXPECTED_LIVE`, persisted; a terminal powered before the thermostat switched anything; scope `multiple` (≥ 2 terminals) or `single_first` (the only loaded terminal, before the first close; released by firmware when it reads off). The text says "check the wiring with a meter" and never tells anyone to swap wires (lead; UX N6)), `no_wire_seen`, `wire_seen_not_set_up`, `energised_idle`, `wiring_changed`, `observation`} | untrustworthy | alarm |
| E11 | `F_STUCK_ON_UNKNOWN`, `cause` ∈ {`short` (r2): "An output is stuck on. Thermostat calls stopped. Service needed."; `ambiguous` (r3), `unexplained` (r8, r11): "Output check failed. Thermostat calls stopped. Service needed."; `proof_hold` (p1/p3): "Output check could not finish. Thermostat calls stopped."} (UX owns the words). Found by the pre-close probe or proof; channel unknown (named only if one terminal is configured); persisted; blocks the master like a Y1 short | untrustworthy | alarm |

**Re-arm per code** (F9; §5.1 classes):

| Code | Re-arm |
|---|---|
| A5 | AUTO (count ≤ 3 in 24 h) |
| E1–E3 | `stuck_on`, `unresolved`, `ext_energised`: INSTALLER (the clear is also the §2.3.2 master-gate clear). `not_responding` (any cause), `open`: ACK (3rd in 7 days → INSTALLER). `unrequested`: AUTO when refined or cleared |
| E4 | `F_WDT_SELFTEST`, `F_ARM_STUCK`: INSTALLER. `F_WDT_LATCH`: AUTO when a later boot's proof witnesses both clears (steps 1 and 5) and passes; persistent repeats → INSTALLER |
| E5 | ACK; 3rd in 7 days → INSTALLER |
| E6 | INSTALLER |
| E7 | `stuck_open`, `stuck_closed`: INSTALLER |
| E8, E9 | INSTALLER |
| E10 | INSTALLER (finishing the wiring or equipment check clears it; `unexpected_live` needs a passing probe; `single_first` also releases itself, §2.3.2) |
| E11 | INSTALLER, after a passing pre-close probe; `proof_hold` also lifts itself once per 24 h on changed, qualified readings (§2.3.2) |

Every E-code screen and HA alert follows the §2.3 wording: "all outputs
off" only if every configured terminal is `off_verified`; otherwise
"thermostat calls stopped" and the terminals not verified off.

**Old (v11.1) → new map** (for UX and HA):

| v11.1 | v12 | | v11.1 | v12 |
|---|---|---|---|---|
| A10 | A1 | | E10 master relay | E7 (master switch) |
| A11 / A12 | A2 / A3 | | E11 sequencing | retired |
| A21 | A4 | | E12 / E13 / E14 | E1 / E2 / E3 (`short`, `welded` → `stuck_on`; `no_response` → `not_responding`; `open` kept) |
| A72 | A5 | | E15 / E16 | E5 |
| A73 (`low`; `brownout` retired) | A6 | | E17 overcurrent | retired (unless v7 adds a current sense) |
| A23 | A7 | | E18, E19 | retired |
| A24 | retired | | E20 / E21 / E22 | E8 / E9 / E10 |
| A30 / A31 | A8 / A9 | | E23 PRESENT mismatch | E10 (wiring check kinds) |
| A40 / A41 | A10 / A11 | | E24 | retired |
| A50 | A12 | | E25 PF detector | E6 |
| A60 | A13 | | E26 unattributed weld | E1–E3 `stuck_on` (attributed by the master check) |
| A61 (`heat`, `cool`) | A14 | | E27 external | A20 (W1, `LOW_LIMIT_CALLING`); E2/E3 `ext_energised` (Y1, G) |
| A62, A63, A64 (backstop) | retired | | E28 kick arbiter | retired |
| A65 / A66 / A67 / A68 / A69 | A15 / A16 / A17 / A18 / A19 | | watchdog (in E15/E16) | E4 |
| A70 / A71 (bench) | retired: `power = dc_injected`, `on_unconfirmed` | | — | — |
| A74–A76 (adapter) | retired; v2 assigns new codes | | — | — |
| — | **A20, A21 new** | | — | — |

### 5.4 Call not effective (A14)

- Kind `heat`: W1 `CALLING` (thermostat or frost) for **45 min** (forced
  air) or **6 h** (radiant) with a T_ctrl rise < 0.2 °C.
- Kind `cool`: Y1 `CALLING` for **45 min** (direct) or **6 h** (demand) with a
  T_ctrl fall < 0.2 °C.
- Alert only; the call continues. Limits are installer-adjustable within
  30 min – 12 h [proposal]. Clears when the trend reaches 0.2 °C or the call
  ends.
- This is the only check that equipment responds. It catches a locked-out
  furnace or plant, an open wire past the thermostat's terminal (not visible
  to the terminal sense when driven), and a dead compressor.

### 5.5 Persistence and boot self-test

- NVS records carry a schema version, sequence number and CRC32: installer
  A/B, admin/user A/B, alerts, counters, power history, op_time, PIN hashes
  and lockout state, ntfy secrets (encrypted, §7.6), calibration record.
  - Both user/admin copies bad → defaults (frost enabled, 5.0 °C) and an
    info entry in the log; control continues.
  - Both installer copies bad → E8, safe mode.
- Writes are debounced (30 s) and go through flash slots (§1.2). The
  shutdown sequence writes at once.
- **Boot self-test**, in order, every drive low throughout:
  1. settings valid; calibration record read (missing → built-in sensor
     `uncompensated`);
  2. request read-back: each `REQ_x` and `REQ_M` reads low;
     `LOCKOUT_BOTH` = 0 (else E5). After a software, panic or OTA reset
     `ARM` may read 1 and `GAP` 0 (power §3.5): logged as "previous session
     armed", not a fault, never a proven arm;
  3. **fault records:** the §2.3.2 master-gate faults are read from NVS
     (unreadable → treated as a Y1 stuck-on and E8);
  4. **watchdog and `ARM` proof** (power v7.3 §5.6; review #6 F4, #7
     F4), non-actuating. **No kick on any boot until it completes** (§1.3).
     Every `REQ_x` and `REQ_M` stays low (read back), so Q_M is open and no
     output can close. Only a **witnessed fresh WDO** proves `ARM`:
     Power v7.4 §5.6 sequence, adopted as written:
     0. **entry:** a proof flag in NVS → step 4. **Cold boot** (ESP32
        reason power-on, `WDT_RST` = 0, no flag): `PROOF_ATTEMPTS` := 0;
        `ARM` must read 0 and `GAP` 1, their POR states; else
        `F_ARM_STUCK` (`ARM`) or `F_AC_SENSE` (`GAP`), refuse to arm.
        After a software, panic or OTA reset `ARM` may read 1; continue;
     1. **count, then clear the latches** (power v7.5): read `WDT_RST`
        and `ACF_SEEN` (byte 1 bits 0/1) for §1.3 attribution. **Increment
        `PROOF_ATTEMPTS` in NVS first** (read back; like `proof_resv`, an
        attempt is counted before anything it could repeat), then give
        `CLR_WDR` one clock edge, which clears `WDT_RST` and `ACF_SEEN`.
        With `AC_FAIL` = 0, read **`WDT_RST` = 0 and `ACF_SEEN` = 0**, else
        `F_WDT_LATCH` and **refuse to arm** (no later proof could be
        fresh). **The proof never touches `GAP`**: hardware sets `GAP` on
        POR, `AC_FAIL` and WDO, and firmware clears it only by the normal
        `CLR_GAP` after Y1's min-off (§2.4, §3.7). A Y request during or
        after the proof is held by `ARM` = 0, then by `GAP` = 1, until
        admission;
     2. **arm with every `REQ` low:** pulse `ARM_SET`; read **`ARM` = 1 and
        `V_DRV_PG` = 1** (else `F_ARM_STUCK` / E5). **Commit** the flag
        `{proof_seq, WDT_RST=0, ACF_SEEN=0, ARM=1, V_DRV_PG=1}` to NVS (not
        RTC memory), plus `reason` of this boot for the log only, ≤ 1.20 s
        after reset release (power v7.5; bench W9 measures it). The step 1
        and step 2 reads are the **one authoritative witness**; there is no
        read after the write. A WDO before or during the write leaves no
        valid flag (CRC): logged as a WDO before the commit, a new attempt.
        Terminals are classified and logged, but **no terminal criterion**
        applies;
     3. **withhold kicks.** WDO fires ≤ tWDU (1.84 s), resets the MCU
        (CHIP_PU) and clears `ARM` and `V_DRV`. Still running 2.5 s after
        the flag write → `F_WDT_SELFTEST`;
     4. **after the reset, erase the flag first**, then evaluate.
        **Pass only if** a valid flag ∧ `WDT_RST` = 1 ∧ `ARM` = 0 ∧
        `V_DRV_PG` = 0 ∧ `ACF_SEEN` = 0 ∧ **`GAP` = 1** ∧ supervisor OK ∧
        `HOLD_TRIP` = 0 (power v7.5). Both latches were witnessed 0 before
        the commit; only WDO sets `WDT_RST` and only `AC_FAIL` sets
        `ACF_SEEN`, so the 1 is fresh and no `AC_FAIL` happened during the
        proof. `GAP` = 1 proves the WDO → `GAP` path. Otherwise:
        - `WDT_RST` = 0 (an MCU-only reset or a power interruption before
          the WDO) or `ACF_SEEN` = 1 (an `AC_FAIL` during it):
          **interrupted**, not a pass and not a fault; restart from step 0
          (step 1 counts it);
        - `WDT_RST` = 1 with no valid flag: a WDO before the commit;
          logged, a new attempt;
        - `GAP` = 0 → `F_WDT_SELFTEST` (WDO → `GAP` path);
        - `WDT_RST` = 1 ∧ `ARM` = 1 → `F_ARM_STUCK`;
        - `PROOF_ATTEMPTS` > 3 per power-up at step 1 → `F_WDT_SELFTEST`;
        - anything else → `F_WDT_SELFTEST`;
     5. **clear and re-witness:** give `CLR_WDR` one clock edge and read
        **`WDT_RST` = 0** (a witnessed 1 → 0 edge). Still 1 →
        `F_WDT_LATCH`, refuse to arm. On pass, `PROOF_ATTEMPTS` := 0.
        Start kicking (first kick 1200–1300 ms after reset release, §1.3);
     6. any failure → `F_WDT_SELFTEST`, `F_ARM_STUCK` or `F_WDT_LATCH`;
        `ARM` is refused for control. Firmware still starts kicking after
        a failed proof, so a failed device stays up, unarmed, and shows the
        fault.

     The ESP32 reset reason is logged; it is a pass criterion only in step
     0 (selecting the cold-boot check).

     **Episodes** (counted separately in the log and in tests; power v7.4
     §5.6): WDOs are **intentional** (the proof's, one per attempt) or
     **unplanned** (anything else, logged `WDO_UNPLANNED` with the reset
     reason). After an MCU-only reset the TPS3430 window keeps running from
     the last pre-reset kick: if the unplanned WDO comes before step 2's
     flag, the next boot sees `WDT_RST` = 1 and no flag, clears it (step 1)
     and proves, so one unplanned plus one intentional; if it comes after
     the flag, it is fresh and is the intentional one. Each attempt has
     exactly one intentional WDO and at most one unplanned; at most 3
     attempts per power-up. A **planned reset** (release OTA, user, last
     gasp) runs steps 1–3 before kicks are withheld, so its WDO is the next
     boot's proof WDO and no further reset follows.

     `ARM` is refused for control until it passes;
  5. master admission (§2.3.2): `ARM_SET`, persisted-fault gate, Y1 min-off
     gate (`R_ADMISSION`), pre-close probe, proof (`TS_RHSW` `full`, else
     E7 `stuck_open`); wiring check observations (§2.7);
  6. one built-in sensor read;
  7. `BOOT_HOLD` continues; first request only after it. `CLR_GAP` only
     after `Y_MIN_OFF` (`D_MIN_OFF`) from boot.
- No boot step requests an output (the master is not a load output; the
  probe feeds < 1 µA into a healthy terminal, ≈ 17 µA through a short; the proof close energises a terminal only through a
  short the probe could not see). The
  hardware lockout, `HOLD_TRIP` and the AC cut-off are not tested at boot;
  they are bench tests (§9.3).
- An OTA image is marked valid only after the self-test passes and 10 min of
  control with no untrustworthy fault. Otherwise rollback and A8.

### 5.6 Per-site response and limits

| Event | Mercer Island (direct; occupied, mild) | Sun Peaks (demand; may be unoccupied, freeze risk; 5 zones) |
|---|---|---|
| 24 V dip (< `T_C_LOST`) | Y1 off in hardware, `Y_MIN_OFF` from the AC return; W1 and G ride through; A5 after > 3 in 24 h. Notches ≤ 3.3 ms are not seen and assumed harmless (Q-M2) | Same; Y1 `D_MIN_OFF` from the AC return |
| 24 V loss | All off ≤ 1.1 s (hardware ≤ 1.63 s; detector stuck: firmware ≈ 1.2 s, backup bound ≤ 2.6 s, §2.4); last gasp A4 to HA if admitted, ntfy best effort | Same. **No heat from anything** (the low-limit needs 24 V too). HA's offline alert (§7.5) is the only notice |
| Power returns | Boot hold, self-test, master admission (persisted faults gate it; Y1 min-off wait, `R_ADMISSION`; probe; proof), demand re-evaluated; schedule waits for sync | Same; frost armed after the boot hold |
| Firmware hang, reboot loop, safe mode, bad installer settings | Every drive cut | Same. **The external low-limit is the only heat**; HA offline/cold alerts |
| W1 stuck on | Master opens; E1 alarm, persisted. Heat wanted and no veto → `heat_on_master` (heat continues, cycled by the master, also after reset); fan and cooling unavailable | Same; zone demand cycled by the master. **The low-limit still heats** |
| Y1 stuck on (or `unresolved`), output stuck on with channel unknown (E11), or a terminal powered before any switching (E10 `unexpected_live`) | Master opens and stays open across resets and AC return until the installer clears E2; **no heat from the thermostat** (lead) | Same; the low-limit heats |
| Y1 fed from outside | Master closed; W1 blocked while `TS_Y1` is powered and 3 cycles after; fan available; E2 `ext_energised` alarm | Same; no heat demand from the thermostat while Y1 is live |
| G stuck on, or G fed from outside | **Master stays closed** (lead); fan runs; heat and cooling continue; E3 | n/a (no G) |
| Master stuck closed and a switch shorted (double fault) | Reads as outside power; daily test finds the master (E7); uncontrolled until serviced; equipment safeties relied on | Same; plant controls relied on |
| Output stuck off | That channel only; heat continues if W1 is healthy | Same |
| Heat wire powered from outside (low-limit) | A20 `w1` (info); cooling held; low-limit record | Same; A13 almost certainly active too |
| No valid temperature | A1: heat and cool off | A1; the low-limit is the cover |
| Furnace or plant lockout | Not detectable; A14 after 45 min | A14 after 6 h; A13 |
| Wi-Fi / HA lost | Control unaffected; ntfy if internet is up | Same; HA offline alert (if HA and the uplink are up) |
| NTP unreachable | Last setpoint kept; no schedule; A9 | Same |

**What the thermostat cannot guarantee:**

1. **Heating** without 24 VAC, with W1 `not_responding`, with Y1 stuck on
   or fed from outside, with the master failed, in safe mode, during a hang, or with the furnace or plant locked out. Then
   only the external low-limit heats, and only with 24 VAC and an intact W
   path at the furnace or zone controller.
2. **Switching off** an externally fed terminal, or a shorted switch when the
   master has also failed closed. The ≤ 2.0 s cut applies to thermostat-fed
   calls with R live only. A short into a terminal the probe sees as `open`
   is energised once, ≤ `T_PROOF`, at a proof close. Equipment on a call
   wire landed on C may run from power-up. The master cuts R to the thermostat's own
   switches only. Equipment safeties are relied on.
3. **Zero W1+Y1 overlap** under every fault: firmware interlock plus the
   hardware lockout cover firmware and drive faults, not a shorted switch or
   an external feed (≤ 1.0 s, plus 2 s on an `ambiguous` reading), nor an
   outside partial feed into an opposing input that reads `open`, nor an
   outside quadrature feed that reads `off` (accepted residuals, §5.2;
   detecting outside feeds is best effort).
4. **Alerting** when it has no power, Wi-Fi or uplink. A dead thermostat
   cannot send ntfy (review #4 F7). The HA offline alert (§7.5) is the cover,
   and it depends on HA, the site uplink and a notification path.
5. That any equipment runs. Terminal sense shows the thermostat's terminal.
6. That the low-limit works. Firmware sees it only if wired as in §2.7, and
   only when it calls.
7. That a person was told. `ha_acknowledged` means HA processed the alert;
   ntfy `accepted` means the server took it.
8. That all outputs off is thermally safe at an unoccupied cold site.
9. Wall time after an outage until SNTP succeeds.

**Installation holds** (site-specific; review #4 F7 carry-over; lead / Stefan):

- **Every site:** the mechanical low-limit fitted at the furnace or zone
  controller, set below the thermostat's frost setpoint, and **tested at
  the site** (chill or adjust it, confirm heat starts) with the result
  recorded in the device (`low_limit = confirmed`, §2.7; A21 until then).
  Its contacts are rated for 24 VAC at low current (Gate 2 part).
- **Sun Peaks** (unoccupied winter): in addition, the HA offline and
  cold-room alerts (§7.5) configured per zone with an independent sensor, a
  named responder and a notification path; the zone controller's manual R–W
  switch documented; one spare thermostat recommended. Frost and room-air
  thresholds are provisional until bench TH3.
- **Mercer Island:** occupied and mild; the low-limit is required by the
  ruling, the monitoring is optional. Direct-profile cooling is **not**
  held by default (Q-M2, §3.7); it becomes a hold only if bench P3b shows a
  contactor release on a missed notch and DEAD is not moved to 2.2 ms. Site
  check: whether the condenser has its own anti-short-cycle delay.

---

## 6. BLE room sensors

Shelly BLU H&T (BTHome, nominal ≈ 1 advert per minute). The limits are
coexistence and self-heating (§1.4), not energy.

### 6.1 Per-sensor state machine

| State | Behaviour |
|---|---|
| `ACQUIRING` | At pairing or boot: one scan (≤ 3 min, serves every sensor) until 2 adverts with distinct packet ids give period P and phase |
| `TRACKING` | One window per read interval R = 2 min at the predicted time; 2 s nominal, widening to ≤ 4 s with drift; P re-estimated as the median of the last 8 intervals |
| `MISSING` | Up to 2 retries in the same cycle at +P, each ≤ 4 s, within the duty cap |
| `REACQUIRING` | After 3 consecutive missed cycles: one wide scan of P + 10 s (≈ 70 s) serving all sensors; ≤ 1 per 30 min per device |
| `LOST` | Backoff 10 min doubling to a 60 min cap |

If keeping a window ≤ 4 s needs a phase uncertainty larger than the window,
the sensor goes to `MISSING` rather than opening a wider window.

### 6.2 Freshness targets (bench B-tests; to measure, not claims)

Fresh-read fraction ≥ 98 % of cycles per sensor in range; `FALLBACK` ≤ 1 per
week per sensor; BLE duty ≤ 10 % of any rolling hour.

### 6.3 Thresholds (display and control; the dew point uses §4.1)

| Threshold | BLE (R = 2 min) | Built-in |
|---|---|---|
| `STALE` (amber) | > 5 min | > 90 s |
| `FALLBACK` (not used for control) | > 9 min | > 2 min, 3 I²C errors, or out of range |
| Lost alert | > 30 min (A3) | at `FALLBACK` (A2) |

### 6.4 Packets, selection, fallback

- Packets are deduplicated by BTHome packet id and pass range and
  rate-of-change checks. Encrypted BTHome is supported (Q-B2). Identity is
  the MAC address (stability checked on the bench).
- The control set is averaged over sources below `FALLBACK`. A membership
  change is blended over 10 min, except for frost and the dew point.
- Fallback order: control set → backup BLE → built-in → A1.
- **Frost-eligible sources:** every valid source (control set, backup BLE,
  built-in). T_frost is their minimum.

---

## 7. Home Assistant and ntfy

### 7.1 Method (decided: Stefan, 2026-12-10)

A **custom integration installed through HACS**, talking to the thermostat
on the LAN by **local push over a WebSocket** (the hass-macon pattern:
zeroconf discovery, a pairing code on the device, a token, a pinned
self-signed identity). No MQTT broker. The device controls fully without
Wi-Fi, the integration or HA [req F6]; nothing in control waits on the API.
With C power, Wi-Fi is not energy-limited and the device stays reachable.

### 7.2 Local API (Gate 1 shape; field names are a proposal, semantics are requirements)

**Discovery and transport.** A zeroconf service with `device_id`, API major
and firmware version in TXT records; manual host entry too. One HTTPS
listener with a per-device self-signed identity generated at first boot; the
integration pins it at pairing and refuses a change (repair flow). It
serves `POST /api/pair`, `GET /api/health` (unauthenticated: `device_id` and
API versions only), the WebSocket `/api/v<major>/ws`, and the OTA upload
(token required; §2.5).

**Pairing.**

1. An admin or the installer starts pairing on the device. It shows an
   8-digit code, valid 5 min, single use.
2. The integration sends it to `POST /api/pair`; the device replies with
   `device_id`, its certificate fingerprint and a random 256-bit token. The
   device stores only a hash.
3. Each session starts `hello {token, api: "1.x", client}`; the device
   answers `welcome {session, device_id, api, fw, board_rev, profile,
   power_source, capabilities}` or closes with `auth_failed` /
   `unsupported_api`.

- 5 wrong codes lock pairing for 5 min. No pairing path avoids the screen.
- At most **2 clients** (production and test). "Forget Home Assistant"
  (admin or installer) revokes all tokens.
- The token is never shown, logged or in diagnostics.

**Versioning.** `api` is `major.minor`. Minor only adds; both sides ignore
unknown fields; an unknown command is `rejected {reason: unknown_command}`.
A major mismatch closes with `unsupported_api {supported}` and an HA repair.

**`capabilities`:** G present, dew-point backstop enabled,
BLE sensors; `frost_sp_min_c` **5.0**, `frost_sp_max_c` 12.0,
`frost_sp_min_f` / `frost_sp_max_f` **41 / 53**; `a13_limit_c`; `ntfy`
supported. v2 may add `adapter`.

**Device → client.** Every message carries `seq`, +1 per message per
session.

| Message | When | Content |
|---|---|---|
| `snapshot` | After `welcome` and on `resync` | The full §2.1 state map (mode, setpoints, `call`/`hold`/`remaining_s`, `drv`, `out`, `src`, `sense`, `power`, `holdup`, `time`, `ota`, `control`, `master`, `frost`, `w1_external`, `low_limit`, `wiring_check`, `last_reset`, `last_dip`, `commissioning_check_due`, `ntfy` status, `pin_lockout` active only, sensors and ages, dew-point block, `last_change`) and **every open or unacknowledged alert** with `report` and `push` |
| `state` | On change | Changed fields only; ≥ 1 s per field; sensor values ≥ 10 s apart |
| `alert` | Raised, updated, cleared, acknowledged | `{alert_id, rev, code, kind?, class, raised_at, cleared_at?, ack, report, push, pushed_at?, fields…}` |
| `command_result` | Every command | `{id, result, state_seq?}` |
| `heartbeat` | After 30 s with no other message | `{uptime, op_time, time, boot_no, control, ctrl_tick, w1_external}`; `ctrl_tick` is the control task's last full-tick stamp (§1.3): an integration seeing it not advance for > 30 s marks the device `problem` even though the socket is alive |

A `seq` gap or session restart makes the integration send `resync`. **The
device's state always wins**: HA never shows an optimistic value.

**Client → device.** `{id, op, args, session, issued_at?}`.

| `op` | Notes |
|---|---|
| `set_mode`, `set_setpoint` | §7.3 validation and freshness |
| `set_fan` | `auto`/`on`; only when G is configured; HA admin users only (F6). Fan-only is `set_mode` (any user) |
| `ack_alert` | ACK-class only if an admin or the installer enabled HA acknowledge; group acknowledge for A4 (§2.9) |
| `set_frost` | `{enabled?, setpoint?, actor: {ha_user_id, admin}}`; **HA admin users only**; °C only; < 5.0 → `rejected_below_floor`; > 12.0 (54 °F = 12.2 °C) → `rejected_out_of_range` |
| `set_ntfy`, `test_ntfy` | HA admin users only; write-only (§7.6); `test_ntfy` ≤ 1 per 30 s |
| `set_primary` | Admin only |
| `alert_received` | HA receipt of `{alert_id, rev}`; idempotent |
| `resync` | New `snapshot` |
| `hint` | Reserved (§8); expires |

### 7.3 Availability, commands, acknowledgement

**Availability.**

| `ha_link` (device, per client) | HA sees | Bound [proposal; measure] |
|---|---|---|
| `connected` | available | Command → `state` echo ≤ 3 s p95 at DTIM 3 |
| `lost` | unavailable | The integration marks the device unavailable when the socket closes or nothing arrives for **90 s**. The device closes a silent session after 90 s |
| `never` | — | — |

- Reconnect backoff 5 s doubling to 60 s. On reconnect the device sends a
  `snapshot`; there is no other resend queue.
- **`offline` is never a value.** While `lost`, the integration shows every
  entity unavailable (§2.3 rule 3).

**Delivery is best effort; the record is durable.**

- No control, protection or persistence step waits on a send or receipt.
- Alerts with their `report` level, the A20 log, counters, power history and
  `last_change` are written to NVS **before** any transmission, whether or
  not a session exists. A failed send changes nothing except that `report`
  stays `not_sent` / `sent`.
- Every `snapshot` is **rebuilt from NVS and live state**, so a session can
  drop at any point. An alert reaches `ha_acknowledged` only from a receipt
  naming its current `rev`.

**Primary client and the on-device HA icon.** The first client paired is
primary; an admin or the installer can switch it (`set_primary` or on the
device); unpairing the primary promotes the other. The icon shows "Home
Assistant offline" after the **primary** session has been `lost` > 90 s.
Receipts from either client count; the alert records which.

**Command freshness.** No offline command is ever replayed:

1. Commands are accepted only on a live authenticated session and applied or
   rejected at once. The integration must not queue commands while the
   device is unavailable (the service call fails in HA).
2. A command naming an older `session` → `rejected_stale`.
3. With `time = synced`, `issued_at` older than 30 s or > 5 s in the future
   → `rejected_stale`. With `time = unknown`: rules 1–2 only,
   `freshness: transport_only`.
4. Validation: setpoint within the installer range, mode installed, not
   locked; setpoint ≤ 1 per 2 s (coalesced). Failures return `rejected_*`
   (`out_of_range`, `below_floor`, `not_installed`, `locked`, `rate`,
   `stale`, `unknown_command`, `not_permitted`) and the state is re-sent.
5. Local and HA changes are ordered by device receive time; last writer
   wins.
6. **Frost (admin only):** `set_frost` only with `actor.admin = true`, set
   by the integration from the calling HA user's `is_admin`. A call with no
   user context (automation, script) is refused by the integration and by
   the device (`rejected_not_permitted`). The paired token is the trust
   boundary for the assertion; `ha_user_id` is logged. HA can never change
   the floor or an installer setting.

**Acknowledgement, labelled honestly.**

| `report` | Evidence | Wording |
|---|---|---|
| `not_sent` | No session open when raised or changed | "Not reported" |
| `sent` | Written to an open session (that `rev`) | "Sent · not confirmed by Home Assistant" |
| `ha_acknowledged` | `alert_received {alert_id, rev}` for that `rev` or later | "Reported to Home Assistant at hh:mm" |

The integration sends `alert_received` only after it has written the alert
into HA (entity state and event). `ha_acknowledged` means HA processed it,
not that a person was notified.

### 7.4 Precedence, entities

- HA cannot bypass precedence levels 1–7 (§3.4), cannot change installer
  settings, and can re-arm only ACK-class faults when enabled.

| Entity | Direct (G) | Direct (no G) | Demand |
|---|---|---|---|
| `climate` modes | off, heat, cool, fan_only | off, heat, cool | off, heat, cool |
| climate `action` (from `call`, `out` and `src`; `heating` only with `on_confirmed` or `heat_on_master` with W1 powered) with `call_reason` (`demand` / `frost`) | ✓ | no `fan` | no `fan` |
| `binary_sensor` frost protection active (device class `heat`) | ✓ | ✓ | ✓ |
| `binary_sensor.<name>_w1_external` ("heat wire powered from outside", `LOW_LIMIT_CALLING`; device class `heat`) | ✓ | ✓ | ✓ |
| Low-limit: `confirmed` state and setting, last record (diagnostic); wiring-check results; `last_reset`; `last_dip` | ✓ | ✓ | ✓ |
| Frost enabled switch and frost setpoint `number` (5.0–12.0 °C / 41–53 °F, from `capabilities`; HA admin users only) | ✓ | ✓ | ✓ |
| `binary_sensor` equipment check due; `sensor` push status (diagnostic) | ✓ | ✓ | ✓ |
| Control T, humidity, source id, age/state | ✓ | ✓ | ✓ |
| Built-in T/RH, each BLE sensor T/RH/battery/age (diagnostic) | ✓ | ✓ | ✓ |
| Dew point, margin, input ages, inhibit state | — | — | ✓ if enabled |
| Per-channel `call` + `hold` reason + `remaining_s`; `out` and `src` (diagnostic; never merged) | W1, Y1, G | W1, Y1 | W1, Y1 |
| Problem binary sensor per alert class; alert list with `report` | ✓ | ✓ | ✓ |
| `power` (HA values `ok` / `low` / `lost` / `bench`, F8), `lost_at`, `holdup`, `time`, `ota`, `control`, `master`, API version, clients (diagnostic) | ✓ | ✓ | ✓ |
| Acknowledge button (ACK class; only if enabled) | ✓ | ✓ | ✓ |
| Connectivity, `last_seen`, RSSI, firmware, update entity | ✓ | ✓ | ✓ |
| **Integration-side** (§7.5): offline problem sensor; cold problem sensor per independent room sensor | ✓ | ✓ | ✓ |

- **HA `power` mapping** (F8): `ok` → `ok`; `low` → `low`; `dc_injected`
  → `bench`; `shutdown` → `lost` (sent with the last gasp, A4). The internal
  `lost` (≤ 1 s ride-through) is never published; a dip shows afterwards as
  `last_dip`. With no session HA shows unknown/offline, never "lost".
- Entities come from `capabilities` and the profile, never assumptions. No
  fan entity, mode, attribute or `set_fan` exists without G.
- Descriptions say "thermostat call", not equipment state.
- v11.1's frost-backstop entities, NTC sensors and relay counters are
  removed.

### 7.5 Monitoring alerts in the integration (offline, cold room)

Raised **by the integration in HA**, not by the device, so they work when the
thermostat is dead.

**Device side:** `heartbeat` (§7.2); any message counts as liveness.
`boot_no` distinguishes a reboot from a reconnect. Nothing else is needed: a
device cannot report its own death.

**Offline alert** (per thermostat):

| Item | Rule |
|---|---|
| `T_OFFLINE` | **15 min** of continuous unavailability (default; 5–120 min per thermostat) |
| Raises | `binary_sensor.<name>_offline` (problem), a repair / persistent notification with the zone and last-seen time, and an HA event for automations |
| Clears | Session back and a `snapshot` received; says how long, and whether A4 or A12 arrived |
| HA restart | Timer starts at integration start-up with `last_seen` restored |
| Independence | Independent of the thermostat; **not** of HA, the LAN or the uplink |

**Cold-room alert** (per configured independent sensor):

- The installer or an admin maps each zone to one or more independent room
  sensors, read through **HA's own entities** (e.g. BTHome via a Bluetooth
  proxy), never through the thermostat.
- `T_COLD` default **7 °C**, configurable per zone; release at `T_COLD` +
  1 °C. If the frost setpoint is at or above `T_COLD`, the options warn.
- Raises `binary_sensor.<zone>_cold`, a notification and an event. A sensor
  silent > 60 min or `unavailable` raises `<zone>_cold_sensor_lost`.
- Both alerts run on HA's clock and survive an HA restart.

**Delivery** is the site's: a named responder and a notification path (HA
companion app and/or ntfy). Nothing in the integration works when HA, the LAN
or the uplink is down. The device's ntfy push (§7.6) covers HA being down
while the device and internet are up. **A ntfy-only install has no offline
alert** unless an external heartbeat check is used.

### 7.6 Direct ntfy push (optional)

The device may push its own alerts to an ntfy server so they reach phones
when HA is down. Off by default; **best effort** (device powered, Wi-Fi,
internet, server up). UX §4.8.1 owns screens and wording.

| Field | Rule |
|---|---|
| `enabled` | Default off |
| `server` | `https://` only; certificate verified against the built-in CA bundle |
| `topic` | **Secret**, required; shown after saving only as `••••` + its last 2 characters |
| `token` | **Secret**, optional (bearer); shown only as `set` / `not set` |
| `level` | `warnings_and_faults` (default) / `faults_only` / `everything`. A13 always included |

- **Secrets** live in the encrypted NVS partition; never logged, never sent
  to HA (only `server`, the masked topic and `token_set`), never in
  diagnostics, exports or crash dumps; write-only. A button PIN reset keeps
  them; a full factory reset erases them.
- **Sending:** one push per raise and per clear at or above `level`.
  Priority: A13 and E1–E3 `stuck_on` `urgent`; other E-codes (alarm)
  `high`; warning `default`; info `low`. `level` follows the §5.3 severity column. Text: title, code, device
  name, start time; no secrets or location.
- **Rate limit:** the same code ≤ 1 per 30 min; ≤ 10 per hour, then one
  summary push at the end of the hour. `test_ntfy` does not count.
- **Never in the control path:** network task, bounded queue (16; overflow
  drops the oldest non-frost entry and counts it). Retries 30 s doubling to
  30 min for up to 24 h; queued pushes survive a restart.
- **Clock:** while `time = unknown`, pushes stay queued (`clock not set`);
  frost alerts go first after sync.
- **Warm connection** (v7 §3.3): while ntfy is enabled the device keeps one
  TLS connection to the server open (HTTP keep-alive; reconnect at most
  every 5 min [proposal]), so the last gasp needs no handshake.
- **Last gasp** (lead Q-P1): after the HA alert, one POST of A4 on the warm
  connection, best effort, only if `E_adm` ≥ 1.56 J after the HA event
  (§2.4), and stopped at `V_STOP`; no
  retries (§2.4). If it did not go,
  A4 is pushed after AC returns or at the next boot.
- **Status:** per alert `push` ∈ {`off`, `not_sent`, `failed`, `accepted`};
  `accepted` is never shown as "delivered". Device `ntfy` ∈ {`off`, `ok`,
  `failing{reason}`}. **A19** after 1 h of failures or 5 in a row; not
  itself pushed.

ntfy cannot tell anyone that the thermostat is dead.

---

## 8. Hooks for predictive early shut-off (later)

- L2 is a replaceable pure function; `R_PREDICTIVE_STOP` is reserved.
- A predictive stop cannot shorten `D_MIN_ON` or a min-run, and cannot
  suppress frost.
- L1 publishes a filtered dT/dt with a confidence; 7 days of 5-minute history
  go to HA for model fitting.
- Hints from HA expire; no hint means non-predictive behaviour.
- The UI shows "Not calling · anticipating", never a bare idle below
  setpoint.

---

## 9. Hardware dependencies and tests

### 9.1 Hardware interface used (power v7.3 §9.1) and remaining needs

| Group | v7 signals | Firmware use |
|---|---|---|
| Safety outputs (10 kΩ pull-downs, non-strapping) | `WDI` (idles low; 10–100 µs high pulse, falling edge kicks; first kick 1200–1300 ms after reset release), `ARM_SET`, `REQ_M`, `REQ_W1`, `REQ_Y1`, `REQ_G`, `CLR_GAP`, `RUN_HOLD`; `CLR_WDR` (clears `WDT_RST` only) | §1.3, §2.3, §2.4 |
| Other outputs | `CHG_INH`, `BL_PWM` (pull-down), `PANEL_RST` (pull-down), `TOUCH_RST` | §1.3, §2.4 |
| IRQ | `AC_FAIL` | §2.4 |
| Status bytes (two cascaded 74HC165) | byte 0: `ARM`, `AC_FAIL`, `GAP`, `HOLD_TRIP`, `PF`, `LOCKOUT_BOTH`, `CELL_OV`, `V_DRV_PG`; byte 1 bit 0: `WDT_RST` | §2.3, §2.4, §5.5 |
| External ADC | Terminal bursts C, R, W1, Y1, G, Rh_sw, R, C in ≤ 80 µs, ≥ 8 per half-cycle: `TS_R`, `TS_C`, `TS_W1`, `TS_Y1`, `TS_G`, `TS_RHSW`; `V_AC`; slow: `V_BUS`, `V_SUP`, `CELL_NTC` (10 used + 2 spare; `POL` removed in v7.3) | §2.3, §2.4 |
| Sense terms (power v7.3 §5.7) | e = (v_T − v_C)/(v_R − v_C) per valid burst; burst/half-cycle/window validity; `F_SENSE_REF`; `T_BLANK` 3 cycles; `T_AMB` 2.0 s; paths A/A′/B; POWERED / CONFIRMED_OFF / OPEN / AMBIGUOUS; `TS_STATE_x` (`FULL`, `HALF_POS`, `HALF_NEG`, `OFF`, `OPEN`, `AMBIGUOUS`, `NO_AC`) over 6 cycles; `PROBE` band (R_probe 9.4 MΩ); DEAD notch 3.0 ms ± 10 % | §2.3, §3.7 |
| Button | reset/recovery GPIO (non-strapping, MCU only) | §2.7 |

Remaining needs:

| ID | Need | For |
|---|---|---|
| HD-1 | Gate 2 / bench T1: the OPEN band (0.15–0.70) from fitted capacitances and cable length (0, 3, 15 m) | §2.3 |
| HD-2 | Gate 2 / bench T5: the `PROBE` band (≈ 0.2–0.6); with T5 and PG1 (prov) it sets `PROBE_GATES_CLOSE` per board revision | §2.3.2 |
| HD-4 | Wired surface probe (dew point), if any | §4.1 |
| HD-5 | Gate 2 datasheet check: the fitted flash part's worst erase/program time fits the 0.6 s flash-completion budget (power v7.3 makes 0.6 s and 0.3 s firmware design limits) | §1.2, §2.4 |
| HD-6 | Self-heating sources and TH2/TH3 bench data | §1.4, §2.6 |

Power v7.3 replaces `POL` with `TS_R`/`TS_C` and adds the validity rules,
`F_SENSE_REF`, `T_AMB`, the path deadlines, the AC-loss cross-check, proof
steps 0 and 5, `V_STOP` and the 15 F cell (§1.3, §2.3, §2.4, §5.5). No
**(prov)** names remain. v13's HD-3 and HD-7 to HD-10 are answered by power v7.2 (cold-start
`WDT_RST` = 0; `WDI` polarity and first kick; the notch bound; two-polarity
sense; no `WDO_SEEN`, the positive attribution is `WDT_RST` ∧ `V_DRV_PG` ∧
`HOLD_TRIP`).

### 9.2 Deterministic host tests (CI, injected clock and I/O model)

1. **State machine:** every `call[ch]` transition per profile; WAITING ↔
   HELD rules; condition reasons never carry `remaining_s`.
2. **Hysteresis:** both profiles, both directions, at the band edges.
3. **Timers:** `Y_MIN_OFF`, `Y_MIN_RUN`, `Y_CYCLES` (op_time window across a
   reboot), `W_MIN_RUN`, `W_MIN_OFF`, `CHANGEOVER`, `D_MIN_ON`, `D_MIN_OFF`,
   `BOOT_HOLD`, `FAN_OVERRUN`; min-run never delays a protective stop.
4. **Mode changes mid-call:** every pair in §3.2/§3.3.
5. **Interlock:** a property test over random command and fault sequences:
   `REQ_W1 ∧ REQ_Y1` is never commanded; `T_INTERLOCK` respected; Y1 never
   requested while W1 is energised; a forced both-high write is refused and
   logs E5; `LOCKOUT_BOTH` = 1 → `F_LOCKOUT_BOTH`.
6. **G then Y1:** sequence, `R_FAN_FIRST`, G loss during cooling; cooling
   starts on a live `stuck_on`/`external`/`unrequested` G and is held
   (`R_FAN_FAULT`) on a dead faulted G; `fan = on` drives G through heat and
   cool calls; `set_fan` refused for non-admin and without G.
7. **Sense classification and discrimination (fault injection):** from
   synthetic burst streams (`TS_R`, `TS_C`, `V_AC`, `TS_x` at both mains
   frequencies, logic ground at varied potentials): e = (v_T − v_C)/(v_R −
   v_C) per polarity with R/C interpolation, every class edge (0.05, 0.10,
   0.15, 0.70, 0.80), each burst-validity rule (R/C step, rail clip, < 70 %
   of peak, < 8 V), half-cycle (< 4 valid bursts) and window (< 10 of 12)
   validity, `F_SENSE_REF` at ± 10 % for 3 half-cycles, `T_BLANK` after a
   command, `NO_AC` on `AC_FAIL` or `V_AC` < 16 VAC; `FULL`, `HALF_POS`, `HALF_NEG`
   (one-polarity in every cycle), `OFF`, `OPEN`, `AMBIGUOUS` (no prior state
   carried; an invalid window is `AMBIGUOUS`); HALF counts as powered; an
   unrequested powered terminal opens the master within `T_DETECT`; an
   unrequested `ambiguous` W1/Y1 opens it at `T_AMB` = 2.0 s (≤ 2.3 s) as
   `F_SENSE_AMBIG_x`, and not before; on G alarm only; requested
   channel → `F_NO_OUTPUT_x`, `F_HALF_OUTPUT_x`, `F_SENSE_AMBIG_x` at
   `T_NO_OUT`; the §2.3.1 table row by row: falls with `TS_RHSW` `PROBE` or
   `off` → `F_STUCK_ON_x` with class; `full` with `PROBE` and no other
   `full` → external; persistent HALF with `PROBE` → `F_SENSE_HW`; every
   other outcome → `F_BACKFEED` (never `external`); W1 external →
   `LOW_LIMIT_CALLING`/A20, master re-closed through the probe, Y1 held,
   info → warning above 10 °C after 10 min; Y1 external → W1 held
   `R_Y1_EXTERNAL` until 3 cycles after `TS_Y1` reads `off`, G allowed; G
   powered during a call → `F_G_UNREQUESTED`, check deferred; G external →
   master re-closed; `T_RECHECK` only with no call; daily master test →
   `F_MASTER_SHORT` unless `PROBE`; `F_MASTER_OPEN`; `F_OPEN_x` configured
   vs unconfigured.
8. **Stuck-on responses:** W1 with heat wanted → `heat_on_master` cycling
   with the W1 timers (state map per §2.3.2), Y1/G never requested; heat
   not wanted, or no valid T_ctrl without a frost source → master open.
   **Each veto during master-cycled heat** (AC loss, `power` ≠ `ok`,
   invalid T_ctrl, configuration change, commissioning, sense unqualified,
   `out[Y1]` ≠ `off`, any `ambiguous`, E2/E4/E6/E7/E8/E10/E11) opens the
   master at once; no Y or G request while it is closed; a known W1 short
   reading `TS_RHSW` `off` at the probe does not raise E11;
   min-run ignored; safe mode keeps it only with qualified sense and no
   veto. Y1 → master open, all calls stop. **G → master never held open,
   W1/Y1 calls still run**, G never re-requested.
9. **AC loss:** `AC_FAIL` → `REQ_Y1` low, Y1 min-off and `CHANGEOVER` from
   the AC return; W1/G kept through a dip (master not opened for `no_ac`);
   `CLR_GAP` only after min-off and with `AC_FAIL` = 0; 1.0 s → ordered
   all-off ≤ 0.1 s, `RUN_HOLD`, flash completion ≤ 0.6 s then persist
   ≤ 0.3 s into the pre-erased sector before publishing, record abandoned
   by CRC when over budget, last gasp: one best-effort HA event attempt
   if `LG_GUARANTEED` or admitted (no test asserts delivery), ntfy only if `E_adm` ≥ 1.56 J, step 4 stopped at
   `V_STOP`; the AC-loss cross-check (no
   valid `TS_R`/`TS_C` peak ≥ 16 VAC for 0.1 s with `AC_FAIL` = 0) enters
   `lost` and `T_C_LOST`, drops `REQ_Y1` in firmware and raises
   `F_AC_SENSE`; kicks withheld
   (WDO reset) 1.0 s after the last step if input returned; `lost` keeps
   W1/G requests and the master state, `shutdown` drops them (UX N7);
   re-arm through the §2.3.2 close procedure only after 1 s clear and
   `V_AC` ≥ 19.2 VAC; `low` at 18.7 / 19.2 VAC; `F_AC_SENSE` bands
   19.0 / 15.0 VAC; `last_dip` exact; A4 `outage = exact`; A5 logs every dip
   during a call, shown/pushed only above 3 in 24 h; `R_MIN_OFF`
   `cause = power_dip`; HA `power` mapping (internal `lost` never published);
   `F_AC_SENSE`, `F_HOLD_TIMER`. Reboot: full lockouts at every boot;
   reboot loop → A12 → rollback → E9.
10. **Watchdog policy and display staleness:** no kick when a check fails,
    when a full tick is > 12 s old, or when the classification is > 200 ms old; no
    catch-up pulse; spacing within 950–1300 ms under jittered ticks;
    `WDI` idles low and each kick is one 10–100 µs high pulse; first
    kick 1200–1300 ms after reset release on the boot where the proof
    completes, never earlier, and **no kick on any boot before the proof
    completes**; boot proof (§5.5, power v7.4 §5.6, review #7 F4) against
    a TPS3430 and latch model (power FX-SH can force `WDT_RST` = 1): step 0
    (cold boot resets `PROOF_ATTEMPTS`; `ARM` 0 and `GAP` 1); step 1 (`WDT_RST`
    1 → one `CLR_WDR` edge → 0, else `F_WDT_LATCH` and unarmed; a POR 0 is
    never taken as a clocked clear; `PROOF_ATTEMPTS` incremented and read
    back before `CLR_WDR`; `ACF_SEEN` cleared with `WDT_RST` and both read
    0); **`GAP` untouched by the proof**: a
    cold boot keeps `GAP` = 1 through the proof and the first master close,
    and a `REQ_Y1` forced high during and after the proof (test build)
    never reaches EN_Y until `CLR_GAP` after min-off, with every other
    output inhibited until its own admission; step 2 (`ARM` = 1 ∧
    `V_DRV_PG` = 1, flag commit ≤ 1.20 s, no read after the write);
    **both sides of the commit**: a WDO injected just before, during (torn
    write, CRC) and just after the flag write; step 4 flag erased before
    evaluation; pass only with a valid flag ∧ `WDT_RST` = 1 ∧ `ARM` = 0 ∧
    `V_DRV_PG` = 0 ∧ `ACF_SEEN` = 0 ∧ `GAP` = 1 ∧ supervisor OK ∧
    `HOLD_TRIP` = 0 (each one false → no pass; `GAP` = 0 →
    `F_WDT_SELFTEST`); an `AC_FAIL` pulse inside the proof sets `ACF_SEEN`
    → interrupted; a reset at any point after the increment counts; a **stale latch** never
    passes; a power interruption, an MCU-only reset or an `AC_FAIL` inside
    the proof → interrupted and retried, ≤ 3 attempts per power-up, then
    `F_WDT_SELFTEST`; a flag consumed once (a second boot finds none);
    `WDT_RST` = 1 ∧ `ARM` = 1 → `F_ARM_STUCK`; step 5 1 → 0 edge, else
    `F_WDT_LATCH`, unarmed. **Episode counts**, separately: a cold boot
    has exactly one intentional WDO and no unplanned; a **synthetic
    MCU-only injection** (test image: panic, task WDT, `esp_restart()`)
    at every kick phase 0–1300 ms in 10 ms steps has at most one
    unplanned WDO (`WDO_UNPLANNED`, `safety_watchdog`) before the
    intentional one; a **release planned reset** (OTA, user, last gasp)
    has exactly one WDO, which is the next boot's proof WDO; outputs open
    throughout; `ARM` = 1 at boot after an MCU-only reset is "previous
    session armed", never a pass or E5; no `REQ_x` high at any step; a
    powered terminal never affects the result; alive 2.5 s after the flag
    write → `F_WDT_SELFTEST`; a failed proof still kicks afterwards with
    `ARM` refused; `WDT_RST` attribution for every combination of latch,
    flag and ESP32 reset reason; `BL_PWM` stays low until a frame from
    current state is drawn; `last_reset` classification.
    The display shows a call word only from a snapshot < 5 s old, else "Thermostat
    not responding"; `ctrl_tick` in `heartbeat`.
11. **Frost:** transitions in every mode; floor and range validation (4.9 °C,
    5.0 °C, 12.0 °C, 12.2 °C; 41/53/54 °F); admin-only; boot check A15;
    A13 timing and hysteresis.
12. **Dew point:** inhibit/release with hold, stale-input inhibit, profile
    enable.
13. **BLE:** acquisition, tracking with drift, misses, bounded reacquisition,
    duty cap, staleness thresholds, fallback order, blend.
14. **Persistence corruption:** each record's A/B with one or both copies
    bad; schema mismatch; power cut mid-write (simulated).
15. **HA API:** pairing (code expiry, lockout, 2-client limit), versioning,
    `seq`/resync, command freshness (session, `issued_at`, `transport_only`),
    every `rejected_*`, admin-only frost/ntfy, entity set per profile (no fan
    without G).
16. **Best-effort delivery:** alerts raised with no session, a session
    dropped mid-message, and reconnect: NVS record and `report` levels
    unaffected by network outcome; the next `snapshot` complete; `rev`
    receipts.
17. **A4 outage:** exact (dip with the device up), unknown → bounded → combined, group acknowledge,
    no anchor.
18. **ntfy:** masking, write-only, rate limits, retry/backoff, queue
    overflow, clock gating, A19.
19. **PINs:** lockout doubling persisted across reboot; A18; button recovery
    gates (no 24 V, > 120 s, release before 10 s).
20. **Wording conditions:** "all outputs off" and "calling" only per §2.3.
21. **Wiring check:** every result of §2.7 from injected TS and
    `AC_FAIL`/`V_AC` states; which results block finishing; W1
    `energised_idle` accepted as the low-limit; `wiring_changed` after 10 min
    stable at idle re-enters commissioning; low-limit record, A21 and the
    `setting_c` ≥ `FROST_SP` refusal.
22. **Master table and close procedure (§2.3.2), exhaustive:** every
    hold/force row and its order; `REQ_M` never rises outside step 5 (a
    property test over random event sequences); every close type × each
    of {no fault, known G short, known W1 short, known W1 + G, persisted
    Y1 short, newly introduced Q_W / Q_Y / Q_G short (full and single-FET,
    into a load and into an `open` terminal)} × {boot, AC return, recheck,
    installer clear, trust return, `single_first` release,
    `heat_on_master`}; probe rules a–k in order, raw observation logged
    apart from the result; masked probe: known G short → close permitted,
    Y1 min-off gate forced, a hidden Q_Y short found at the proof ≤
    `T_DETECT`; known W1 short → `heat_on_master` only, sense qualified
    under the masked pattern, every veto (power, T_ctrl, Y1 ≠ `off`,
    `ambiguous`, each INSTALLER fault, safe mode with and without
    qualified sense); proof aborts on a terminal turning `full`/`half_*`
    from `off` and from `open`, on `ambiguous`, `unknown`, unqualified sense
    and `AC_FAIL`; probe miss forces effective `PROBE_GATES_CLOSE` = 0
    (persisted); effective `PROBE_GATES_CLOSE` for every combination of
    board flag, `y1_load`, `y1_restart_protection`, probe miss and `K`;
    `F_UNEXPECTED_LIVE` `multiple` (never releases) and `single_first`
    (W1, Y1 or G; releases on one `off` window, not on `open` or
    `ambiguous`; fresh probe; `full` again → held again; no A20 or
    `ext_energised` history written); row-5 re-close after 10 s qualified,
    3 in 1 h → E5; Y1 min-off wait shown as `admitting` / `R_ADMISSION`;
    E8 on an unreadable record. **Probe and proof tables (review #7
    F2):** every (`ρ+`, `ρ−`) pair over {`X`, `O`, `A`, `P`, `H`, `W`} ×
    `K` ∈ {∅, G `FULL`, G `HALF_POS`, G `HALF_NEG`, W1 `FULL`, W1
    `HALF_*`, W1 + G} × each stage-2 terminal pattern reaches exactly one
    row; nothing unlisted closes (default no close); a `HALF` mask
    accepts `P` or `H` only on its blocking polarity; `A` for `T_AMB` →
    E11 `ambiguous` (the E4 case), never a close; mask changed (r4, p3);
    every proof row in order, an invalid Rh_sw → abort, never
    `F_MASTER_OPEN`; `off` ↔ `open` between probe and proof passes; proof
    bound: one non-passing proof per epoch, `proof_hold` persisted across
    reset and AC return, lifted by installer clear or by changed, qualified
    readings at most once per 24 h, a second non-passing proof → installer
    only; Y1 min-off restarted at each abort; **proof order** (review #8
    F2a): Rh_sw valid and not `full` with a terminal `ambiguous` → p5
    `F_MASTER_OPEN`, never an abort; p7 at the deadline (no complete
    window; a valid window matching no row); **reservation**: a reset,
    WDO, AC loss or power loss injected after the `proof_resv` write,
    after `REQ_M` rises, during the outcome commit and between the pass
    erase and the first admission → the next boot sets `proof_hold`
    (cause `interrupted`) and never closes again in that epoch; a failed
    `proof_resv` write → no close; a load that picks up
    intermittently is pulsed by at most one non-passing proof per 24 h;
    `TS_SAFE` alone used for opposing-call authorization, close and
    re-close: `off` with fewer than 5 of 6 valid half-cycles on either
    polarity, or a low-e reading above `V_OFF_MAX`, never authorizes;
    `open` on both polarities of a configured terminal (`open_ok`)
    authorizes the close, a re-close and the opposing call, raises
    `F_OPEN_x` and blocks that channel's calls while the others run; `open`
    on one polarity, `half_*` or `ambiguous` blocks (t6b).
23. **External attribution (false and ambiguous evidence):** outside power
    only with qualified sense, `TS_x` `full`, `TS_RHSW` = `PROBE` and no
    other terminal `full`; a back-feed through a shorted switch
    (`TS_RHSW` powered), `TS_RHSW` `off`, a masked probe (`unresolved`
    cause `masked`), two `full` terminals
    (`F_UNEXPECTED_LIVE`), an unread status byte, `AC_FAIL` in the window,
    an `unknown` window or an `ambiguous` reading → `unresolved`/fault,
    never `external`; high-impedance and partial outside feeds (e between
    the bands, one polarity, intermittent cycles) → `ambiguous`/`half_*`,
    never `external` and never `off`; an external Y1 never re-enables
    W1 until 3 cycles after `off`.
24. **Restart matrix (§3.7):** every origin row, including a dip (origin =
    AC return, not `lost_at`), the end of an outside Y1 feed (origin at the
    first `off` window), unqualified/`ambiguous`/`unknown` periods
    (origin moves while untrusted), reset (boot); a persisted or command
    timestamp never shortens an origin; stale demand re-evaluated, never
    resumed (no `ENDING`, overrun or min-run carried); the G prerequisite
    restarts after a dip, unqualified sense or reset.
25. **Evidence vs source:** `no_ac` never yields `not_energised`,
    `off_verified` or "all outputs off" (W1/G ride-through, external W
    live); both only with qualified sense; a terminal reading `open`
    yields `not_energised` and `close_ok` but never `off_verified`, "off"
    or "all outputs off" (v13.8.1); `out`/`src`/`drv` published separately.
26. **Last-gasp energy (§2.4, power v7.4 §3.2):** `V0_meas` from the
    ring 50–60 ms before the `AC_FAIL` edge, `V0_hi`, `V_REQ`, `V_STOP`,
    `C_low` and `E_adm` match power's code block at the ready floor
    (2.2725 V), typical charge, a 15 F cell at end of life, `C_est` ± 10 %,
    10.0 F, cold and warm; `V_MAX50` over the last five means; admission thresholds 0.41 / 0.67 / 1.56 J at
    their boundaries; `LG_GUARANTEED` runs persist without admission
    and then attempts HA (best effort, `V_STOP` stop); the model checks
    ≥ 25 % reserve at the persist end and that the HA attempt never
    takes the stop below it (no pass criterion on HA delivery or on
    completing the attempt); below ready or degraded → admission only; ring invalid →
    `V0_hi` = 2.55 V, admission only; a simulated `V_SUP` that falls
    faster than planned stops at `V_STOP` during step 4 (`LG_STOP_EARLY`
    logged) but a single TX-burst dip that `V_MAX50` spans does not; never cuts a
    flash operation; persist over 0.3 s abandoned between pages with a
    failing CRC; a power-model check that the true reserve at the stop is
    ≥ 25 % for every true V0 and C within the stated errors;
    `RING_VALID` needs ≥ 6 consecutive valid means (5 → invalid); an HA
    attempt only on an open session; backlight off throughout;
    `F_HOLDUP_DEGRADED` below `C_est` 10.0 F; no firmware airtime rule
    exists (a build check that the stack caps are configured, with no
    control dependence on them).
27. **UX N3/N4:** A20 text and `binary_sensor.<name>_w1_external`; every
    channel waiting in the start-up wait carries `R_ADMISSION` with
    `remaining_s` while `master = admitting`.
28. **Protective deadlines (§2.3 P1–P8) at boundaries:** onset at every
    offset within `T_BLANK` of a command on that terminal and on Q_M, both
    mains frequencies → endpoint ≤ `T_DETECT` (path A′); outside it ≤ path
    A; `ambiguous` and invalid-window onsets → endpoint at `T_AMB`,
    ≤ 2.3 s (path B), never earlier than `T_AMB` and never later; W1
    `ambiguous` during a Y1 call drops Y1 at path B, W1 powered at A/A′;
    `F_SENSE_REF` (a reference string open, an offset lost, a buffer
    stuck) → every terminal `AMBIGUOUS`, nothing confirmed off, the master
    opened on path B, no close or re-close until valid; one `AMBIGUOUS`
    half-cycle in a window of `OFF` → `ambiguous`, never `off`, never a
    release, close or interlock permit; during `T_AMB` no affirmative word
    is shown.
29. **Rendering predicates (§2.3.2):** for every combination of `call`,
    `drv`, `out`, `src`, `sense`, `power` and the blanking/check/probe/
    proof states, the screen/HA/ntfy word is the one the table allows: no
    affirmative "Calling" or "Off" while `out` is `unknown`/`ambiguous`, no
    previous word kept, "Power interrupted" in `lost` with W1/G riding
    through; each E1–E3 kind equals the raising `src`, sub-causes in
    `cause`.

### 9.3 Bench / HIL only (host tests cannot show these)

| Group | What | Needs |
|---|---|---|
| S1 | Two-polarity classes and `TS_STATE_x` at 17.5–30 VAC, 50 and 60 Hz, with real loads, open terminals and 0/3/15 m cable (bench T1); the `PROBE` band (bench T5); burst validity and `F_SENSE_REF` with edge-timed FET shorts, reference faults, partial and half-wave feeds, and the discarded-burst rate (bench T6) | Isolated 24 VAC, simulated loads (resistive and relay-coil), bench operator |
| S2 | Stuck-on and not-responding detection with an injected shorted / open switch **and a single shorted or open FET** (half-wave; bench F1h, F1m), onset FX-RC to release FX-CM ≤ 1.5 s; **pre-close probe finds an injected Q_Y short (full and single-FET) into a real contactor coil without energising it** (with T5, sets `PROBE_GATES_CLOSE`); **C2/T5 probe matrix** (review #6 F2, #7 F2d): either FET of each output, each polarity; a known W1 or G mask; bad reference; single and multiple loads; a low-limit active and releasing; R/C reversed; multiple and partial outside feeds; a proof abort with no repeated pickup; **an interrupted proof at each boundary** (power cut and WDO after `proof_resv`, after `REQ_M`, during the outcome commit) with masked and mixed loads, no second pulse (review #8 F2b); quadrature and phase-shifted outside feeds at the sampling-phase extreme (T6, review #8 F1, recorded as the accepted residual); high-impedance inputs, with E4 pickup recorded (no-pickup is claimed only if the fitted design meets it); **PG1** (prov) for the Y1 min-off bypass; the discrimination test (bench T3, F2b deferred G check); an outside feed on each terminal, with `TS_RHSW` read during the check; master shorted (daily test) and open; **persisted shorts across reset and AC return; a short into an unloaded terminal found at the proof close; protective stops during `heat_on_master`** (bench F1/F2/F3/F8) | Same, fault jig |
| S3 | Hardware W1/Y1 lockout with both requests forced high by a test build; `LOCKOUT_BOTH` read | Same |
| S4 | `AC_FAIL`, Y1 off at once, `GAP`, `HOLD_TRIP` and the ≤ 2.0 s cut for thermostat-fed calls with the MCU halted (≤ 1.63 s predicted); with the AC detector held "present": the firmware cross-check ≈ 1.2 s, and separately the PF + `HOLD_TRIP` backup ≤ 2.6 s (P7(a)/(b)); dips with W1/G riding through; last-gasp energy on the 15 F cell (persist guaranteed when ready and not degraded with ≥ 25 % reserve at the persist end; one HA attempt ≤ `T_HA` 0.8 s **characterised**, best effort, never below the reserve, including a contiguous radio burst against the 50 ms `V_MAX50` sample (Gate 2); ntfy best effort; power v7.6 P8(c)–(h), B4). **P4 attribution build:** a test-only image keeps kicking and suppresses its own `T_C_LOST` all-off and `REQ_M` drop, logging the status bytes at 10 Hz, so the cut is attributable to `HOLD_TRIP` (WDO high, `WDT_RST` = 0); refused by a build-time check in release images. **P3b/P5:** phase and voltage edge cases, 1–6 ms notches every 15° of phase with a site-type contactor (FX-CM): any release ≤ 9.6 ms triggers the Q-M2 fallback; loaded-contactor dropout without `GAP`; the last-gasp admission on the 15 F cell (bench P10 restart rows); the G prerequisite across dips, restoration with stale demand | Programmable AC source; site-type contactor |
| S5 | Watchdog (bench W3, W7, W8, W9; P4(b)–(d) with FX-WDK on `WDI`): halted MCU → reset, `ARM` cleared, every output and the master off; `WDI` polarity; boot-to-first-kick 1200–1300 ms on the release image (W9); window limits; boot self-test shows `ARM` 1 → 0 without actuating; `WDT_RST` witnessed 0 after the flag write, set by WDO, cleared by a clocked edge after (steps 1, 2, 5); a stale latch, a power interruption, an MCU-only reset and an `AC_FAIL` inside the proof, ≤ 3 attempts (W5 (i)–(viii), FX-SH); first service measured from reset release to the first `WDI` edge on the pass boot, after exactly one intentional WDO on a cold boot (W9); **synthetic MCU-only injection** in a test image (panic, task WDT, `esp_restart()`) at kick phases 0–1300 ms: at most one extra WDO, then the intentional one, outputs open, attribution (W10); **release OTA** separately: one planned WDO only; sliding-window VA RMS at 100 % airtime with repeated inrush at cold/EOL ESR, and the effect of the stack TX caps (P1, P1(f), P8). **Frozen screen** (bench v8 W7): halt the MCU, and separately the UI task, mid-call; the panel goes dark and never shows a stale "Calling for heat" | Debugger |
| S6 | Reset, brown-out and power-up: no output pulse at any terminal | Scope on all terminals |
| S7 | Low-limit visibility: a low-limit (or switch) R–W at a simulated furnace terminal block, read as `LOW_LIMIT_CALLING` (A20) and the low-limit record (bench v8 LL1–LL2) | Simulated furnace terminals |
| TH2 / TH3 | Self-heating; built-in sensor room-air accuracy at low temperature (frost floor and A13 are provisional until TH3) | Climate chamber or cold room |
| B | BLE freshness and duty with Wi-Fi active | Shelly BLU H&T |
| HA | Real HA: entities per profile, offline and cold alerts, restart behaviour | HA test instance |

None of these has been run. Connecting real HVAC equipment (the observation
check, site low-limit test) needs Stefan's authorization per site.

---

## 10. Open questions and changes for other documents

### 10.1 Open questions

| ID | Question | For |
|---|---|---|
| Q-E5 | Where each site's low-limit senses. **Default (lead) until Stefan answers:** in the zone it protects, at its coldest spot, own cable to the furnace or zone controller. With that default a warm zone and the low-limit calling escalates A20 to warning | Stefan |
| Q-T1 | OEM timers and the furnace fan behaviour | Stefan |
| Q-T2 | Min-run on user Off | lead |
| Q-T3 | Zone/plant reversal rule at Sun Peaks | Stefan |
| Q-DP1 / Q-DP2 | Sun Peaks surface bound and representative humidity | Stefan |
| Q-B2 | BLE encryption | Stefan |
| R10 | Calibration record and bench tool for TH2/TH3 | firmware (Gate 4), bench plan |
| Q-PG1 | Bench plan: add PG1 (min-off bypass qualification per named board and contactor family). Bench v8.4 does not have it; until it does, `PROBE_GATES_CLOSE` stays 0 | electronics |
| Q-M2 | **Site check:** does the Mercer Island condenser have its own anti-short-cycle delay? Default (lead): no contactor dropout on missed notches (≤ 3.3 ms); bench P3b verifies; fallback DEAD 2.2 ms or an MI cooling hold (§3.7) | Stefan |

Resolved in v13.6.1/v13.6.2: **Q-W7** and **Q-W8** (lead, power v7.4.1:
`open` on both polarities of a wired terminal does not block the close or
the opposing call; `F_OPEN_x` blocks that output only).

**Accepted residual (lead, Q-W8):** `open` on the opposing terminal
authorizes a W1/Y1 call, so an outside ≈ 20–270 kΩ feed into a supported
electronic input on the opposing wire could overlap unseen (§5.2).

**Accepted residual (lead, review #8 F1):** an outside quadrature feed
shifted more than about 70° from R can actuate a supported input while
reading `off` (power v7.5 phase bound); detecting outside feeds is best
effort (§5.2). The guarantee is
that the thermostat's own switches never energise an opposing call.
Resolved in v13.7.1 (power v7.5): **Q-P3** (`V_MAX50` and the ESR term in `V_STOP` replace `ΔV_TX`/TX pause; no-ring rule `V0_hi` = 2.55 V; WDO sets `GAP` and the proof never touches it, `ACF_SEEN` witnesses `AC_FAIL`; `WDT_RST` cleared from a delayed V_SYS supervisor, so a rail ramp cannot leave a stale 1).

Resolved in v13.6 (power v7.4): **Q-W6** (`TS_SAFE`, `V_OFF_MAX`, ≥ 5 of
6 per polarity; PROBE band still provisional to T5) and **Q-P2** (`T_HA`
0.8 s guaranteed at 15 F, +9.1 %; superseded in v13.8: the HA attempt is
best effort).
Resolved in v13.1: **Q-M1** (lead ruling 7605954925; firmware keeps the
wait until T5/S2 prove the probe, §2.3.2) and **Q-W1** (power v7.2).
Resolved in v13.2: **Q-W2** (power v7.2.1; §2.3.2). Resolved in v13.3:
**Q-W3** (lead: the `single_first` release applies to W1, Y1 and G).
Resolved in v13.4: **Q-W4** (power v7.3 §9.1; HD-5 stays a Gate 2
flash-part check, §9.1). Resolved in v13.4.1: **Q-W5** (power v7.3.1
single-FET probe estimate, §2.3.2; bench T5 measures it).

- **Fan-only timer:** v12 has none (fan-only runs until stopped); adding one depends on Stefan's answer to UX Q2.

### 10.2 Conflicts with other documents (for the lead)

- `requirements.md` (line 85) still limits idle open-wire detection to "W1
  and G at idle where the sense allows; Y1 by the commissioning cooling
  test". Power §5.7 and this spec (§2.3) check **every** configured terminal
  at idle with the master closed. Requirements needs the change.
- UX §8.5 keeps the previous word while the classification is uncertain.
  v13.3 (review #6 F8) replaces that: intent-only words, never the
  previous word (§2.3.2 rendering predicates). UX needs the change.

### 10.3 UX-visible changes in v13.8 / v13.8.1

0. (v13.8.1) "Off" / "all outputs off" needs every configured terminal
   `off_verified` (`out` = `off`); a terminal reading `open` is never
   shown or published as off. It shows "thermostat calls stopped" with its
   E1–E3 `open`.

1. **Last gasp:** the guarantee is outputs stopped and the shutdown
   record persisted. The HA "power lost" event is **one best-effort
   attempt**; no screen, HA text or documentation may promise it. Without
   it, HA still sees the loss by availability timeout, and A4 goes out
   after AC returns or at boot.

### 10.3-v13.6 UX-visible changes in v13.6

1. (Superseded by v13.8.) The HA "power lost" event was guaranteed;
   it is now a best-effort attempt.
2. `F_HOLDUP_DEGRADED` (A7) at `C_est` < 10.0 F; it may show near the
   cell's datasheet end of life.
3. Boot may take up to 3 proof attempts after interruptions, each with its
   own watchdog reset.
4. A configured terminal reading `open` on both polarities does not block
   the close or the other outputs: E1/E2/E3 `open` (alarm) at once, that
   output's calls blocked, the others run (v13.6.2). For example, heat
   still works with a broken Y1 wire.

### 10.3a UX-visible changes in v13.5

1. **Last gasp** (HA part superseded by v13.8): only persist + one HA
   event are guaranteed (where admitted); ntfy is best effort. No publish-time figure ("≥ 3.5 s") may
   be shown or documented.
2. **E11 causes:** `short`, `ambiguous`, `unexplained`, `proof_hold`, with
   "Thermostat calls stopped" (never "all equipment off"); `proof_hold` can
   lift itself once per 24 h.
3. **`mask_changed`** cause on a known stuck-on fault.
4. `unresolved` gains cause `masked` (powered terminal under a masked
   probe; never shown as "powered from outside").
5. Boot may take one extra watchdog reset after a crash, and retries (≤ 3 attempts, v13.6).
6. `F_WDT_LATCH` is now an alarm that refuses `ARM` (was a warning with
   no control effect): "Watchdog check failed. Thermostat calls stopped.
   Service needed." [suggested].

### 10.3b UX-visible changes in v13.4

1. **Last gasp** (superseded by v13.5 §10.3 item 1): 15 F cell; HA then ntfy, backlight off; ≥ 3.5 s of
   publish time at the worst corner (≈ 5 s typical). `F_HOLDUP_DEGRADED`
   now below 8.0 F.
2. **`F_SENSE_REF`** → E5 kind `sense_ref`: "Wiring sense fault.
   Thermostat calls stopped. Service needed." (v13.4.1, UX v10.6). Every
   terminal shows unknown.
3. **Ambiguous readings** no longer open the master at once: up to 2.3 s
   (`T_AMB`); no affirmative word meanwhile.
4. **Restarts:** every power-up and every planned restart includes one
   deliberate watchdog reset (≈ 2 s added to boot).
5. **N8 (v13.4.1):** `R_ADMISSION` carries `cause` ∈ {`boot`,
   `ac_return`, `check`, `release`} so the UI can word the wait.

### 10.3c UX-visible changes in v13.3

1. **N6:** `F_RC_SWAPPED` / E10 `rc_swapped` → **`F_UNEXPECTED_LIVE` /
   E10 `unexpected_live`**, scope `multiple` or `single_first`. Wiring-check
   R–C result `swapped` → `unexpected_live`. "R and C appear swapped" and
   `swap = certain` are gone; the text says "check the wiring with a
   meter". `single_first` releases itself when the wire reads off, with
   **no** A20 or `ext_energised` history (the release does not prove a
   cause).
2. **N7:** `power = lost` (0–1 s) is "Power interrupted": Y1 off, W1/G
   riding through, no new calls; then `shutdown` (all off). Never "off" in
   `lost`.
3. **E1–E3 kinds converge** on `src`: `stuck_on`, `unresolved`,
   `ext_energised`, `unrequested`, `not_responding`, `open`. v13.1's kinds
   `half_output` and `ambiguous` become `cause` values: `not_responding`
   `cause` ∈ {`no_output`, `half_output`, `ambiguous`}; `unresolved`
   `cause` ∈ {`backfeed`, `ambiguous`}.
4. **No affirmative word during blanking, checking, probing or proving**:
   intent words only ("call sent", "call stopping", "checking"); the
   previous word is **not** kept. This supersedes UX §8.5's keep-the-word
   rule (§10.2).
5. An `ambiguous` unrequested W1/Y1 opens the master at once (≤ 0.31 s);
   v13.1's "+ 2 s" is gone from every endpoint.
6. `master = admitting` (`R_ADMISSION`) now applies to **every** close
   while the Y1 gate is on (also after a check or a release), and always
   with a known short.
7. New installer fields `y1_load` (`contactor_qualified`, `electronic`,
   `unknown`) and `y1_restart_protection` (`verified`, `not_verified`);
   a stuck-on found at the proof carries `found_at` and `probe_read`.
8. `last_reset` gains `wdo_follow` and the log entry `wdt_latch_at_por`;
   planned restarts (OTA, user) take ≈ 2 s longer (a WDO reset).

### 10.3d UX-visible changes in v13.1

1. `out` takes the power v7.2 terminal states: `full`, `half_pos`,
   `half_neg`, `off`, `open`, `ambiguous`, `no_ac`, `unknown`,
   `not_present`, `bench` (`dead`, `not_live`, `live`, `between`,
   `settling` are gone; map in §2.3). Installer view: connected /
   not connected / powered / unknown; never "off" while AC is failing.
2. `src` `ambiguous` → `unresolved` (`F_BACKFEED`); E1–E3 kind
   `ambiguous` → `unresolved`. New E1–E3 kinds `half_output` ("W1/Y1/G
   output faulty") and `ambiguous` (`F_SENSE_AMBIG_x`). `F_STUCK_ON_x`
   carries a class; the text is the same for a half-wave.
3. New **E11** `F_STUCK_ON_UNKNOWN` ("An output is stuck on. All equipment
   is switched off. Service needed."); E10 kind for a terminal powered
   before any switching (renamed `unexpected_live` in v13.3, §10.3); A6 now
   carries `F_SUPPLY_LOW` ("24 V supply abnormal. Check the C wire.") at
   18.7 VAC.
4. `master` gains `probing`. **N4:** the start-up wait (≤ 5 min on the
   direct profile after a boot or power return, kept by the Q-M1 decision
   until bench T5/S2) is `master = admitting` with the timer reason
   `R_ADMISSION` and `remaining_s` on each waiting channel.
5. **N3:** A20 is "Heat wire powered from outside"; the HA entity is
   `binary_sensor.<name>_w1_external`.
6. Detection is faster: master open ≤ 0.25 s from onset (claim ≤ 1.0 s to
   release); an `ambiguous` reading adds up to 2 s.
7. Last gasp: up to 5 s, best effort; ntfy is skipped when the cell allows
   < 2 s. Backlight off.
8. Mercer Island cooling is not held by default (Q-M2).

### 10.4 UX-visible changes in v13

1. Terminal state is now two fields (§2.3), never merged: `out` (voltage
   evidence: `dead`, `open`, `not_live`, `live`, `between`, `settling`,
   `no_ac`, `unknown`, `not_present`, `bench`) and `src` (inferred source:
   `none`, `thermostat`, `unrequested`, `checking`, `stuck_on`,
   `external`, `ambiguous`, `not_responding`, `unknown`). Old→new map in
   §2.3. `off_no_ac` is gone: during a power interruption nothing is shown
   as off ("power interrupted").
2. `master` gains `admitting`, `proving`, `check{reason}` and
   `closed{heat_on_master}`; new `sense` (`qualified` / `unqualified`).
3. E1–E3 kind `ambiguous` ("Output may be stuck on; cannot tell"), handled
   as stuck on. Stuck-on faults survive restarts and power cuts; a Y1 stuck
   on keeps the thermostat from heating until the installer clears it (say
   so on the E2 screen).
4. `heat_on_master` ends at once on a veto (power, sensor, Y1 live,
   installer fault); in safe mode it continues only without a veto.
5. After a reset or power return, heat may wait up to 5 min on the direct
   profile (Q-M1); `R_MIN_OFF` causes now include the end of an outside
   feed and regained trust (`fault`).
6. The ≤ 2 s cut is "thermostat calls"; it never claims to stop the
   low-limit or an outside feed.

### 10.5 UX-visible changes in v12

1. Codes renumbered (map in §5.3). Retired: every frost-backstop alert
   (A62–A64), relay/latch/kick faults (E11, E17–E19, E24, E28), bench
   A70/A71, adapter codes. A severity column (alarm / warning / info,
   per UX v10 §4.14.3) is added; A13 is the only alarm-severity A-code.
2. **A20** = `LOW_LIMIT_CALLING` ("Low-limit calling for heat"; cooling
   held), W1 only: info, warning when the room is above 10 °C for
   10 min. Y1/G fed from outside are E2/E3 kind `ext_energised`.
3. E1–E3 kinds `stuck_on` ("Output stuck on"; fields `channel`, `fault`,
   `master_open`, `confirmed_off`, `heat_on_master`, `since`),
   `not_responding`, `open` ("W1/Y1/G not connected"), `ext_energised`.
   W1 stuck on with heat wanted shows "heating continues"; **G stuck on
   leaves heat and cooling available** (fan runs), so "all equipment
   switched off" (v7 wording) applies only to Y1, and to W1 when heat is
   not wanted. An unconfigured G reads "open" and is not an error.
4. E4 watchdog/ARM, E5 drive/sense, E6 24 V detector, E7 master switch
   (`stuck_open` / `stuck_closed`), E8 config, E9 safe mode, E10
   commissioning / wiring.
5. No frost-backstop line, states or HA entities anywhere. Frost floor
   5.0 °C / 41 °F fixed (provisional until TH3); range 41–53 °F unchanged.
6. HA `power` ∈ {`ok`, `low`, `lost`, `bench`} (§7.4 mapping, F8); device
   `power` ∈ {`ok`, `low`, `lost`, `shutdown`, `dc_injected`} with
   `lost_at`, `last_dip {at, duration_s}` (exact "off for N s" when the
   device stayed up), `dips_24h`. A4 `outage` ∈ {`exact`, `bounded`,
   `unknown`, `combined`}. `holdup` ∈ {`charging`, `ready`, `degraded`, `hot`,
   `fault`}; A7 kinds per v7 names. HA never shows "dark". In a dip only
   cooling stops; heat and fan ride through up to 1 s.
7. A60 → A13 (cold limit); A61 → A14 (`heat` / `cool`).
8. HA: "low-limit calling" binary sensor; low-limit, wiring-check,
   `last_reset`, `last_dip` diagnostics; `call_reason` loses `backstop`.
9. Terminal states for display: superseded by v13 `out`/`src` (§10.3
   item 1).
10. Wiring-check results per UX v10 §4.7.1 (§2.7), with which block
    finishing (`cannot_check` dropped: every terminal can be checked).
11. Low-limit: installer confirmation record (`confirmed`, date, installer,
    setting) and A21 "Low-limit not confirmed"; per-event low-limit record.
12. Hung device: the watchdog resets the MCU and the panel goes dark until a
    fresh frame is drawn (§1.3); `last_reset{reason}`; each power-up includes
    a ≈ 2 s watchdog self-test reset before "Starting up".
13. Guests (users): mode (fan-only included), setpoint, display and
    brightness. Admin: `fan` on/auto, temperature source (F5, F6).
14. Last gasp: backlight off, no "power lost" frame (Q-UX1); A4 to HA
    first, then ntfy. No backlight cap in any call state.
15. Y1 fed from outside: E2 `ext_energised` alarm; heat shows held
    ("Cooling equipment powered from outside"), fan available.
16. `last_reset` gains `safety_watchdog` (Details for A12); E4 kind
    `F_WDT_LATCH` is a warning ("Reset-cause record unreliable").
17. G live while a heat or cool call runs: E3 `unrequested` alarm ("Fan on
    without a request"); the call continues; refined after the call.
18. §8.12 closed in v12.4: F2 (`heat_on_master` state map, §2.3.1), F3
    (`last_reset` list), F4 (`R_CHECKING`), F7 (cooling starts on a live
    faulted G), F8 (HA `power`), F9 (re-arm table, §5.3), F11 (`R_MIN_OFF`
    `cause`), F12 (A20 title), F10 (A5 shown > 3 dips/24 h).
