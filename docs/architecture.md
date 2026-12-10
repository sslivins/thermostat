# Architecture (draft v4)

Status: **proposal by hw-lead for Gate 1 delta review. Bench-only baseline:
no physical work is authorised.** Inputs: [requirements](requirements.md),
[power architecture](power-architecture.md) and [bench plan](bench-plan.md)
(hw-electronics), [control spec](control-spec.md) (hw-firmware) and
[UX direction](ux-direction.md) (hw-ux). Nothing has been built or measured.
Where this summary and a discipline document differ, the discipline document
governs and the difference is a defect to report.

**History of scope (Stefan, 2026-12-10):**
- v3: power stealing is out of scope; 24 VAC R–C only.
- v4: the furnace adapter moves to v2, so **v1 needs a real C conductor**.
  **Relays** replace the MOSFET AC switches (quality and life over silence).
  A **hardware frost backstop** independent of the MCU is added for freeze
  resilience. Home Assistant uses a custom integration over WebSocket (no
  MQTT). The screen is square and touch only. Line-voltage equipment is out of
  scope.

## Block diagram

```
 Thermostat (wall), 24 VAC R–C (C direct only)
 ┌──────────────────────────────────────────────────────────────────┐
 │ R,C ─► PTC + TVS + inrush (bypassed) ─► bridge ─► 680 µF bulk     │
 │          ├─► buck 3.5 V ─► TPS61094 ─► V_SYS ◄─► 18 F hold-up cell │
 │          ├─► AC_FAIL detector (drops cooling, GAP latch, timer)   │
 │          └─► BUCK_C coil rail (CR_EN: bulk > 15 V; AC only)       │
 │                                                                  │
 │ R ─► K_M master ─┬─► K_C call ─► K_S changeover (force-guided)   │
 │                  │                 ├─ NC ─► W1 (heat)            │
 │                  │                 └─ NO ─► Y1 (cool)            │
 │                  └─► K_G ─────────────────► G  (fan)             │
 │   two contacts in series on every path; K_S at rest = W1         │
 │   ▲ ARM latch, TPS3430 window watchdog, V_SYS supervisor,        │
 │     single 60 ms sequencing time, read-back + weld detectors     │
 │                                                                  │
 │ Frost backstop: 2 NTCs, 2 comparator packages ─► W1 via K_M+K_C  │
 │   (not gated by ARM or the watchdog; never touches Y)            │
 │                                                                  │
 │ SHT4x on vented tab ─┐  ┌───────────────┐                        │
 │ ambient light / prox ┼──┤ ESP32-S3      ├── square 480×480 QSPI  │
 │ recovery button ─────┘  │ Wi-Fi + BLE   │   touch panel          │
 │ ext. SPI ADC ───────────┤               │   (frame memory)       │
 │                         └───────────────┘                        │
 └──────────────────────────────────────────────────────────────────┘
   Wi-Fi ─► HA custom integration (WebSocket)  /  ntfy push
   BLE ◄── Shelly BLU H&T (BTHome)
```

## Equipment profiles and power

| Profile | Site | Terminals | Power | Thermostat responsibilities |
|---|---|---|---|---|
| Direct equipment | Mercer Island | R, C (spare conductor, assumed; to confirm), W1, Y1, G | C direct | Furnace/condenser/fan calls; compressor min-off/min-run; furnace min-run; fan-only |
| Demand signal | Sun Peaks (5 zones) | R, C, W1, Y1; no G | C direct | Heat/cool demand to the zone controller; radiant-tuned control; dew-point backstop |

Houses with no C conductor wait for the v2 furnace adapter
(power-architecture §7 keeps its lessons and the v1 provisions: spare
terminals and DNP footprints).

## Power (power-architecture §2–§4)

- **24 VAC R–C only, no stealing.** Input **≤ 4.5 VA RMS over any 10 s window, peaks ≤ 6.7 VA for ≤ 200 ms**
  (provisional until bench P1; 4.04 VA calculated with the baseline
  hardware charge inhibit, 4.42 VA if it fails open); a firmware backlight/charge
  governor keeps normal use near **3.5 VA** (3.87 VA for up to ~24 min while
  the cell recharges). Neither can block a call or the backstop.
  Each site checks transformer VA against all thermostats on it (Sun Peaks: 5).
- Input stage: PTC, TVS ≥ 45 V, 15 Ω inrush resistor with a hardware-timed
  bypass, bridge, 680 µF ≥ 63 V bulk, ≥ 60 V buck to 3.5 V for the logic, and a
  separate **coil buck BUCK_C** from the bulk, enabled by its own comparator
  CR_EN (V_bus > 15 V). **Every relay coil runs only from AC**; no coil can draw
  on V_SYS or the hold-up cell. One coil kick at a time, enforced in hardware.
- **Hold-up:** TPS61094 and one **18 F** cell, sized from the lowest "ready"
  charge; it funds logic, radio and panel only (7.20 J needed, 11.1 J
  available) for ride-through and an orderly shutdown with one best-effort alert.
  Time to ready ≤ 30 min (M17/A23 limit).
