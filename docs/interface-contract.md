# Interface contract v0 (board side)

Status: **proposed** by hw-electronics (issue #3, Gate 2a). The enclosure
side is owned by hw-mechanical (issue #4, `docs/mechanical-concept.md`,
`mechanical/`). Nothing here is agreed until the lead merges both sides.
Values marked [estimate] or [unverified] are placeholders for the
schematic/layout gate. Board revision: **rev A (not yet drawn)**.

Assumes the recommended variant (ESP32-P4 + ESP32-C6, 4" 720×720 MIPI-DSI
panel; `docs/parts-selection.md` §3.4). Where the S3 fallback differs, it
says so.

## 1. Assemblies

| Assembly | What | Boards |
|---|---|---|
| Wall plate | screwed to the wall; carries the field terminal and the plate side of the body contacts | **Plate board**, 2-layer FR-4 1.6 mm |
| Body | panel, main electronics, cell, sensor tab | **Main board**, 4-layer FR-4 1.6 mm |

Only J1 sees field wiring. The power stage (fuse, PTC, bridge, TVS, switches)
is on the main board, so the plate board is passive: terminal + contacts +
no components with polarity.

## 2. Coordinate system and datum

- Datum: main-board **lower-left corner of the board outline, viewed from
  the front (panel side)**, X right, Y up, Z out of the wall toward the
  user. Plate board uses its own lower-left corner, same view.
- Main board outline: **≈ 80 × 80 mm** [estimate], square, 4 × M2.5
  mounting holes on a **72 × 72 mm** square centred on the board
  [estimate]. hw-mechanical may move them; the board will follow.
- Panel: mounts to the enclosure front, not to the board. The FPC reaches
  the board connector (§5).

## 3. Field terminal J1 (plate board)

Viewed from the front of the plate with the body removed, wire entry from
below [proposed]:

| Pos | Name | Function | Rating needed |
|---|---|---|---|
| 1 | R | 24 VAC hot from the equipment | 30 VAC, 2.35 A |
| 2 | C | 24 VAC common | 30 VAC, 2.35 A |
| 3 | W1 | heat call | 30 VAC, 1 A |
| 4 | Y1 | cool call | 30 VAC, 1 A |
| 5 | G | fan call | 30 VAC, 1 A |
| 6 | S1 | spare (v2, power-arch §8) | 30 VAC, 1 A |
| 7 | S2 | spare (v2) | 30 VAC, 1 A |

Part: WAGO 2601-3107 (3.5 mm pitch, push-in) [rating unverified]. Wire
18–22 AWG solid thermostat cable. Labels silkscreened on the plate and
visible with the body off. Wire entry hole in the plate behind J1: size
and position are hw-mechanical's.

## 4. Plate-to-body contacts J2 (7 circuits)

- One contact per J1 position, same order, on a single row [proposed],
  pitch ≥ 2.54 mm and spacing ≥ 1.5 mm between R/C and the others
  [estimate; creepage at 30 VAC is not the driver, current is].
- Main-board side: spring pins (Mill-Max 0906 class, MPN TBD) on the
  rear face. Plate side: gold pads ≥ 2.5 mm diameter.
- Spring travel and the stack height between plate pads and main board
  rear face are a **joint item**; electronics needs a compressed height
  that keeps every pin within its working stroke at worst-case tolerance.
- **Open (Q-M1):** contacts break load current if the body is removed
  with a call on (solid-state switch upstream). Needs a contact rated for
  that or a mechanical sequence that drops R last / first.

## 5. Panel interface

| Item | Board side |
|---|---|
| Display | MIPI-DSI 2-lane FPC, 0.5 mm pitch, bottom-contact connector on the main board front, near the panel's FPC exit [pin count per panel datasheet, unverified] |
| Touch | I²C + INT + RST on the same or a separate FPC |
| Backlight | LED string via the same FPC; driver on the main board |
| Clearance | Main board front face to panel rear: ≥ 3 mm for components under the panel [estimate] |

S3 fallback: QSPI panel, 6 signals + touch, typically one FPC.

## 6. Sensor tab and thermal

- SHT45 on a **slotted tab** at the bottom edge of the main board,
  isolated by a routed slot on three sides, ≥ 15 mm from the P4, the
  buck and the TPSI3050s [estimate]. Tab bottom edge at the enclosure
  vent (hw-mechanical places the vent low, ux-direction §2).
- Ambient light sensor (OPT3001 / VEML7700) on the main board front,
  behind a light window in the bezel [position TBD with mechanical].
- PIR (EKMC1603111, TO-5 with lens) on the front; needs a window in the
  face (Q-M2). Lens height above board ≈ 10–14 mm [unverified].
- Heat sources to keep away from the tab: P4 + C6, LMR38020 + L1, the
  four TPSI3050 (≈ 0.08 W total), R_S, backlight driver.

## 7. Height zones (main board rear, toward the wall) [estimate]

| Part | Max height above rear face | Note |
|---|---|---|
| Cell BT1 (Ø12.5 × 30 mm) | 13.5 mm, **laid flat** | strapped or in a printed cradle |
| C_bulk (Ø10 × 20 mm) | 10.5 mm, laid flat | height of the chosen series to confirm |
| R_S (AC03 axial) | 6 mm | |
| Spring pins J2 | per §4 | |
| All other rear parts | 3 mm | SMT |

Front side: ≤ 3 mm except the PIR, ALS, FPC connector (≈ 1.2 mm) and the
C6 module (3.1 mm).

## 8. Radio keepout

- ESP32-C6-MINI-1 at a board edge, antenna end flush with or past the
  edge, with **no copper on any layer under the antenna** per the module
  datasheet. In the housing: **≥ 15 mm clearance from metal and from the
  panel's metal frame in all directions** around the antenna (Espressif
  hardware design guidelines, PCB layout). Top edge preferred, away from
  the wall plate.
