# Soft-start

A part of the ESPHome power controller
([`esphome/power_controller.yaml`](../../esphome/power_controller.yaml)), on top of the
[PI](pi.md). It keeps a heater on its lowest power where more only makes the room overshoot.

## When

```mermaid
flowchart TD
  stop["Thermostat stops above<br/>target + overrun,<br/>on the target the run<br/>started with"] --> mark["overshot"]
  mark --> start["Next start"]
  start --> soft["Soft for N minutes:<br/>request ≤ limit"]
  soft --> rel{"8 min heating and<br/>still ≥ 1 °C below?"}
  rel -- yes --> pi["Plain PI"]
  rel -- no --> soft
  top["Heating and room above<br/>stop point − 0.5 °C"] --> cap["request ≤ limit"]
```

- **After an overshoot.** The thermostat stopped because the room went above target +
  overrun, on the target the run started with. A stop because you lowered the target during
  the run does not count: the next start is a normal one. A run that overshoots on its own
  target does count, also when it came in hot: a diesel heater ignites on its highest level
  whatever is asked, so a fast room can overshoot before the request ever reaches the lowest
  power. The next start then asks at most `power_softstart_limit` (10 % by default, the
  lowest level of most heaters) for `Heater Softstart` minutes. The room just showed it needs
  little; starting at full power would overshoot again.
- **It lets go when the lowest power is not enough.** After 8 minutes of heating (past
  ignition and warm-up), with the room still 1 °C or more below target, the soft-start ends
  and the PI takes over. Without this, a cold night can keep the heater on its lowest power
  while the room drops further.
- **Near the stop point.** The thermostat stops at target + overrun (14 + 1.5 = 15.5 °C).
  While heating and the room is above that minus 0.5 °C (15 °C), the request is at most the
  limit too, so the heater reaches the stop point on its lowest power instead of hot.
- **A new target forgets the overshoot.**
- **The integral does not wind up against the limit:** while soft, the PI gets the limit as
  what the heater can deliver (see anti-windup on the [PI page](pi.md)).

`Heater Softstart` 0 (the default) switches all of it off.

## An example

Target 14 °C, overrun 1.5 (stop at 15.5 °C), deadband 0.5 (start at 13.5 °C), soft-start 30
minutes. Drawn to show the rules, not measured.

```mermaid
xychart-beta
  title "Room (°C)"
  x-axis "minutes" [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120]
  y-axis "°C" 12 --> 16
  line [12.5, 13.6, 14.6, 15.2, 15.6, 15.0, 14.2, 13.5, 13.8, 14.1, 14.4, 14.6, 14.7]
```

```mermaid
xychart-beta
  title "Request (%)"
  x-axis "minutes" [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120]
  y-axis "%" 0 --> 50
  bar [40, 25, 18, 10, 0, 0, 0, 10, 10, 10, 10, 12, 12]
```

- **0-30 min:** the PI warms the room. Above 15 °C (stop point − 0.5) the request drops to
  10 %, so the heater nears the stop point on its lowest level.
- **40 min:** the room passes 15.5 °C on the target the run started with, the thermostat
  stops: an overshoot.
- **70 min:** at 13.5 °C the heater starts again, soft: at most 10 % for 30 minutes. The room
  just showed it needs little.
- **100 min on:** the soft-start is over and the PI asks what the room needs. Had the room
  still been 1 °C or more below target after 8 minutes, the soft-start would have ended
  there.

## Where it comes from

A private set of algorithms for a diesel heater in a camper (2025-2026) used this as a
"latch" with a soft-start after it. There the timer started as soon as the room fell below
target + overrun, so a long pause could use it up before the heater started again; here it
starts at the next start.