- **Power loss:** the AC_FAIL detector (dead input > 3.3 ms or low peaks)
  stops cooling at once, sets the GAP latch (firmware restarts compressor
  min-off) and starts a hardware hold timer that clears ARM 1.30–1.60 s later.
  No new relay closes during AC_FAIL. **Two independent cut-off paths:** the
  hold timer (≤ 1.624 s) and the coil rail itself (bulk below 15 V: ≤ 1.40 s,
  ≤ 1.65 s if CR_EN fails on) [calculated]. **Requirement ≤ 2.0 s from loss of
  24 VAC to de-energised terminals.** Relay calls ride through only while the
  bulk holds (≈ 76 ms at full load); a longer gap drops every relay, latches
  RAIL_DROP and re-sequences when AC returns. Safe state is all relays
  released, needing no stored energy.
- 24 VAC sense blocks new calls below 18.7 VAC; A72 after more than 3 dips in
  24 h. No RTC: time from NTP.

## Output switching (power-architecture §5)

- **Relays:** K_M master, K_C call (heat or cool), K_G fan, K_S heat/cool
  changeover. Every load path has two contacts in series, so one weld cannot
  hold a call. **K_S is force-guided** (Finder 50.14, EN 61810-3 type A, 12 V coil on its
  own V_KS boost with over-voltage protection; a V_KS fault blocks cooling), so
  W1 + Y1 overlap is 0 for any single fault including a weld; at rest it
  selects W1. On GAP it holds its last selection (SEL is retained); it moves
  only under the transfer gate in power-architecture §5.3.
- **Life:** target 1,000,000 operations at the real 24 VAC inductive load;
  minimum 300,000. The relays are **candidates, unverified for the
  application**, until the Finder/Omron 24 VAC enquiry and bench life test R13
  at the real load pass, before BOM freeze. Firmware counts operations per relay.
- **Interlock:** K_S pole A steers the load; pole B steers the K_C coil feed
  so a K_S in the wrong position starves K_C rather than making a wrong call.
  K_S and K_M never switch current in normal operation. **K_S moves only with
  K_M and K_C released and the Rh_sw and HC nodes sensed dead in hardware**, so
  every heat↔cool change drops G for ≤ 0.30 s. One sequencing time,
  **t_bbm = 60 ms ± 15 %**, everywhere; one hardware truth table (power-arch
  §5.12) covers every drive and supply.
- **Fault model (power-arch §5.11):** for any in-scope single fault, W1 + Y1
  overlap is 0; an unrequested terminal is energised ≤ 60 ms once, then
  latched off; a requested terminal is de-energised ≤ 80 ms late once, then
  latched off. External bridges, a broken force guide and double faults are
  out of model (detected where possible). Terminal order keeps no two of Rh,
  W1, Y1 and G adjacent.
- **Clears:** one addressed clear per latch, each with its own hardware gate;
  no clear can reach an unrelated latch.
- **Watchdog and ARM:** TPS3430 window watchdog fed by one 10–100 µs pulse per
  1 s tick (falling edges 950–1300 ms apart); WDO clears ARM and resets the
  MCU. A V_SYS supervisor drops every coil within ~10 ms of a rail collapse.
- **Read-back:** contact and terminal sense strings (with a TS_HI comparator
  that tells an outside feed from an open wire) detect welds, opens and
  shorts; an open Y1 wire is not detectable at idle and is caught by the
  commissioning cool test and the room-not-cooling check (M15); continuous idle weld/master detectors; dynamic pre-close test at boot
  and daily; coil-continuity bits. The **fault matrix (power-architecture
  §5.9) and timing/permission table (§5.10) are the single source**;
  control-spec §5 aligns to them.
- No-call leakage ≤ 8 µA: no RC snubbers, low-capacitance TVS only.
- Debug/USB only through an isolator while 24 VAC is connected.

## Frost backstop (power-architecture §6)

- Two NTCs in two comparator packages. **On below 3.0 °C, off above 5.0 °C
  (± 0.7 K at the sensor)**; the second NTC must confirm (< 7 °C); a 30 °C
  cut-out on either sensor removes a fail-on. Room-air thresholds are set after
  bench TH3 measures the enclosure offset.
- Calls W1 through the normal K_M + K_C path and K_S at rest; never Y.
  **Not gated by ARM or the watchdog**, so a hung MCU drops normal calls but
  not the backstop. It cannot run from the hold-up cell (coils run from AC only).
- The hot and fault cut-outs act through a **second series switch (Q_BS2)**
  driven by the other comparator package, independent of BS_EN.
- Blocked only by a detected W1 short or weld, a master fault, its own faults,
  power-loss hold, or the **BS_DISABLE installer jumper**. The admin "frost
  off" setting affects only firmware frost. An open W1 wire or K_C coil defeats
  it; both are detected while firmware runs.
