# Architecture (draft v5)

Status: **proposal by hw-lead for the full Gate 1 review. Bench-only
baseline: no physical work is authorised.** Inputs: [requirements](requirements.md),
[power architecture](power-architecture.md) v7 and [bench plan](bench-plan.md)
v8 (hw-electronics), [control spec](control-spec.md) v12 (hw-firmware) and
[UX direction](ux-direction.md) v10 (hw-ux). Nothing has been built or measured.
Where this summary and a discipline document differ, the discipline document
governs and the difference is a defect to report.

**History of scope (Stefan, 2026-12-10):**
- v3: power stealing is out of scope; 24 VAC R–C only.
- v4: the furnace adapter moves to v2, so **v1 needs a real C conductor**.
  Home Assistant uses a custom integration over WebSocket (no MQTT). The
  screen is square and touch only. Line-voltage equipment is out of scope.
- **v5 (Gate 1 rescope):** conventional thermostat practice. **Solid-state
  outputs** (MOSFETs; no wear, which was Stefan's intent) replace the relays.
  A hardware W1/Y1 lockout, a required solid-state master switch and a
  watchdog replace the relay fault model. An **external mechanical low-limit
  at the equipment** replaces the electronic frost backstop. Review #4
  findings F1–F5 and F9–F11 are superseded by this change.

## Block diagram

```
 Thermostat (wall), 24 VAC R–C (C direct only)
 ┌──────────────────────────────────────────────────────────────────┐
 │ R,C ─► PTC + TVS + 8.2 Ω series ─► bridge ─► 330 µF bulk          │
 │          ├─► buck 3.5 V ─► TPS61094 ─► V_SYS ◄─► 15 F hold-up cell │
 │          └─► AC_FAIL (DEAD/LOWPK/PF) ─► Y off, GAP, HOLD_TRIP     │
 │                                                                  │
 │ R ─► Q_M master ─► Rh_sw ─┬─► Q_W ─► W1 (heat)                    │
 │   (solid-state, required) ├─► Q_Y ─► Y1 (cool)                    │
 │                           └─► Q_G ─► G  (fan)                     │
 │   each Q = back-to-back MOSFETs + TPSI3050 isolated driver + TVS │
 │   ▲ W1/Y1 lockout (both requested → both off), ARM latch,        │
 │     TPS3430 watchdog, V_DRV cut, terminal sense on W1/Y1/G/Rh_sw │
 │                                                                  │
 │ SHT4x on vented tab ─┐  ┌───────────────┐                        │
 │ ambient light / prox ┼──┤ ESP32-S3      ├── square 480×480 QSPI  │
 │ recovery button ─────┘  │ Wi-Fi + BLE   │   touch panel          │
 │ ext. SPI ADC ───────────┤               │   (frame memory)       │
 │                         └───────────────┘                        │
 └──────────────────────────────────────────────────────────────────┘
   Wi-Fi ─► HA custom integration (WebSocket)  /  ntfy push
   BLE ◄── Shelly BLU H&T (BTHome)

 At the equipment (outside the thermostat):
   mechanical low-limit, closes on fall, wired R–W on its own cable,
   sensing the protected zone
```

## Equipment profiles and power

| Profile | Site | Terminals | Power | Thermostat responsibilities |
|---|---|---|---|---|
| Direct equipment | Mercer Island | R, C (spare conductor, assumed; to confirm), W1, Y1, G | C direct | Furnace/condenser/fan calls; compressor min-off/min-run; furnace min-run; fan-only |
| Demand signal | Sun Peaks (5 zones) | R, C, W1, Y1; no G | C direct | Heat/cool demand to the zone controller; radiant-tuned control; dew-point backstop |

Houses with no C conductor wait for the v2 furnace adapter (power-architecture §8).

## Power (power-architecture §2–§4)

- **24 VAC R–C only, no stealing.** Input ≤ 4.5 VA RMS over any 10 s window,
  peaks ≤ 6.7 VA for ≤ 200 ms. Predicted 2.06 VA steady, 2.43 VA while the
  hold-up charges, 4.26 VA worst case (continuous Wi-Fi TX for 10 s)
  [calculated; provisional until bench P1]. No load coil is fed from the
  thermostat, so the call state does not change input power and no governor,
  charge inhibit or kick arbiter is needed. Each site checks transformer VA
  against all thermostats on it (Sun Peaks: 5).
- Input stage: PTC, TVS ≥ 45 V, permanent 8.2 Ω series resistor, bridge,
  330 µF ≥ 63 V bulk, ≥ 60 V buck to 3.5 V (power-architecture v7.3).
- **Hold-up:** TPS61094 and one **15 F** cell (≥ 25 % reserve from the start
  of hold-up at cold/end of life, after the guaranteed state-persist step) for
  logic and radio ride-through and the last gasp: one HA event attempt, then
  ntfy, both best effort and never drawing on the reserve; backlight off. VA is
  budgeted at 100 % radio airtime.
- **Power loss:** AC_FAIL turns Y off at once and sets GAP, which holds Y off
  until firmware has served compressor min-off counted from AC return (or the latest
  plausible dropout). W1 and G ride
  through short gaps. Firmware turns everything off at 1.0 s (T_C_LOST); the
  hardware HOLD_TRIP clears ARM at 1.30–1.60 s independently of the MCU.
  **Thermostat-fed calls de-energised ≤ 1.63 s with R live** (requirement
  ≤ 2.0 s; the external low-limit branch is outside the thermostat); if the
  AC-present detector itself fails, a hardware-only backup bound of ≤ 2.6 s
  applies [calculated].
  On return the master closes first, then W1/G, then Y after min-off;
  requests are re-evaluated from scratch. Brown-out of V_SYS clears ARM on a
  separate path.

## Output switching (power-architecture §5–§6)

- **Switches:** Q_W, Q_Y, Q_G each a pair of back-to-back 100 V MOSFETs with a
  TPSI3050 isolated driver and a bidirectional TVS across the switch (no
  snubbers, ≤ 8 µA no-call leakage). Rated 1 A continuous, 4 A inrush for
  100 ms. **Q_M, a required master switch** in the R feed, carries the sum.
  Outputs are default-off whenever the driver is unpowered.
- **W1/Y1 lockout:** hardware logic between the MCU pins and the drivers. If
  both are requested, **both stay off**; pull-downs make a stuck, floating or
  shorted pin safe. Firmware enforces the same rule.
- **Watchdog and ARM:** TPS3430 window watchdog kicked by the control task.
  WDO resets the MCU and clears the ARM latch; ARM = 0 opens every switch and
  removes driver power (V_DRV). The backlight and panel are held dark through
  reset, and firmware lights the backlight only after drawing a current frame,
  so a hung MCU never leaves a stale "Calling for heat". Boot self-test of the
  watchdog before ARM.
- **Terminal sense** on W1, Y1, G and Rh_sw, referenced to C and readable with
  the master open: commissioning wiring check, stuck-on and stuck-off
  detection, and telling outside power from a stuck switch.
- **Single faults (power-architecture §6):**
  - **Shorted W1 or Y1 switch:** detected in about 1 s; firmware opens the
    master and re-reads. Worst single-fault W1 + Y1 overlap is about 1 s.
    If W1 is stuck while heat is wanted, heating continues, cycled by the
    master with the W1 timers.
  - **Shorted G switch:** alarm only; the master stays closed (a running fan
    is benign).
  - **Terminal live with the master open:** outside power; the master
    re-closes. W1: probably the low-limit (A20 `LOW_LIMIT_CALLING`), cooling
    held, information only. Y1: E2 alarm, our W1 blocked while it lasts (and
    300 ms after), fan available. G: E3 alarm, calls continue.
  - **Shorted master:** found by the daily master test.
  - Double faults are out of scope; the equipment's own safeties (furnace
    high-limit, condenser protection) remain.

