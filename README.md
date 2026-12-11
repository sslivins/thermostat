# thermostat

Working name. A DIY ESP32 thermostat to replace a Nest: small touch screen,
Bluetooth room sensors and Home Assistant integration. Powered from 24 VAC
through a real C wire only (no power stealing); a companion furnace adapter
for houses without C is deferred to v2. Silent solid-state (MOSFET) outputs
with a hardware heat/cool lockout, plus an external mechanical low-limit at
the furnace for freeze protection.

Status: **requirements and architecture**. Nothing has been built or tested.

- [Requirements](docs/requirements.md)
- [Architecture (draft)](docs/architecture.md)
- [Power architecture](docs/power-architecture.md), [bench plan](docs/bench-plan.md)
- [Control spec](docs/control-spec.md), [UX direction](docs/ux-direction.md)

Work is tracked in GitHub issues. Physical work (ordering parts, fabrication,
energising a prototype, connecting to the furnace) happens only with explicit
approval for each step; a merged design is not a tested device.
