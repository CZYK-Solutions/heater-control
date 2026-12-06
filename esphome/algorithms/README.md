# Climate control algorithms

The algorithms that `algorithms.yaml` offers through the select `Heater Algorithm`.

## Overview

- `Vevor Temperature`: the heater regulates itself (`algorithm_vevor`); the chain below is skipped.
- `v1.1-lineair`: basic linear control on the temperature error (`climate_error`).
- `v1.2-boost`: linear, plus 100 % power on a large error (`> 2.0 °C`).
- `v1.3-curve`: boost, plus an adjustable power curve for a sharper or softer response.
- `v1.4-reduce_error`: curve, plus a `supplement` (extra power) that grows over time to push the error back.
- `v2.1-stabilize`: stabilising and diagnostics, with the softstart as the last limiter.
- `v2.2-sofstart`: reduce_error, plus a temporary power limit after idle or overrun to limit overshoot.
- `v2.3-dither`: reduce_error, plus alternating between two power levels around a learned base, from the moment the target is reached.
- `v2.4-sofstart`: dither, plus the softstart of v2.2 as the last limiter.

`v1.x` is about reaching the target (more power when needed). `v2.x` is about holding it
(calmer behaviour, less swinging and overshoot).

## The chain

1. `run_heat_control` runs every 5 seconds.
2. Nothing happens in the first 60 seconds after boot, and for 5 seconds after a target change.
3. The selected mode computes `proposed_power`.
4. The result is limited to `10 %..100 %`.
5. The thermal guard (`thermal_guard.yaml`) limits the power on the burner temperature: above
   `Climate Thermal Guard Start` (260 °C) it slides down to `Climate Thermal Guard Hard Power`
   (50 %) at `Climate Thermal Guard Hard` (270 °C). After that the limit rises again by
   6 % per minute. The heater itself shuts down around 280 °C with error code 5 (overheating).
6. On `OFF` or `IDLE` the heater is switched off; otherwise the power is set with
   `heater_set_power`.

With `Heater Control Enabled` off (manual, see `manual.yaml`) the chain above is skipped and
only the thermal guard keeps watching. `Heater Manual Power` and `Heater Manual Level` (1 to
10) then operate the heater by hand.

Labels and their scripts:

| Label | Script |
| --- | --- |
| `v1.1-lineair` | `algorithm_climate_v1_1_compute` |
| `v1.2-boost` | `algorithm_climate_v1_2_compute` |
| `v1.3-curve` | `algorithm_climate_v1_3_compute` |
| `v1.4-reduce_error` | `algorithm_climate_v1_4_compute` |
| `v2.1-stabilize` | `algorithm_climate_v2_1_compute` |
| `v2.2-sofstart` | `algorithm_climate_v2_2_compute` |
| `v2.3-dither` | `algorithm_climate_v2_3_compute` |
| `v2.4-sofstart` | `algorithm_climate_v2_4_compute` |

## Per algorithm

### v1.1-lineair

- `proposed_power = round(climate_error * 10)`.
- Simple and predictable, no compensation.

### v1.2-boost

- Builds on `v1.1-lineair`.
- With `climate_error > 2.0 °C`: straight to `100 %`.
- Warms up faster from far below the target.

### v1.3-curve

- Builds on `v1.2-boost`.
- Applies a non-linear curve with `ClimateV1.3 Power Curve Factor`.
- Fine control on a small error, a sharper response on a larger one.

### v1.4-reduce_error

- Builds on `v1.3-curve`.
- Adds `ClimateV1.4 Supplemental Power`, which builds up and down over time.
- `ClimateV1.4 Supplemental Power Start After (min)` sets when the build-up starts.
- Reaches the target after all when the system stays behind for too long.

### v2.1-stabilize

- Builds on `v1.4-reduce_error` and uses `v2.2-sofstart` as the last safety clamp.
- Applies adaptive `min/max` power caps, based on the behaviour around the target.
- On oscillation (crossings above and below the target) it lowers the caps step by step.
- Long below the target raises min and max; long above lowers them.
- Keeps rolling window statistics (`Climate V2.1 Power Min/Max (window)`).
- Settings: `Climate V2.1 Adjust Step (%)`, `Climate V2.1 Hold Time (min)`,
  `Climate V2.1 Min Gap (%)`, `Climate V2.1 Stats Window (min)`.