## Freeze protection

- **Firmware frost floor:** 5 °C default, admin only, in every mode while the
  thermostat runs. Provisional until bench TH3.
- **External mechanical low-limit** (power-architecture §7): closes on fall,
  about 4–5 °C, wired R–W at the furnace or zone controller on its own cable
  and on the same R, sensing the zone it protects. It works with the
  thermostat dead, removed or its cable cut. It does not cover loss of the
  shared equipment 24 V or equipment failure; those rely on independent
  alerts and a named responder. Not self-tested; field-qualified at
  installation (requirements, install hold). Candidates surveyed at Gate 2.
- **Outer layers:** HA alerts when a thermostat is offline or an independent
  room sensor is cold; direct ntfy push from the device; a manual R–W switch
  at the zone controller and a spare unit at multi-zone sites.

## MCU, display and sensing (power-architecture §9)

- **Baseline: ESP32-S3** (quad-PSRAM module) with a square 480×480 **QSPI
  panel that has frame memory** and an external SPI ADC (≥ 10 channels);
  28 GPIOs used. **Alternative: ESP32-P4 + C6.** Safety lines on direct,
  non-strapping GPIOs with pull-downs, never on an expander.
- Panel ≥ 300 cd/m² at full white behind a cover with ≤ 2 % reflectance. No
  backlight cap in any call state.
