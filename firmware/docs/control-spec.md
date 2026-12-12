# Firmware control spec: obligations from interface contract v0.8l

Status: **draft for review** (issue #5). Authority: `docs/interface-contract.md` **v0.8l, frozen**
at `hw/g2a-parts` @ `f62f5a9` (#3 7659333219), with `docs/parts-selection.md` at the same commit
for the rules the contract cites. Behaviour of record for the controller itself stays
`docs/control-spec.md` v13.8.1 (repo root); this file restates only what the contract adds or
changes for firmware. Where this file and the contract differ, the contract wins and the
difference is a bug here.

Every obligation below has one of three statuses, traced in `firmware/TRACEABILITY.md`
(section "Control-spec v0.8l"):

- **implemented + host-tested**: pure logic in `components/control_core`, with host tests and
  reverting mutants. Host tests run against a model; they say nothing about a board.
- **board port**: needs a pin, a peripheral or an IDF API. Stated here as an obligation on the
  board port (`main/`, not yet written beyond the stub). Not testable on the host.
- **Gate 2b / bench**: needs a measurement. Named by the contract's hold or bench ID.

Section references (§) are contract v0.8l sections unless marked otherwise.

## 1. Line and bus thresholds

| # | Obligation | Contract | Firmware | Status |
|---|---|---|---|---|
| 1.1 | Line frequency: 60 Hz only; 50 Hz unsupported | §11 "Line frequency" | `cc_cfg_t.mains_hz` still accepts 50 (host tests cover both). The board port sets 60; 50 Hz is not claimed | board port (config) |
| 1.2 | LOWPK retuned to **14.5 VAC rms-eq ± 3 %**; no PF, LOWPK or AC_FAIL at steady 17.5 VAC | §11 Low line; parts-selection L177 | `CC_V_AC_NO_AC` 14.5 V (was 16.0), also the §2.4 cross-check peak; `CC_V_AC_SENSE_LO` 13.5 V (LOWPK min 14.06 − E_VAC 0.53, rounded down). A steady 14.6 V or 15.79 V with AC_FAIL clear raises no fault and no loss | implemented + host-tested |
| 1.3 | V_LL **16.5 V, band 16.33–16.62 V**; reset default = shed | §11 Low line (operative, L4) | Hardware. Firmware never assumes "not shed" at boot (HU1, DU8) | hardware; bench P1 |
| 1.4 | "Above V_LL" = V_bus > **CC_V_BUS_ABOVE_LL = 16.62 + 0.23 = 16.85 V** (CH1 error E_VBUS 0.23 V) | §11a CH1 | `CC_V_BUS_ABOVE_LL` 16.85 V, used by the Q-FW-48 retry | implemented + host-tested (Q-FW-50) |
| 1.5 | CH1 read per FW-VBUS-BURST; valley = min over each 100 ms | §11a CH1; §11 Low-line charge inhibit | `cc_ll_step` takes one 100 ms valley; the burst read is the board port's | core: host-tested; burst: board port |

## 2. AC-loss sensing: PFB_OK and HU12

| # | Obligation | Contract | Firmware | Status |
|---|---|---|---|---|
| 2.1 | PFB_OK is a second loss source beside the AC cross-check; PFB_OK = 0 confirms a loss | §11c HU12 | `cc_status_t.pfb_ok`; `ac_loss` in `cc_core.c` (Q-FW-49) | implemented + host-tested |
| 2.2 | HU12 comparison: dead band 7.84–10.31 V pk on CH0 (V_AC_pk = 22 × V_CH0 + 1.475 V); windows 55/63 ms; suspended from AC return until AC_OK re-qualifies or 1666 ms; dwell > 100 ms; 10 ms poll; a gap > 15 ms is a missed poll; deadlines 1841 / t_q + 175 / t_ref + 183 ms; off-grid resume ≤ 1786 ms | §11c HU12; §11a CH0 | `cc_pfb.c` (rounds 5–8, approved) | implemented + host-tested; H-FW-HU12T bench |
| 2.3 | **The boot watchdog proof also treats PFB_OK = 0 as a loss.** Step 1 defers (no ARM_SET on the hold-up); the 10 s F_AC_SENSE bound runs on PFB_OK = 0 as it does on AC_FAIL; a deferral carried across a WDO resumes on it; PFB_OK = 0 at step 4 is an interruption (not a pass, not a fault) | §11 PF backup ("RUN_ON_AC = AC_OK ∧ PF_OK ∧ PFB_OK"); §11c HU12 | `cc_wdproof.c` `st_loss()`; step 4 `!st.pfb_ok`. There is no latched PFB witness (ACF_SEEN covers AC_FAIL only), so a PFB-only loss that ended before the step-4 read is not seen there; the core's HU12 path still sees it at run time | implemented + host-tested (this round) |
| 2.4 | **Board-port timing contract (H-FW-HU12T):** (1) every CH0 conversion carries its own `t_ch0_us` on the control clock, never earlier than the real conversion; an unstamped sample is never a return time; (2) each half-cycle reaches `cc_core_half` before the first 10 ms poll at or after its end; (3) `cc_core_tick10` runs every 10 ms with a fresh AC_FAIL/PFB_OK read at every poll, no caching or batching | §11c HU12; TRACEABILITY Q-FW-55 | Obligation on the S3/S31 ADC sampler and the 10 ms task. The host sweep resolves the resume fault at CH0 + 1785.964 ms against 1786 ms (36 µs margin) | board port; **H-FW-HU12T bench release blocker** |
| 2.5 | The sampler keeps emitting time-sliced half-cycles with `vac_ok` while AC is absent; otherwise BELOW is never formed and a PFB_OK stuck high is not caught (TRACEABILITY, Q-FW-47..49 disclosure 6 (a)) | §11c HU12 ("qualification runs continuously on CH0") | `cc_pfb` forms no expectation without halves (`test_r6_single_observation_then_dropout`: "the sampler stops: the expectation lapses") | board port |
| 2.6 | The ABOVE/BELOW runs (55/63 ms, `CC_PFB_ABOVE_RUN_MS` / `CC_PFB_BELOW_RUN_MS`) are HU12 values; they replace the round-5 30 ms / 63 ms windows (disclosure 6 (b), superseded). The CH0 band 7.84–10.31 V pk and the channel error are electronics' published values (disclosure 6 (d)). Disclosure 6 (c) (sim not end to end) is superseded: since round 6 the sim synthesises CH0 bursts through the real classifier | §11c HU12; §11a | `cc_pfb.h` | implemented + host-tested; bench P-PFB |
| 2.7 | PFB_OK input pin | §12a H-PFBIO | The HAL bit exists (`cc_status_t.pfb_ok`, read fresh at every 10 ms poll). HU12 puts PFB_OK on a GPIO through U101 (SN74LVC1G17, §11a); the pin is the H-PFBIO hold. **hw-firmware confirms the HAL bit** for H-PFBIO | board port; Gate 2b H-PFBIO |

## 3. Hold-up cell: HU1–HU14

Module `cc_holdup.{h,c}`, one `cc_hu_step` per 10 ms poll. The core takes two levels from it:
`cell_admit` (a new call may start) and `cell_keep` (existing outputs may stay). The core
enforces them (`cc_core.c`):
- `!cell_admit`: a new call is WAITING `R_NOT_READY`, and a heat_on_master start is blocked.
- `!cell_keep`: a protective stop of Y1, W1 and G. Not while `LOST` or `SHUTDOWN`: the AC-loss
  sequence owns the outputs there, and the open is taken at the return. The installer master
  outside heat_on_master is not a call output and is not opened by it.

| ID | Obligation (contract wording, shortened) | Implementation | Status |
|---|---|---|---|
| HU1 | Boot: NOT_READY; CHG_INH inhibited until firmware; no output before READY and ARM | `cc_hu_init`: NOT_READY, CHG_INH set, cause RESET | host-tested |
| HU2 | CH10 valid only after MODE = 0 for ≥ 100 ms | `mode0_since`; a failed status read restarts the settle | host-tested |
| HU3 | CHG_INH ≥ 400 ms, then 3 samples ≥ 2.420 V plus a valid HU5 → READY; an open cell reads ≤ 1.04 V → NOT_READY | admission phase; a lower sample ends the attempt, the next starts `CC_HU_RETRY_MS` later | host-tested |
| HU4 | Running sample < 2.338 V → NOT_READY, existing outputs open | `CC_HU_RUN_FLOOR_V`; cause `CC_HU_OPEN_FLOOR` | host-tested |
| HU5 | Cross-check: Q_CELL closed, MODE = 0 ≥ 100 ms, CH10 and CH2 ≤ 1 ms apart, \|Δ\| ≤ 60 mV, one retry within ≤ 1 s; expiry (a) MODE = 1, (b) 600 s, (c) failed refresh, (d) reset | Firmware choices: Q_CELL closed and LL_SHED clear for 100 ms before a pair (`CC_HU_XC_SETTLE_MS`); the retry ≥ 100 ms after the failed attempt. Validity read as "until MODE = 1 or 600 s" (**Q-FW-57**) | host-tested |
| HU6 | Range-INVALID (outside 0–2.63 V), or no valid sample for > 10 s with MODE = 0 → NOT_READY, outputs open; MODE-invalid keeps state | A failed status read counts as "not MODE = 1" for staleness (fail-safe) | host-tested |
| HU7 | A second MODE = 1 episode before a valid sample opens outputs at its start | `episode_seen` / `valid_since_ep` | host-tested |
| HU8 | Refresh within 10 s after MODE returns to 0; failures handled by HU13 | the HU13 deadline | host-tested |
| HU9 | Degraded-awake: CHG_INH held, no new call admitted | `degraded` input → `admit` false | host-tested |
| HU10 | HU3 availability sample every ≤ 10 s while READY | The dwell starts 9.0 s after the previous sample (lands ≤ 9.4 s). Read as one availability sample per period; a MODE episode or a refresh can push one sample past 10 s (disclosed) | host-tested |
| HU11 | Low-line CHG_INH: enter < 17.0 V valley for 1 s, exit > 17.4 V for 10 s; released while NOT_READY except degraded-awake | `cc_ll_step` (100 ms valleys; an invalid valley ends both runs) | host-tested |
| HU12 | see §2 | `cc_pfb` | host-tested; bench |
| HU13 | Deadline origin = the first HU5 expiry since the last valid cross-check; no valid check by origin + 10 s → outputs open, NOT_READY; cases (a)–(f) | Case (e) also covers LL_SHED holding Q_CELL open (**Q-FW-59**) | host-tested |
| HU14 | Causes XC_EXPIRED / XC_FAIL / XC_BLOCKED_INH / RESET to HA, installer-visible; automatic recovery; cleared on READY | `cc_hu_out_t.cause`; RESET is reported at every boot until READY. HA publishing is the board port's | core: host-tested; HA: board port |
| — | Cell ready / NOT_READY thresholds 2.420 / 2.338 V | `CC_HU_READY_V`, `CC_HU_RUN_FLOOR_V` | host-tested; bench P-VCELL1/2, P-CHGINH |

The brief's "HU8: outputs open if the cell cross-check doesn't refresh within 10 s; reported to
HA; auto-recovery" is HU8, HU13 and HU14 together.

## 4. Degraded UI: DU1–DU10, FW-L5-RADIO, FW-TX1

Module `cc_dui.{h,c}`.

| ID | Obligation | Implementation | Status |
|---|---|---|---|
| DU1 | Session: screen awake and CH13 V_STORE ≤ V_RES **1.06 V** (measured); one level per session; ends when the screen sleeps; backlight fixed at **45 cd/m² (11.8 mA, BL_DEG_MA)**; no blanking on urgent TX; alerts and HA reports never deferred | `cc_dsess_step`; `CC_V_RES`, `CC_BL_DEG_MA`. An invalid CH13 reading does not start a session. The backlight drive, no-blanking and "never deferred" are the board port's | core: host-tested; drive: board port; bench P-QB4 |
| DU2 | CHG_INH and **UI_CHG_INH** held for the session; no new call admitted | `cc_hu_in_t.degraded` → no admission. UI_CHG_INH is a pin (U100 into BQ25173 /CE, pulled up = inhibited at reset); the board port asserts it for the whole session | core: host-tested; pin: board port, H-L5b |
| DU3 | **FW-L5-RADIO**: in every sliding 200 ms window ≤ 10 ms radio-active, ≤ 2 blocks, starts ≥ 50 ms apart, each ≤ 5 ms except one single PPDU ≤ 6 ms (interim, H-L5c); TX, RX, scan and beacon listen all count; no BLE/802.15.4 RX or scan overlapping urgent TX; 2 × 6 ms never legal | `cc_rw_check` / `cc_rw_commit`: an admission check before each block against the committed history | core: host-tested; enforcement in the radio stack: board port, H-L5a/H-L5c |
| DU3 | "No continuous RX: Wi-Fi in modem-sleep power save (never PS_NONE); no BLE or 802.15.4 scan or RX outside a block" (parts-selection, FW-L5-RADIO; degraded session) | Obligation: in a degraded session Wi-Fi runs in modem sleep (`WIFI_PS_MIN_MODEM` or `WIFI_PS_MAX_MODEM`, never `WIFI_PS_NONE`) with a listen interval / DTIM that fits DU3; BLE and 802.15.4 scan/RX only inside admitted blocks | board port; H-L5a |
| DU4 | Urgent-TX caps: **Wi-Fi 17 dBm, HT20 only, 802.11b off; 802.15.4 17 dBm; BLE 16 dBm**; 16 dBm on all radios if an IDF API is missing | Obligation: `esp_wifi_set_max_tx_power`, `esp_wifi_config_11b_rate`, `esp_wifi_set_bandwidth` (HT20), and the BLE and 802.15.4 TX-power setters; fallback 16 dBm everywhere | board port; H-L5a; bench P-QB4 |
| DU5 | Wake (FW-L5-WAKE): VBR_OK valid only from a completed 10 ms 165 poll ≤ 20 ms old with no read error since the branch enable. Store < BUF_LOW 1.10 V: (1) BL_EN and radio at the first poll at or after 100 ms reading VBR_OK = 1 (service 100–110 ms); (2) **radio-release timer 110 ms, cap 150 ms**; **BL_EN only on a fresh (≤ 20 ms) valid VBR_OK = 1**; (3) at 150 ms UI_BR_NOT_READY to HA, self-clearing. Store ≥ BUF_LOW: the 100 ms quiet window alone | `cc_wake_begin` / `_poll` / `_eval`. An invalid CH13 reading counts as below BUF_LOW. The board port arms a timer 110 ms after the branch enable (the radio release does not wait for a poll) | core: host-tested; timer and pins: board port; H-L5b |
| DU6/DU7 | Reserve 0.779 J; zero store, no shed | hardware sizing | bench P-QB4 |
| DU8 | Re-arm (FW-L5-REARM): a BL_EN low pulse ≤ 20 µs after LL_OK has been high 100 ms, within 150 ms; EN gap ≤ 1 ms | `cc_rearm_step` (one pulse per poll while LL_SHED stays set). **LL_OK is not MCU-readable (Q-FW-56)**: the module takes an `ll_ok` level the board port cannot yet supply | core: host-tested; source: **Q-FW-56**; pulse: board port, H-L5b |
| DU9 | FW-L5-REP: after a shed, one 5 ms block per 400 ms for the rest of the session, logged | `cc_rw_check(after_shed)`; the log is the board port's | host-tested |
| DU10 | Set point 1.30 W, contingency 1.232 W | hardware (TPS2553 RILIM) | bench |
| FW-TX1 | TX airtime ≤ 5 % in every 200 ms window, in every mode | `cc_rw_check` `CC_RW_TX_DUTY` (also outside a session) | host-tested; #6-1 |
| FW-TX1 | **U90 enable not within ±5 ms of TX** | `cc_rw_u90_check` (may U90 be enabled now) and `cc_rw_u90_commit`; `cc_rw_check` refuses TX within 5 ms of the recorded enable (`CC_RW_U90`). A gap of exactly 5 ms is allowed | host-tested (this round); the board port calls it |

## 5. Line cap

| # | Obligation | Contract | Firmware | Status |
|---|---|---|---|---|
| 5.1 | ≤ **3.25 VA** true RMS in every sliding **200 ms** window from 1 s after power-up and after AC return; first second ≤ **16 VA** (in-scope single fault 5.1 VA / **17 VA**) | §11 Line cap (L1–L3) | Not a firmware control loop. The cap is met by the hardware throttle (VBUCK, TPS2553) together with FW-TX1, DU3 and DU5. Firmware adds no load outside the model: the backlight and the radio follow §4 | hardware; bench P-CAP3/P-CAP4 |
| 5.2 | Self-heating budget (S31 RGB stream ≈ 0.08 W) | §11 | Q-S31-3 (RGB scan-out stop at AC_FAIL) remains a board-port item | board port |

## 6. R_S protection self-test (H-RS-ST)

Contract §12a H-RS-ST: "power-on and periodic (period ≤ 24 h) test of the replica detector and
the crowbar gate path up to the gate drive, **without firing into the line**; on failure the
outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL)".

- **Core (`cc_rsst.{h,c}`, host-tested).**
  - Due at power-on, then 23 h after the last pass (firmware choice: 1 h of retry margin), and
    60 s after a run that could not complete.
  - `cc_rsst_ok` is false until the first pass, false after a failure, and false once 24 h
    have passed since the last pass. An overdue test never extends the exposure.
  - A failure latches RS_SELFTEST_FAIL with no automatic retest; an installer clear re-arms
    the power-on test (**Q-FW-58**).
- **Board port.** Runs the injection and the gate-drive read-back (the test hardware is still
  the H-RS-ST hold) and never fires into the line. Reports PASS, FAIL or ABORTED. ANDs
  `cc_rsst_ok` into both `cell_admit` and `cell_keep`. Publishes RS_SELFTEST_FAIL to HA. The
  skeleton `main.c` never runs the test, so it never allows an output.
- **Gate 2b.** H-RS-ST (coverage, failure modes of the test-block element, exposure).

## 7. Occupancy (PIR)

Panasonic **EKMB1207112**: digital output, 2 µA, always on, room occupancy (parts-selection
L344). Obligation: the board port reads the PIR output as a digital input (debounced in the
board port) and publishes occupancy to HA. Occupancy is advisory: it never admits, holds or
stops a call and is not a control-core input. Pin order and assignment are electronics' (not
verified in v0.8l). Status: board port.