- Status bits (calling, blocked, fault) and a BACKSTOP_TRIPPED latch that
  survives an MCU reset, so firmware and HA report trips after the fact.
  Daily in-service self-test injects cold then hot. It is refused while a real
  request is set, never reaches BS_CALL (so it cannot stop cooling) or the M22
  fault, and a stuck injection switch is visible (INJ_ON).
- Outer layers (requirements): HA alerts when a thermostat is offline or an
  independent room sensor is cold; direct ntfy push from the device; a manual
  R–W switch at the zone controller and a spare unit at multi-zone sites.

## MCU, display and sensing (power-architecture §8)

- **Baseline: ESP32-S3** with a square 480×480 **QSPI panel that has frame
  memory** and an external SPI ADC (24 of 29 free GPIOs). An RGB-parallel
  panel does not fit the S3 alongside the safety I/O. **Alternative: ESP32-P4
  + C6** (as in the Arctic controller) if no suitable QSPI panel exists.
  Safety lines stay on glitch-free direct GPIOs; never on an expander.
- Panel ≥ 300 cd/m² at full white (400 preferred) behind an anti-reflective or
  optically bonded cover with ≤ 2 % reflectance, so the screen stays legible in
  a bright room at the coil-load backlight caps (ux-direction §3.4a, calculated).
- SHT4x-class temperature/RH on a vented, thermally separated tab;
  compensation keyed on backlight level **and relay coil state** (coils are
  now the largest switchable heat, up to 0.94 W during cool + fan; backlight
  capped at 25 % while all coils are held).
- Proximity / ambient light for wake and brightness. Recessed recovery button
  on a non-strapping GPIO with no path to relays or backstop.
- BLE: Shelly BLU H&T via BTHome (control-spec §6).

## Firmware (ESP-IDF + LVGL; control-spec.md)

- Local control loop; works without Wi-Fi/HA. Heat / cool / off, plus
  fan-only when G exists.
- One shared state map (control-spec §2) for firmware, screen and HA.
- Direct profile: compressor and furnace timers; demand profile: radiant
  minimum on/off times, hooks for predictive shut-off later.
- Untrusted firmware state → safe mode, all firmware calls off; the hardware
  backstop stays armed.
- Frost protection 5 °C default, 5–12 °C (41–53 °F), admin or installer only;
  floor = backstop on-threshold upper tolerance + 1 °C (3.7 + 1 = 4.7 °C, so
  the 5 °C default is valid).
- **Home Assistant:** HACS custom integration with local push over WebSocket
  (hass-macon pattern); paired token, 2 clients max, admin-only frost changes.
  The integration raises offline (15 min) and cold-sensor (7 °C) alerts.
- **ntfy:** optional direct push of the device's own alerts; topic stored
  encrypted and masked; rate-limited; best effort.
- Roles: user, household admin (PIN) and installer (PIN); lockout and
  recovery-button PIN reset. The word "owner" is not used.
- OTA with rollback; restart only when no channel or backstop is calling.

## UX (ux-direction.md)

- Square 3.5–4" touch only, no dial. Room temperature largest; status says
  only what the thermostat is calling for. Backstop state shown on every
  screen, including safe mode and fault screens.
- Alerts persist until the condition clears; phone notifications use the same
  titles as on-screen alerts.

## Enclosure (hw-mechanical, not yet dispatched)

- Wall plate with terminal block (R, C, W1, Y1, G and v2 spares); body clips
  on. Relay footprints (Finder 40.31 ×2, G5Q, force-guided K_S), two backstop
  NTCs plus the room sensor on a vented tab away from relays, buck, backlight
  and the Ø12.5 mm hold-up cell; BS_DISABLE jumper and recovery button
  reachable by an installer only. Covers Nest marks (size open). FreeCAD;
  3D-printed prototype first.

## Stages and gates

1. **Rev A bench prototype** per [bench-plan.md](bench-plan.md): bench 24 VAC
   through R–C, coil loads, fault fixtures. Operator: Stefan. Needs Stefan's
   approval to buy parts and energise. No furnace connection.
2. **Site checks:** Mercer Island spare conductor, furnace board and
   transformer VA; Sun Peaks transformer VA for 5 units and zone-controller
   inputs. Each needs Stefan's approval.
3. **Custom PCB + enclosure + firmware**, bench validated.
4. **Installation:** separate approval, behind the install hold in
   [requirements.md](requirements.md) (Freeze resilience) at every site: backstop
   bench tests passed, room-air envelope verified, same-transformer R–C with VA
   headroom, manual R–W override, and offline/cold alerts proven through an
   observer independent of the thermostat.

## Unresolved

- Mercer Island: spare conductor (assumed), furnace board and transformer VA,
  condenser contactor coil.
- Sun Peaks: zone-controller inputs, transformer VA for 5 thermostats, radiant
  type and mount locations.
- UX settings defaults awaiting Stefan (ux-direction §7).
- Gate 2: QSPI 480×480 panel with frame memory (or P4 + C6), force-guided
  K_S part, Finder/Omron 24 VAC life data, availability of every part.
- Backstop room-air thresholds after bench TH3.