### v2.2-sofstart

- Builds on `v1.4-reduce_error`.
- `ClimateV2.2 Sofstart Duration (min)` holds a limit of `10 %` for a while after certain
  idle and overrun situations.
- A calmer restart, less overshoot and swinging.
- While the softstart is active, v2.1 does not fill its average window: the proposals are
  then not what the heater burns and would blow up the minimum cap.

### v2.3-dither

- Builds on `v1.4-reduce_error`. v2.1 runs along, but only for its average; its caps are not
  applied (and no softstart; that is in `v2.4-sofstart`).
- The heater burns in steps of 10 % (level 1, 2, ...). When the need is in between (say
  13 %), the chain swings slowly: long on level 1, then long on level 2.
- From the moment the room first reaches the target (the zones reset on a target or mode
  change), and as long as the error stays within `Climate V2.3 Dither Max Error`, v2.3 takes
  over. The default is 3 °C, so the dither keeps steering; with the earlier 0.6 °C it handed
  control back to v1.4 on every swing, which then corrected too hard.
- The base is what the room needs, as v2.3 learned it: adjusted every period with
  `Climate V2.3 Dither Trim` (%/°C per period) times the error.
- Starting point (seed) on takeover: the average power the chain really set in the last
  `Climate V2.3 Dither Seed Window (min)` (default 10) before the takeover, without the
  warm-up time or burner off. The softstart of v2.4 counts: it stops early when 10 % is not
  enough, so what it held is a fair lower bound. Only when that window is less than half
  full does it fall back on the stored base (scaled to target minus outside) or the v2.1
  average, limited to `Climate V2.3 Dither Seed Max`. Reason: after a cold start v1.4 held
  the room at about 67 %, the scaled base seeded 10 % and the room dropped 3 °C before the
  trim caught up.
- From the seed until the room first drops below the target, the base above the target also
  falls by `Climate V2.3 Dither Seed Decay` (%/min, default 3), against a seed that is too
  high right after warming up. Never lowered below the target: there trim and gain only push
  the power up. After that first dip only the trim regulates. Diagnostic:
  `Climate V2.3 Dither Seed`.
- Target = base + `Climate V2.3 Dither Gain` (%/°C) times the error. That target is divided
  per `Climate V2.3 Dither Period` over the two levels around it (13 % becomes 30 % of the
  period on level 2 and 70 % on level 1), higher level first.
- Catch-up: when the room is 0.5 °C or more below the target and did not get warmer in the
  last period, the base moves halfway to the v1.4 proposal. Not when the room is already
  recovering: after a long softstart v1.4 can be wound up (boost and supplement). One night
  the catch-up pulled the base from 70 % to 100 % this way, while 10 to 20 % was enough.
- Fan feed-forward (`Climate V2.3 Fan Feedforward` per fan level above the minimum) only
  counts when the room is on or below the target; above it the extra cooling is welcome and
  the heater does not speed up.
- In `v2.4-sofstart`, v2.3 does not dither during the softstart or just below the latch
  boundary.
- Diagnostic: `Climate V2.3 Dither Target` (empty when v2.3 does not step in).

### v2.4-sofstart

- Builds on `v2.3-dither`.
- The same softstart as `v2.2-sofstart` (same setting `ClimateV2.2 Sofstart Duration (min)`),
  now as the last step behind the dither.
- The softstart stops early when 10 % is clearly not enough: the burner has burnt for
  8 minutes and the room is still 1 °C or more below the target. Then the dither takes over.
  Reason (target 14 °C, outside -1.7 °C): the softstart held 10 % for 30 minutes while the
  room dropped to 11.5 °C, followed by boost and overshoot up to the latch, every cycle again.

## Diagnostics

The algorithms publish diagnostic `Proposed Power` sensors (disabled by default) for
analysis in Home Assistant.