## 8. Persistence: RTC latch-pending word

Q-FW-53 (TRACEABILITY "Round 8"): `CC_RTC_LATCH_SET` is written to RTC memory before the flash
write of an installer-only latch and cleared only after a separate read-back confirms it. A set
or corrupt word at boot means installer-only. Three consecutive latch-write failures raise
the storage fault (FAULT 64, `cc_core_latch_storage_fault()`) to HA. The disclosed window (the flash write fails, then power is lost before a retry)
is unchanged.

Obligation on the board port: `rtc_word_read` returns "not retained" on power-on, brownout and
unknown resets. The stub does this with `RTC_NOINIT_ATTR` and compiles for both esp32s3 and
esp32s31. Retention across WDT, panic and software resets on S31 silicon is a bench item.
Status: implemented + host-tested; S31 RTC retention: bench.

## 9. Targets and toolchain

CI builds the skeleton for **esp32s3** and **esp32s31** in `espressif/idf:v6.1.1`, pinned by
digest. v6.1.1 is the first release where esp32s31 is a supported target, not a preview. Host
tests stay on the v6.1 image. Both binaries are the stub image: no board port, no outputs.
Which IDF version the S31 board port pins (v6.1.x or v6.2) is a Gate 2b decision.

## 10. Open questions raised by this document