- If the panel frame cannot clear 15 mm, use the **C6-MINI-1U** (IPEX
  connector) with a flex antenna placed by hw-mechanical.

## 9. User access and service

| Item | Board side | Enclosure side (hw-mechanical) |
|---|---|---|
| Recovery button SW1 (PTS810) | rear face, near an edge, reachable only with the body off the plate | recessed opening or access from the rear |
| Debug | TC2030 footprint on the rear face; USB D+/D− only on test pads | none: debug only on the bench, through FX-USB |
| Test points | rear face, ≥ 1.0 mm pads, labelled; full list in §10 | none on the installed unit |

## 10. Test points (rev A, from bench-plan §3.2)

| Fixture | Pads |
|---|---|
| FX-RC | Rh_sw; W1, Y1, G (each to SRC-COM via the harness); both sides of each switch Q_M, Q_W, Q_Y, Q_G; each EN; V_DRV; V_GS of each FET pair |
| FX-FET | D and S of each FET separately (8 FETs), low-inductance link pads |
| FX-SH | ACS comparator output; each switch gate; each REQ pin; each EN; ARM latch output; WDI; ACS/PF/HOLD_TRIP comparator outputs; HOLD_TRIP disable; hold-timer R/C; across each TVS; each TS buffer output; V_DRV; R_probe; WDT_RST D/SET |
| FX-REFX | TS_R and TS_C string break links; V_OFS; one TS buffer; VREF |
| FX-WDK | WDI link (MCU side and watchdog side) |
| FX-RST | WDI, WDO, CHIP_PU / EN |
| FX-ESR / FX-DC | cell + and SUP (series link); V_SYS injection |
| General | GND (several), V_SYS, 3.3 V, VREF, V_bus, AC_FAIL, STAT_LD, ADC_CS |

**Grounding note:** logic ground is the bridge negative (bench-plan §3.3);
every probe is differential or isolated.

## 11. Electrical limits at the interface

| Item | Value | Source |
|---|---|---|
| Field voltage | 24 VAC nominal, ≤ 30 VAC + 10 % (33 VAC) | power-arch §2 |
| Current R/C | ≤ 2.35 A rms with the 2 A master corner | bench-plan FX-2A |
| Per output | ≤ 1 A rms, PF ≥ 0.35 | bench-plan FX-1A |
| Input VA | ≤ 4.5 VA (Gate 1); recommended variant ≈ 4.9 VA estimated: **Q-E1** | power-arch §2.2 |
| Self-heating at the tab | baseline 0.5–1.0 W board + ≤ 0.33 W backlight | power-arch §9 |

## 12. Open items

- Q-M1 contacts, Q-M2 PIR window (parts-selection §8).
- Board outline, hole positions and panel outline: hw-mechanical.
- Firmware board revision ID: proposed 3 GPIO strap resistors (P4 variant
  only, since the S3 map has no spare pins) or an I²C EEPROM; hw-firmware
  to confirm.