- SHT4x-class temperature/RH on a vented, thermally separated tab;
  compensation keyed on brightness and call state (switch heat ≤ 0.27 W).
- Proximity / ambient light for wake and brightness. Recessed recovery
  button with no path to the drive logic.
- BLE: Shelly BLU H&T via BTHome (control-spec §6).

## Firmware (ESP-IDF + LVGL; control-spec.md)

- Local control loop; works without Wi-Fi/HA. Heat / cool / off, plus
  fan-only when G exists.
- One shared state map for firmware, screen and HA.
- Direct profile: compressor and furnace timers; demand profile: radiant
  minimum on/off times, hooks for predictive shut-off later.
- Firmware W1/Y1 interlock; stuck/outside-power discrimination via the
  master; wiring check at commissioning; heat/cool-not-effective alert.
- **Home Assistant:** HACS custom integration with local push over WebSocket
  (hass-macon pattern); paired token, 2 clients max, admin-only frost changes.
  Offline (15 min) and cold-sensor alerts in the integration. Offline means
  unknown unless the device's last gasp said power was lost.
- **ntfy:** optional direct push of the device's own alerts; best effort.
- Roles: user, household admin (PIN) and installer (PIN). The word "owner" is
  not used.
- OTA with rollback; restart only when no output is calling.

## UX (ux-direction.md)

- Square 3.5–4" touch only, no dial. Room temperature largest; status says
  only what the thermostat is calling for.
- Commissioning wiring check; installer confirms the low-limit is fitted
  (otherwise a persistent "Low-limit not confirmed" warning).
- Alerts persist until the condition clears; phone notifications use the same
  titles as on-screen alerts. Silent outputs (optional chime is Q21).

## Enclosure (hw-mechanical, not yet dispatched)

- Wall plate with terminal block (R, C, W1, Y1, G and v2 spares); body clips
  on. Room sensor on a vented tab away from the switches, buck, backlight and
  the hold-up cell; recovery button reachable by an installer only. Covers
  Nest marks (size open). FreeCAD; 3D-printed prototype first.

## Stages and gates

1. **Rev A bench prototype** per [bench-plan.md](bench-plan.md): bench 24 VAC
   through R–C, coil and contactor loads, fault fixtures. Operator: Stefan.
   Needs Stefan's approval to buy parts and energise. No furnace connection.
2. **Site checks:** Mercer Island spare conductor, furnace board and
   transformer VA; Sun Peaks transformer VA for 5 units and zone-controller
   inputs. Each needs Stefan's approval.
3. **Custom PCB + enclosure + firmware**, bench validated.
4. **Installation:** separate approval, behind the install hold in
   [requirements.md](requirements.md) (Freeze resilience) at every site:
   room-air envelope verified, mechanical low-limit fitted on the same R and
   tested, same-transformer R–C with VA headroom, manual R–W override, and
   offline/cold alerts proven through an observer independent of the
   thermostat.

## Unresolved

- Mercer Island: spare conductor (assumed), furnace board and transformer VA,
  condenser contactor coil.
- Sun Peaks: zone-controller inputs, transformer VA for 5 thermostats, radiant
  type and mount locations.
- Low-limit sensing location and cabling per site (Stefan; lead default: in
  the protected zone, own cable to the equipment).
- UX settings defaults awaiting Stefan (ux-direction §7, Q21, Q22).
- Gate 2: QSPI 480×480 panel with frame memory (or P4 + C6), TVS and MOSFET
  SOA checks, low-limit part, availability of every part.
- Frost floor confirmation after bench TH3.