| # | Quote (contract v0.8l) | Problem | Firmware's current choice |
|---|---|---|---|
| Q-FW-56 | DU8: "SHED cleared by a BL_EN low pulse ≤ 20 µs after LL_OK has been high 100 ms, within 150 ms". §12: "Status bits (165 byte 1): bit 0 WDT_RST, bit 1 ACF_SEEN, bit 2 BODY_OK, bit 3 LL_SHED, bit 4 MODE, bit 5 RECOVERY_BTN (only when H-PFBIO closes; spare until then), bit 6 VBR_OK (v0.9c, DU5), bit 7 spare". LL_OK appears only at test point FX-LL | Firmware cannot observe LL_OK, so it cannot time the pulse from it | `cc_rearm_step` takes an `ll_ok` level; not wired. Options: electronics routes LL_OK to 165 bit 7 (spare), or the rule is restated on CH1 (V_bus > `CC_V_BUS_ABOVE_LL` 16.85 V for 100 ms as the LL_OK proxy) |
| Q-FW-57 | HU5: "Acquisition: Q_CELL closed (CHG_INH released) …" and "Valid while Q_CELL stays open with no MODE = 1" | Read literally, a cross-check stops being valid when Q_CELL closes again (for example when HU11 releases CHG_INH). The 600 s age expiry would then be unreachable in normal charging | Valid until MODE = 1, 600 s, a failed refresh or a reset (expiry cases (a)–(d)); Q_CELL closing does not expire it |
| Q-FW-58 | H-RS-ST: "on failure the outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL)" | No recovery rule (latched or retest), and no rule for an overdue test | Latched, installer clear only; overdue (no pass for 24 h) opens outputs until a pass |
| Q-FW-59 | HU13 (e): "CHG_INH held (degraded-awake or HU11 low-line) blocks the refresh → outputs open at origin + 10 s, XC_BLOCKED_INH" | A hardware SHED (LL_SHED) also holds Q_CELL open and blocks the refresh, but is not named | Treated as case (e), cause XC_BLOCKED_INH |
