# Firmware control spec: obligations from interface contract v0.8m-r2

Status: **draft for review** (issue #5). Authority: `docs/interface-contract.md` **v0.8m-r2**
at `hw/g2a-parts` @ `791a50a` (#3 7665836564): v0.8m @ `7602bb0` (ruling #3 Q-CR1: CR-1 and CR-2
against frozen v0.8l @ `f62f5a9`, #3 7659333219; wording and firmware constants only, no
electrical change) plus r1 @ `a51c386`, the DU8 retry limit (#3 7665751699 / 7665789115), plus r2,
the DU8 T_BL_MAX deadline. `docs/parts-selection.md` at the
same commit for the rules the contract cites. The later commit r3 `a171309` on `hw/g2a-parts` is
**not** in a brief and is not implemented; see §10.1. Behaviour of record for the controller itself stays
`docs/control-spec.md` v13.8.1 (repo root); this file restates only what the contract adds or
changes for firmware. Where this file and the contract differ, the contract wins and the
difference is a bug here.

Every obligation below has one of three statuses, traced in `firmware/TRACEABILITY.md`
(sections "Control-spec v0.8l" and "Contract v0.8m"):

- **implemented + host-tested**: pure logic in `components/control_core`, with host tests and
  reverting mutants. Host tests run against a model; they say nothing about a board.
- **board port**: needs a pin, a peripheral or an IDF API. Stated here as an obligation on the
  board port (`main/`, not yet written beyond the stub). Not testable on the host.
- **Gate 2b / bench**: needs a measurement. Named by the contract's hold or bench ID.

Section references (§) are contract v0.8m sections unless marked otherwise (v0.8m keeps the
v0.8l section numbering).

## 1. Line and bus thresholds

| # | Obligation | Contract | Firmware | Status |
|---|---|---|---|---|
| 1.1 | Line frequency: 60 Hz only; 50 Hz unsupported | §11 "Line frequency" | **A 50 Hz setting is rejected** (lead ruling, #5 7665626318). `cc_core_set_cfg` refuses any `mains_hz` other than `CC_MAINS_HZ` (60), keeps the configuration in force and logs CONFIG_REJECTED 128; `cc_core_init` forces 60 and logs the same rejection. The 50 Hz arithmetic left inside `cc_sense`, `cc_pfb` and `cc_t_*` is unreachable through the configuration (a low-level render test still sweeps it) | implemented + host-tested (`test_r9_50hz_rejected`, `test_r2_f10_staged_hz_exact_step`) |
| 1.2 | LOWPK retuned to **14.5 VAC rms-eq ± 3 %**; no PF, LOWPK or AC_FAIL at steady 17.5 VAC | §11 Low line; parts-selection L177 | `CC_V_AC_NO_AC` 14.5 V (was 16.0), also the §2.4 cross-check peak; `CC_V_AC_SENSE_LO` 13.5 V (LOWPK min 14.06 − E_VAC 0.53, rounded down). A steady 14.6 V or 15.79 V with AC_FAIL clear raises no fault and no loss | implemented + host-tested |
| 1.3 | V_LL **16.5 V, band 16.33–16.62 V**; reset default = shed | §11 Low line (operative, L4) | Hardware. Firmware never assumes "not shed" at boot (HU1, DU8) | hardware; bench P1 |
| 1.4 | "Above V_LL" = V_bus > **CC_V_BUS_ABOVE_LL = 16.62 + 0.23 = 16.85 V** (CH1 error E_VBUS 0.23 V) | §11a CH1 | `CC_V_BUS_ABOVE_LL` 16.85 V, used by the Q-FW-48 retry. **Not** the DU8 re-arm threshold: v0.8m CR-1 found 16.85 V does not imply LL_OK (−10.9 mV against the U78 rising max); DU8 uses `CC_V_BUS_REARM` **16.90 V** (+38.9 mV, §11a) | implemented + host-tested (Q-FW-50; `test_du8_threshold_strict`) |
| 1.5 | **FW-VBUS-BURST** (§11a CH1): "in each 100 ms valley window, CH1 is read as a same-channel burst (ADS7953 manual mode, first 2 frames discarded, so no kick-back from another channel) at ≤ 20 µs spacing for ≥ 20 ms. A longer spacing dt adds 1.14 V/ms × dt to E_VBUS." The valley is the minimum of the burst. A sag shorter than the 80 ms between bursts can be missed; the hardware SHED covers it | §11a CH1; §11 Low-line charge inhibit | `cc_ll_step` (HU11) and `cc_rearm_step` (DU8) each take one valley per 100 ms with a validity flag. Board-port obligations: manual mode on CH1 only for the burst; discard the first two frames; ≤ 20 µs between conversions for ≥ 20 ms; report the minimum; mark the valley invalid if the burst was short, the spacing exceeded 20 µs or any frame failed (an invalid valley ends both HU11 runs and the DU8 run). The ≤ 0.23 V E_VBUS behind 16.85 V holds only with this acquisition | core: host-tested; acquisition: board port; bench P-CHGINH (c) |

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
| HU3 | CHG_INH ≥ 400 ms, then 3 samples ≥ 2.420 V plus a valid HU5 → READY; an open cell reads ≤ 1.04 V → NOT_READY | admission phase; a lower sample ends the attempt, the next starts `CC_HU_RETRY_MS` later. Round 9 #3: READY, `keep` and the HU14 fault clear need a **current** HU5 check at the promotion itself, and the three samples must be consecutive valid polls: a failed status read, a scan error or a MODE-invalid poll between them restarts the count | host-tested (`test_r9_3_*`) |
| HU4 | Running sample < 2.338 V → NOT_READY, existing outputs open | `CC_HU_RUN_FLOOR_V`; cause `CC_HU_OPEN_FLOOR` | host-tested |
| HU5 | Cross-check: Q_CELL closed, MODE = 0 ≥ 100 ms, CH10 and CH2 ≤ 1 ms apart, \|Δ\| ≤ 60 mV, one retry within ≤ 1 s; expiry (a) MODE = 1, (b) 600 s, (c) failed refresh, (d) reset | Firmware choices: Q_CELL closed and LL_SHED clear for 100 ms before a pair (`CC_HU_XC_SETTLE_MS`); the retry ≥ 100 ms after the failed attempt. Validity read as "until MODE = 1 or 600 s" (**Q-FW-57**) | host-tested |
| HU6 | Range-INVALID (outside 0–2.63 V), or no valid sample for > 10 s with MODE = 0 → NOT_READY, outputs open; MODE-invalid keeps state; **existing calls are re-decided at the first valid sample, ≤ 0.3 s after MODE returns to 0** | A failed status read counts as "not MODE = 1" for staleness (fail-safe). The first valid sample is the first poll ≥ 100 ms (HU2) after the first read of MODE = 0, so the re-decision lands ≤ 110 ms after that read in the core. The 0.3 s budget for the rest (the 165 read latency, the CH10 conversion, the event step of §3.1) is the board port's: it must scan CH10 at every 10 ms poll while MODE = 0 | core: host-tested (`test_hu2_mode_invalid_100ms`); 0.3 s end to end: board port, bench |
| HU7 | A second MODE = 1 episode before a valid sample opens outputs **at its start**. HOLD_TRIP is charged by MODE (AC_FAIL, PF-only or PFB loss alike), accumulates across episodes and clears ARM at 1.30–1.60 s | `episode_seen` / `valid_since_ep`; the open is dispatched at the poll that sees the episode (§3.1). The F_HOLD_TIMER plausibility check (`hold_timer_poll`) charges the same MODE clock; see §3.2 | host-tested; trip time: bench (hold timer 1.30–1.60 s) |
| HU8 | Refresh within 10 s after MODE returns to 0; failures handled by HU13 | the HU13 deadline | host-tested |
| HU9 | Degraded-awake: CHG_INH held, no new call admitted | `degraded` input → `admit` false | host-tested |
| HU10 | HU3 availability sample every ≤ 10 s while READY | The dwell starts 9.0 s after the previous sample (lands ≤ 9.4 s). Read as one availability sample per period; a MODE episode or a refresh can push one sample past 10 s (disclosed) | host-tested |
| HU11 | Low-line CHG_INH: enter < 17.0 V valley for 1 s, exit > 17.4 V for 10 s; released while NOT_READY except degraded-awake | `cc_ll_step` (100 ms valleys; an invalid valley ends both runs) | host-tested |
| HU12 | see §2 | `cc_pfb` | host-tested; bench |
| HU13 | Deadline origin = the first HU5 expiry since the last valid cross-check; no valid check by origin + 10 s → outputs open, NOT_READY; cases (a)–(f); (d) a failed refresh opens outputs at once (XC_FAIL) | Case (e) also covers LL_SHED holding Q_CELL open (**Q-FW-59**, ruled). The deadline and XC_FAIL opens are dispatched at the poll (§3.1) | host-tested |
| HU14 | Causes XC_EXPIRED / XC_FAIL / XC_BLOCKED_INH / RESET to HA, installer-visible; automatic recovery; cleared on READY | `cc_hu_out_t.cause`; RESET is reported at every boot until READY. HA publishing is the board port's | core: host-tested; HA: board port |
| — | Cell ready / NOT_READY thresholds 2.420 / 2.338 V | `CC_HU_READY_V`, `CC_HU_RUN_FLOOR_V` | host-tested; bench P-VCELL1/2, P-CHGINH |

The brief's "HU8: outputs open if the cell cross-check doesn't refresh within 10 s; reported to
HA; auto-recovery" is HU8, HU13 and HU14 together.

### 3.1 Event dispatch: which opens cannot wait for the 100 ms step

`cc_hu_step` runs at every 10 ms poll; `cc_core_step` runs every 100 ms. An output open that
the contract times from an event must not wait up to 100 ms for the periodic step. **Board-port
obligation:** at the poll where `cc_hu_out_t.keep` or `.admit` falls (or `cc_rsst_ok` falls),
run one extra `cc_core_step` at once with the current inputs and no new sense frame (an *event
step*). The periodic grid continues unchanged. Events that need it:

| Event | Contract | Effect |
|---|---|---|
| Second MODE = 1 episode before a valid sample | HU7 "at its start" | outputs open |
| HU13 deadline (origin + 10 s) | HU13 | outputs open, NOT_READY |
| Failed refresh (two attempts) | HU13 (d) "at once" | outputs open, XC_FAIL |
| Running sample below 2.338 V; range-INVALID; stale > 10 s | HU4, HU6 | outputs open |
| Re-decision at the first valid sample after MODE | HU6 (≤ 0.3 s) | outputs open if the sample fails |
| Degraded-awake starts; HU5 expiry with no admission | HU9, DU2 | no new call (admit) |
| R_S self-test FAIL | H-RS-ST | outputs stay open |

Not dispatched: in `lost` and `shutdown` the AC-loss sequence owns the outputs (the accepted
LOST deferral, §3 above): the open is taken at the return. Host evidence: an event step 30 ms
into a cycle opens Y1 and G, and a heat_on_master close, in that step; the periodic step
afterwards keeps them open (`test_r9_6_event_step_opens_mid_cycle`, `test_r9_6_event_step_opens_hom`).
The skeleton `main.c` shows the pattern (`control_step`). Whether the board port meets the
contract latency end to end is bench evidence.

### 3.2 F_HOLD_TIMER plausibility (round 9 #4)

The hardware HOLD_TRIP integrator is charged by MODE = 1, whatever the cause (§11, HU7), and
bleeds with MODE = 0. The core infers MODE from the 10 ms status reads and keeps an **upper
bound** of the charge (`hold_timer_poll`): a poll interval with MODE = 1 at either end, or a
gap > `CC_HOLD_OBS_GAP_MS` (15 ms), or a failed read, is charged in full; only an interval with
MODE = 0 read at both ends is uncharged. A trip (HOLD_TRIP = 1) seen while the bound is below
1.30 s is called early (F_HOLD_TIMER), never otherwise. A PF-only or mixed trip is legitimate
(`test_r9_4_pf_only_trip_no_latch`, `test_r9_4_mixed_episodes_trip_no_latch`); a trip with a bound
under 1.30 s is caught (`test_r9_4_premature_trip_latches`); unread time and the boot-to-first-poll
interval are charged (`test_r9_4_unread_mode_time_charged`, `test_r9_4_boot_to_first_poll_charged`,
`test_r9_4_poll_level_charge`); a warm session never accuses (`test_r9_4_warm_session_never_accuses`).

Observation limits (disclosed, minor item for the control-spec brief):
- A MODE pulse that starts and ends inside one ≤ 15 ms interval with MODE = 0 read at both
  ends is invisible; the bound can then be low by up to that pulse. Each such interval is at
  most 15 ms.
- The bound is never reduced for bleed, because the contract states no discharge law. So the
  check is sound (never accuses a correct timer) but weak after a long history.
- It is armed only in a **cold session** (`cc_core_set_hold_diag(true)`: ESP power-on and
  WDT_RST = 0), because time before the first poll is unobserved. The boot proof's WDO makes
  most sessions warm, so in practice the diagnostic is mostly disarmed. The trip time itself is
  a bench item (hold timer 1.30–1.60 s).

## 4. Degraded UI: DU1–DU10, FW-L5-RADIO, FW-TX1

Module `cc_dui.{h,c}`.

| ID | Obligation | Implementation | Status |
|---|---|---|---|
| DU1 | Session: screen awake and CH13 V_STORE ≤ V_RES **1.06 V** (measured); one level per session; ends when the screen sleeps; backlight fixed at **45 cd/m² (11.8 mA, BL_DEG_MA)**; no blanking on urgent TX; alerts and HA reports never deferred | `cc_dsess_step`; `CC_V_RES`, `CC_BL_DEG_MA`. An invalid CH13 reading does not start a session. The backlight drive, no-blanking and "never deferred" are the board port's | core: host-tested; drive: board port; bench P-QB4 |
| DU2 | CHG_INH and **UI_CHG_INH** held for the session; no new call admitted; existing calls follow HU4–HU8; **"Q-W8 extends by the awake time"** | `cc_hu_in_t.degraded` → no admission. UI_CHG_INH is a pin (U100 into BQ25173 /CE, pulled up = inhibited at reset); the board port asserts it for the whole session. Q-W8 (0 V cell to READY ≤ 30 min, ≈ 20.3 min at 17.5 VAC per parts-selection) is a recovery-time budget: any time spent in a degraded session (no cell charge) is added to it, so a recovery test must subtract the awake time before comparing with 30 min. Firmware has no Q-W8 timer; HU13 and HU14 run unchanged during the session | core: host-tested; pin: board port, H-L5b; Q-W8 time: bench |
| DU3 | **FW-L5-RADIO**: in every sliding 200 ms window ≤ 10 ms radio-active, ≤ 2 blocks, starts ≥ 50 ms apart, each ≤ 5 ms except one single PPDU ≤ 6 ms (interim, H-L5c); TX, RX, scan and beacon listen all count; no BLE/802.15.4 RX or scan overlapping urgent TX | `cc_rw_check` / `cc_rw_commit`: an admission check before each block against the committed history | core: host-tested; enforcement in the radio stack: board port, H-L5a/H-L5c |
| DU3 / P-QB4 | **Legal versus stress cases.** The legal set the firmware may produce is 1 × 5, 2 × 5, 1 × 6, 6 + 4 and 4 + 6 ms at 50 or 95 ms spacing. **2 × 6 ms is a stress case only, never a legal P-QB4 case**: the bench may inject it to measure margin, but `cc_rw_check` refuses the second 6 ms block and a firmware build that can emit it fails | `test_dui` (the legal set admitted; 2 × 6 refused) | core: host-tested; bench P-QB4 (legal set as acceptance, stress as margin only) |
| DU3 | "No continuous RX: Wi-Fi in modem-sleep power save (never PS_NONE); no BLE or 802.15.4 scan or RX outside a block" (parts-selection, FW-L5-RADIO; degraded session) | Obligation: in a degraded session Wi-Fi runs in modem sleep (`WIFI_PS_MIN_MODEM` or `WIFI_PS_MAX_MODEM`, never `WIFI_PS_NONE`) with a listen interval / DTIM that fits DU3; BLE and 802.15.4 scan/RX only inside admitted blocks | board port; H-L5a |
| DU4 | Urgent-TX caps: **Wi-Fi 17 dBm, HT20 only, 802.11b off; 802.15.4 17 dBm; BLE 16 dBm**; 16 dBm on all radios if an IDF API is missing | Obligation: `esp_wifi_set_max_tx_power`, `esp_wifi_config_11b_rate`, `esp_wifi_set_bandwidth` (HT20), and the BLE and 802.15.4 TX-power setters; fallback 16 dBm everywhere | board port; H-L5a; bench P-QB4 |
| DU5 | Wake (FW-L5-WAKE): VBR_OK valid only from a completed 10 ms 165 poll ≤ 20 ms old with no read error since the branch enable. Store < BUF_LOW 1.10 V: (1) BL_EN and radio at the first poll at or after 100 ms reading VBR_OK = 1 (service 100–110 ms); (2) **radio-release timer 110 ms, cap 150 ms**; **BL_EN only on a fresh (≤ 20 ms) valid VBR_OK = 1**; (3) at 150 ms UI_BR_NOT_READY to HA, self-clearing. Store ≥ BUF_LOW: the 100 ms quiet window alone | `cc_wake_begin` / `_poll` / `_eval`. An invalid CH13 reading counts as below BUF_LOW. The board port arms a timer 110 ms after the branch enable (the radio release does not wait for a poll) | core: host-tested; timer and pins: board port; H-L5b |
| DU6/DU7 | Reserve 0.779 J above 1.02 V, held back only after a DU1 crossing: **17 clean-recovery sheds at the 373 ms DU8 bound; "7 worst-case sheds at the DU8 T_BL_MAX deadline (≤ 831 ms, 0.1004 J)"** (v0.8m-r2; 9 at the r1 713 ms figure and 22 at the replaced 293 ms); zero store, no shed | hardware sizing. Firmware's DU8 timing must stay inside 373 ms (clean) per shed, and the backlight load inside 831 ms in the worst case (detection ≤ 15 ms + T_BL_MAX 800 + final read-back ≤ 15 + BL_EN low ≤ 1) for these figures to hold; `CC_REARM_N_R` = 1 and `CC_T_BL_MAX_MS` = 800 (§4 DU8) | bench P-QB4 (10 forced sheds) |
| DU8 | Re-arm (FW-L5-REARM), **contract v0.8m CR-1**: "SHED cleared by a BL_EN low pulse ≤ 20 µs once the CH1 V_bus reading (every FW-VBUS-BURST sample) has stayed above **CC_V_BUS_REARM = 16.90 V** continuously for 100 ms (any sample at or below restarts the 100 ms), within 150 ms; LL_SHED (74HC165 byte 1 bit 3) is read at the next poll and, if still 1 …, the 100 ms qualification restarts (a **retry** …) … **Clean recovery** …: ≤ 373 ms per shed (LL_OK low ≤ 43 ms [E] + first CH1 burst ≤ 80 ms + 100 + 150 …). **v0.8m-r1 Retries:** … **N_R = 1** retry with the backlight on, so a shed with its retry is ≤ 713 ms … If the read-back after the retry still shows SHED = 1 (persistent shed): BL_EN low (boost off, no store load), UI_SHED_PERSIST to HA, the screen sleeps (session ends); attempts continue at most once per 1 s as a ≤ 20 µs BL_EN high pulse plus read-back, and BL_EN is raised only after a read-back of SHED = 0. The read-back is never skipped" … **v0.8m-r2:** "T_BL_MAX = 800 ms from shed detection (the first poll reading LL_SHED = 1), not extended by qualification restarts … or by the retry; at the deadline, unless a read-back has already shown SHED = 0, no new pulse is issued, a pending read-back is awaited (one poll), then BL_EN low and the persistent path (whichever of the failed retry and the deadline comes first). Worst store load per shed ≤ 831 ms (detection ≤ 15 ms poll-gap limit + 800 + final read-back ≤ 15 ms + BL_EN low ≤ 1 ms [E]), 0.1004 J" | `cc_rearm_step(now, v_new, v_valid, v_min, st_ok, shed)` at every 10 ms poll; `v_new` marks a CH1 valley (FW-VBUS-BURST, §1.5) that arrived since the previous poll. **Qualification:** a run of valid samples strictly above 16.90 V; an invalid sample or one at or below 16.90 V restarts it. The 100 ms is **bracketed by samples** (a sample at least 100 ms after the run's first one), so polls with no new sample never complete it. Samples more than **`CC_REARM_SAMPLE_GAP_MS` = 115 ms** apart (one 100 ms burst window + the Q-FW-54 15 ms allowance; firmware's choice, the contract does not bound it) break continuity, checked at every poll. **Pulse:** with LL_SHED read set and the run qualified, one pulse; **read-back** at the next poll: LL_SHED = 0 ends it; LL_SHED = 1 **or a failed 165 read** restarts the 100 ms qualification from that poll (`retries`; SHED is never taken as clear without a valid read showing 0). **150 ms:** measured from the end of the 100 ms qualification, as the 373 ms sum adds 100 + 150 in sequence; a pulse later than run start + 250 ms (LL_SHED unreadable, a late poll) is still issued, since SHED otherwise stays set, and counted in `late` for the HA log; exactly 250 ms is in window. **Retry limit (r1):** `CC_REARM_N_R` = 1 per shed. A read-back still 1 (or unread) after the first pulse is the retry; after the retry it enters the **persistent shed**: `bl_en` = false (BL_EN held low), `persist` set and `persist_events`++ (one UI_SHED_PERSIST report per persistent shed; the board sends it to HA and ends the session, so the screen sleeps). In it, each attempt still needs the 100 ms qualification above 16.90 V (§10.1 question Q-FW-60) and comes at most once per **`CC_REARM_PERSIST_MS` = 1000 ms** after the previous pulse; the pulse is then a BL_EN **high** pulse ≤ 20 µs and is never counted late. Only a read-back of SHED = 0 raises `bl_en`; an unreadable read-back or a SHED = 0 seen at any other poll does not. A shed that ends (valid SHED = 0 outside a persistent shed) resets the retry budget. **T_BL_MAX (r2):** `shed_since` is set at the first poll with a valid 165 read of LL_SHED = 1 (an unreadable poll is not detection) and cleared only by a valid SHED = 0 outside a persistent shed; qualification restarts and the retry do not touch it. A pulse issued at or before the deadline is read back at the next poll first (SHED = 0 ends the shed and the deadline; still 1 or unread with the budget spent enters the persistent path); otherwise at the first poll with `now - shed_since` ≥ `CC_T_BL_MAX_MS` = 800 no pulse is issued and the persistent path is entered (BL_EN low, one UI_SHED_PERSIST), whichever comes first. With 10 ms polls BL_EN is low at detection + 800 ms (+ one poll if a read-back is pending). After a deadline entry the first persistent attempt is ≥ 1 s after the entry (`att_ref`; firmware's choice, the contract gives only "at most once per 1 s"). CC_V_BUS_ABOVE_LL (16.85 V) is not used here | core: host-tested (`test_du8_*` incl. `test_du8_r1_*`, `test_du8_r2_*`; 39 `M_du8_*` mutants); 16.90 V ⇒ LL_OK: contract (cr1.py); acquisition and pulse: board port, H-L5b; 373 / 831 ms, 17 / 7 sheds: bench P-QB4; BL_EN high pulse and HA report: board port |
| DU9 | FW-L5-REP: after a shed, one 5 ms block per 400 ms for the rest of the session, logged | `cc_rw_check(after_shed)`; the log is the board port's | host-tested |
| DU10 | Set point 1.30 W, contingency 1.232 W | hardware (TPS2553 RILIM) | bench |
| FW-TX1 | TX airtime ≤ 5 % in every 200 ms window, in every mode | `cc_rw_check` `CC_RW_TX_DUTY` (also outside a session) | host-tested; #6-1 |
| FW-TX1 | **U90 enable not within ±5 ms of TX** | `cc_rw_u90_check` (may U90 be enabled now) and `cc_rw_u90_commit`; `cc_rw_check` refuses TX within 5 ms of the recorded enable (`CC_RW_U90`). A gap of exactly 5 ms is allowed | host-tested (this round); the board port calls it |

## 5. Line cap

| # | Obligation | Contract | Firmware | Status |
|---|---|---|---|---|
| 5.1 | True RMS VA at R/C, **over a sliding 200 ms window, at 17.5–33 VAC, 60 Hz**. Normal: from 1 s after power-up or AC return ≤ **3.25 VA**; in the first second ≤ **16 VA**, once per power-up or return event. **In-scope single fault (UI cap or branch)**: ≤ **5.1 VA** in every sliding 200 ms window from 1 s, ≤ **17 VA** in the first second. Outside 17.5–33 VAC the cap is not specified (below 17.5 VAC the low-line rules apply) | §11 Line cap (L1–L3) | Not a firmware control loop. The cap is met by the hardware throttle (VBUCK, TPS2553) together with FW-TX1, DU3 and DU5. Firmware adds no load outside the model: the backlight and the radio follow §4 | hardware; bench P-CAP3/P-CAP4 |
| 5.2 | Self-heating budget (S31 RGB stream ≈ 0.08 W) | §11 | Q-S31-3 (RGB scan-out stop at AC_FAIL) remains a board-port item | board port |

## 6. R_S protection self-test (H-RS-ST)

Ruled (Q-FW-58, #5 7665626318): a failure latches **persistently** until an installer clear
plus a fresh pass; an overdue test (no pass for 24 h, no failure) raises a FAULT to HA, retries
hourly, and opens the outputs only at 72 h.

Contract §12a H-RS-ST: "power-on and periodic (period ≤ 24 h) test of the replica detector and
the crowbar gate path up to the gate drive, **without firing into the line**; on failure the
outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL)".

- **Core (`cc_rsst.{h,c}`, host-tested).**
  - Due at power-on, then 23 h after the last pass (1 h of margin inside the ≤ 24 h period).
    A run that could not complete (ABORTED) is retried after 60 s, or after 1 h once overdue.
  - `cc_rsst_ok` = no latched failure ∧ a pass this boot ∧ the last pass ≤ 72 h old.
  - `cc_rsst_overdue`: no failure and no pass for > 24 h (since the last pass, or since boot
    before the first). FAULT 80 to HA with the reason; outputs stay allowed until 72 h.
  - **Durable failure latch.** A FAIL sets the latch and writes it to flash (record
    `CC_KEY_RSST`, both copies, schema 1). The RTC word `rtc_rs` is set to `RSF1` **before**
    the write and set back to `RSF0` only after an independent read-back confirms the flash
    record. At boot the latch is set when: the record says failed; the record is unreadable,
    torn (one copy bad), of an unknown schema or holds an invalid value; or the RTC word is
    retained and not `RSF0`. Only both copies cleanly ABSENT with no RTC pending reads as "never
    failed" (a new board; the power-on test still gates outputs).
  - **Installer clear** only authorises a retest (RAM only; a reset before the pass needs a new
    clear). A PASS after the clear writes the cleared record; the latch drops only once that
    record is confirmed by read-back. A FAIL after the clear re-latches.
  - Three consecutive unconfirmed writes raise the storage fault (FAULT 81) to HA; the RAM
    latch stays set whatever the storage does.
  - **Disclosed window** (as Q-FW-53): the FAIL write fails and power is lost before the next
    retry, so neither flash nor RTC holds the failure. The next boot still runs the power-on
    test before any output, so a persistent defect fails again.
- **Board port.** Runs the injection and the gate-drive read-back (the test hardware is still
  the H-RS-ST hold) and never fires into the line. Reports PASS, FAIL or ABORTED. ANDs
  `cc_rsst_ok` into both `cell_admit` and `cell_keep`. Publishes RS_SELFTEST_FAIL, the overdue FAULT and the storage fault to HA. Runs an event step (§3.1) when
  `cc_rsst_ok` falls. The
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

## 10. Questions raised by this document (all ruled, #5 7665626318)

| # | Quote (contract v0.8l) | Problem | Ruling and firmware |
|---|---|---|---|
| Q-FW-56 | (DU8, LL_OK not readable) | | **Ruled:** restate on CH1. **Superseded by contract v0.8m CR-1:** every FW-VBUS-BURST sample > 16.90 V for 100 ms, LL_SHED read-back restarts. Implemented (§4 DU8) |
| Q-FW-57 | (HU5 "while Q_CELL stays open") | | **Ruled:** firmware behaviour accepted; contract v0.8m CR-2 now states it (HU5 Validity). No code change |
| Q-FW-58 | (H-RS-ST recovery, overdue) | | **Ruled:** persistent latch until installer clear + fresh pass; overdue = FAULT + hourly retry, outputs open at 72 h; 23 h schedule accepted. Implemented (§6) |
| Q-FW-59 | (HU13 (e) LL_SHED) | | **Ruled:** XC_BLOCKED_INH; contract v0.8m CR-2 now names hardware LL_SHED in HU13 (e) and HU14. No code change |
| 50 Hz | §11 "Line frequency" | | **Ruled:** a 50 Hz setting is rejected. Implemented (§1.1) |

The original questions, as raised:

| # | Quote (contract v0.8l) | Problem | Firmware's choice when raised |
|---|---|---|---|
| Q-FW-56 | DU8: "SHED cleared by a BL_EN low pulse ≤ 20 µs after LL_OK has been high 100 ms, within 150 ms". §12: "Status bits (165 byte 1): bit 0 WDT_RST, bit 1 ACF_SEEN, bit 2 BODY_OK, bit 3 LL_SHED, bit 4 MODE, bit 5 RECOVERY_BTN (only when H-PFBIO closes; spare until then), bit 6 VBR_OK (v0.9c, DU5), bit 7 spare". LL_OK appears only at test point FX-LL | Firmware cannot observe LL_OK, so it cannot time the pulse from it | `cc_rearm_step` takes an `ll_ok` level; not wired. Options: electronics routes LL_OK to 165 bit 7 (spare), or the rule is restated on CH1 (V_bus > `CC_V_BUS_ABOVE_LL` 16.85 V for 100 ms as the LL_OK proxy) |
| Q-FW-57 | HU5: "Acquisition: Q_CELL closed (CHG_INH released) …" and "Valid while Q_CELL stays open with no MODE = 1" | Read literally, a cross-check stops being valid when Q_CELL closes again (for example when HU11 releases CHG_INH). The 600 s age expiry would then be unreachable in normal charging | Valid until MODE = 1, 600 s, a failed refresh or a reset (expiry cases (a)–(d)); Q_CELL closing does not expire it |
| Q-FW-58 | H-RS-ST: "on failure the outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL)" | No recovery rule (latched or retest), and no rule for an overdue test | Latched, installer clear only; overdue (no pass for 24 h) opens outputs until a pass |
| Q-FW-59 | HU13 (e): "CHG_INH held (degraded-awake or HU11 low-line) blocks the refresh → outputs open at origin + 10 s, XC_BLOCKED_INH" | A hardware SHED (LL_SHED) also holds Q_CELL open and blocks the refresh, but is not named | Treated as case (e), cause XC_BLOCKED_INH |

### 10.1 Contract revisions after the brief (not implemented)

The briefs name v0.8m @ `7602bb0`, v0.8m-r1 @ `a51c386` and v0.8m-r2 @ `791a50a` (implemented,
§4 DU8). Later commits are recorded, not implemented, pending a lead decision:

| Commit | Change (contract wording, abridged) | Firmware impact if adopted |
|---|---|---|
| `a171309` v0.8m-r3 | fail-dark poll watchdog at 15 ms (IRAM ISR), ≤ 816 ms per shed, DU6 7 worst-case sheds; "SHED never declared clear without a valid fresh read-back" | board-port watchdog; the read-back rule is already met (§4 DU8: a failed read restarts) |

**Q-FW-60 (open, v0.8m-r1 DU8).** Quote: "attempts continue at most once per 1 s as a ≤ 20 µs BL_EN
high pulse plus read-back, and BL_EN is raised only after a read-back of SHED = 0". It does not say
whether a persistent-shed attempt needs the 100 ms CH1 qualification above 16.90 V. Firmware requires
it (an attempt = qualification + pulse + read-back, as before the retry; "at most" reads as a rate
limit on qualified attempts). Consequence: with CH1 never above 16.90 V the screen stays dark even if
LL_OK is in fact high (true V_bus between the U78 rising threshold and 16.90 V minus E_VBUS). The other
reading (an unqualified pulse every 1 s; the read-back decides, PRE̅ wins while LL_OK is low) recovers
in that band. Lead to rule; either is one line in `cc_rearm_step`.

## 11. Acceptance split: host checks versus board and bench

| Obligation | Host check (this repo, CI + mutation) | Board-port acceptance | Bench / Gate 2b |
|---|---|---|---|
| HU1–HU14 cell logic | `test_holdup`, `test_review3` cell tests | 10 ms poll; CH10/CH2 pair ≤ 1 ms; event step (§3.1) | P-VCELL1/2, P-CHGINH |
| HU6 0.3 s, HU7 "at its start", HU13 deadline/XC_FAIL | event step opens in that step (`test_r9_6_*`) | event step at the poll; CH10 scan every poll | latency measured end to end |
| HOLD_TRIP 1.30–1.60 s | F_HOLD_TIMER bound tests (`test_r9_4_*`) | cold-session flag from reset reason + WDT_RST | hold timer 1.30–1.60 s |
| HU12 / PFB_OK | `test_pfb`, `test_review*` HU12 sweeps | §2.4 timing contract | **H-FW-HU12T** (release blocker), P-PFB, H-PFBIO |
| FW-VBUS-BURST, CHG_INH, DU8 | `cc_ll_step`, `test_du8_*` | burst acquisition (§1.5); valley per sample with `v_new`; one pulse then a 165 read at the next poll | P-CHGINH (c); H-L5b; P-QB4 (373 ms, 17 sheds; 831 ms, 7 sheds) |
| DU3 / FW-TX1 / DU4 | `test_du3_*`, `test_fw_tx1*` | radio stack enforcement; TX power APIs; modem sleep | H-L5a/c; P-QB4 legal set (2 × 6 ms stress only) |
| DU5 wake | `test_du5_*` | 110 ms timer; BL_EN on a fresh VBR_OK | H-L5b |
| Line cap | none (no firmware loop) | no load outside §4 | P-CAP3/P-CAP4 (17.5–33 VAC; 3.25/16 VA; 5.1/17 VA single fault) |
| H-RS-ST | `test_rsst` (latch, storage, overdue, 72 h) | injection, gate read-back, never fire; RTC word retention | H-RS-ST |
| RTC latch words | `test_review*` Q-FW-53, `test_rsst` | `RTC_NOINIT` retention per reset reason | S31 RTC retention |
| 60 Hz only | `test_r9_50hz_rejected` | config UI offers 60 Hz only | none |

A host test runs against the simulator; it proves the control logic only. It is never evidence
for a pin, a timing on silicon, a relay or the wiring.
