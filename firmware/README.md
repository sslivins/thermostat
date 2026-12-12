# Thermostat firmware

Gate 2a (issue #5). This is the control logic and a target skeleton. It is **not** a board
port: no pins, parts or board revision are chosen yet (hw-electronics, #3).

## Layout

| Path | What |
|---|---|
| `components/control_core/` | Hardware-independent C11 library implementing `docs/control-spec.md` v13.8.1. It builds both as an ESP-IDF component and as a plain CMake library |
| `components/control_core/include/cc/cc_hal.h` | The HAL contract: the only way the core touches hardware |
| `test/host/` | Unity host tests, the simulated HAL/world (`sim.c`) and property soaks |
| `main/` | ESP-IDF skeleton (esp32s3 and esp32s31) with a **stub HAL that drives nothing** |
| `scripts/host-tests.sh`, `scripts/idf-build.sh` | The build and test entry points CI uses |
| `TRACEABILITY.md` | Map from spec §9.2 to tests, gaps and open questions |
| `test/mutation/mut.sh` | Mutation check (not in CI): each listed code mutation must be killed by a named test, or survive where documented |

## HAL contract

`cc_hal_t` has the following members. Logical signals (`cc_pin_t`) use the names from
power-architecture v7.6 §9.1: REQ_W1/Y1/G/M, RUN_HOLD, BL_PWM, ARM_SET, CLR_GAP, CLR_WDR
and WDI.

- `now_ms`: a monotonic millisecond clock.
- `set_pin` / `read_pin`: output level and its read-back.
- `pulse`: one edge on ARM_SET, CLR_GAP, CLR_WDR or WDI.
- `read_status`: latch and supervisor status bytes. It returns false on a read failure, and the core treats that as unknown, never as off.
- `slot_read` / `slot_write` / `slot_erase`: raw A/B record slots.
- `log`.

The mapping from a logical signal to a GPIO or expander bit belongs in a board file, which
will be revisioned with the board. **Nothing in `control_core` names a GPIO.**

`cc_core_step()` runs every 100 ms (the full tick). Its `cc_in_t` carries the status read, the
newest complete sense window (`cc_sense_frame_t`, built by `cc_sense`), temperatures, V_AC/V_BUS
and hold-up state. `cc_core_tick10()` runs every 10 ms and feeds
`V_SUP` means to the last-gasp ring.
`cc_core_selftest_done()` reports the boot self-test.

## Build and test

Run these only on builder.mi or in CI. Images are pinned by digest:
- host tests and the mutation check: `espressif/idf:v6.1@sha256:81893c71bb5e570088901f21def8684c25cd2a9020281bd01b843a7655edb18c`;
- the IDF builds, both targets: `espressif/idf:v6.1.1@sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91`.
  v6.1.1 is the first release that lists `esp32s31` as a supported target (v6.1: preview only). S31 SoC fixes after v6.1.1 are in v6.2-beta1 and master only; the board-port pin is a later decision (`docs/firmware-mcu-eval.md` §5 on `fw/g2a-s31-eval`).

```sh
# from the repo root
docker run --rm -v "$PWD":/w -w /w espressif/idf:v6.1@sha256:81893c71bb5e570088901f21def8684c25cd2a9020281bd01b843a7655edb18c bash -lc 'bash firmware/scripts/host-tests.sh /w/build-host'
docker run --rm -v "$PWD":/w -w /w espressif/idf:v6.1.1@sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91 bash -lc 'bash firmware/scripts/idf-build.sh esp32s3'
docker run --rm -v "$PWD":/w -w /w espressif/idf:v6.1.1@sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91 bash -lc 'bash firmware/scripts/idf-build.sh esp32s31'
```

Each target builds into `firmware/build-<target>/` with its own `sdkconfig`.

CI is `.github/workflows/firmware.yml`. It runs on every push and every PR, with no path filters, so every job (`host-tests`, `idf-build (esp32s3)`, `idf-build (esp32s31)`) always reports and can be required checks on main. Actions are pinned to commit SHAs. Reproducibility scope: same image digest and same sources; no claim of bit-for-bit identical binaries between builder.mi and CI.
It uploads these artifacts:
- the test logs;
- `thermostat.bin`, `.elf` and `.map`;
- the bootloader;
- the partition table;
- `flasher_args.json`;
- `sha256sums.txt`;
- the resolved `sdkconfig`.

Each artifact is tied to the commit that produced it.

## Flashing and recovery

**Do not flash this image to a controller wired to HVAC equipment.** The stub HAL drives no
outputs and reads no status, so the core never qualifies sense and never closes the master.
Nothing has been flashed so far. Flashing any board needs Stefan's explicit approval for that
board revision and test setup.

Once a dev board is authorised, flash and recover it as follows, from the CI artifact directory
of the matching target (`firmware-esp32s3-<sha>` or `firmware-esp32s31-<sha>`; use `--chip esp32s31`
for the S31):

```sh
esptool.py --chip esp32s3 erase_flash                   # recovery: clean slate
esptool.py --chip esp32s3 write_flash @flasher_args.json # or: idf.py -p PORT flash
```

ROM download mode (BOOT held at reset) is always available for recovery. OTA and rollback
are not in Gate 2a.

## What the host tests do and do not show

They show the control logic against a model of the latch, supervisor, NVS and sense
frames. They do **not** show relay, latch or wiring behaviour, sense accuracy, mains
timing on silicon, or hold-up energy. Those need the §9.3 bench and HIL groups.
