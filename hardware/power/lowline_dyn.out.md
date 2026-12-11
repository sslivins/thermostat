Loads: full envelope 3.315 W; after hardware shed (backlight off, charge paused, TX unchanged) 2.019 W; shed + TX15 1.612 W.

## Abrupt sag 24 VAC (0.5 ohm) -> 17.5 VAC (5 ohm source), worst of 12 sag phases, 50/60 Hz, C -20 %, R_S +5 %

| C fit | V_LL | Shed | V_bus min after sag | margin to PF max 13.91 V |
|---|---|---|---|---|
| 330 uF | none (firmware only) | - | 6.60 V | -7.31 V |
| 330 uF | 16.0 V | backlight + charge | 13.81 V | -0.10 V |
| 330 uF | 17.0 V | backlight + charge | 14.36 V | +0.45 V |
| 330 uF | 18.0 V | backlight + charge | 14.70 V | +0.79 V |
| 560 uF | none (firmware only) | - | 9.47 V | -4.44 V |
| 560 uF | 16.0 V | backlight + charge | 14.72 V | +0.81 V |
| 560 uF | 17.0 V | backlight + charge | 15.51 V | +1.60 V |
| 560 uF | 18.0 V | backlight + charge | 15.51 V | +1.60 V |

## Steady state at 17.5 VAC (5 ohm), hardware shed held, TX at the 21 dBm envelope

- 330 uF: V_bus min 14.70 V (TX 21 dBm), 16.26 V (TX15)
- 560 uF: V_bus min 15.51 V (TX 21 dBm), 16.89 V (TX15)

## Start-up at 17.5 VAC from 0 V with reset defaults (backlight off, charge paused, radio off)

- 330 uF: rail 1.044 W, settled V_bus min 18.36 V
- 560 uF: rail 1.044 W, settled V_bus min 18.77 V

## Supply at which the full-load state reaches the top of the V_LL band (19.05 V): below this the hardware shed may act

- 330 uF: full envelope needs >= 22.2 VAC (5 ohm source) / 20.9 VAC (0.5 ohm); TX15 + charge on + backlight 140 mA: 21.5 VAC (5 ohm)
- 560 uF: full envelope needs >= 21.6 VAC (5 ohm source) / 20.2 VAC (0.5 ohm); TX15 + charge on + backlight 140 mA: 21.0 VAC (5 ohm)
