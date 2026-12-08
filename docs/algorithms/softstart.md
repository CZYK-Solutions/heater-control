# Soft-start

A part of the ESPHome power controller
([`esphome/power_controller.yaml`](../../esphome/power_controller.yaml)), on top of the
[PI](pi.md). It keeps a heater on its lowest power where more only makes the room overshoot.

## When

```mermaid
flowchart TD
  stop["Thermostat stops:<br/>room above target + overrun"] --> mark["overshot"]
  mark --> start["Next start"]
  start --> soft["Soft for N minutes:<br/>request ≤ limit"]
  soft --> rel{"8 min heating and<br/>still ≥ 1 °C below?"}
  rel -- yes --> pi["Plain PI"]
  rel -- no --> soft
  top["Heating and room above<br/>stop point − 0.5 °C"] --> cap["request ≤ limit"]
```

- **After an overshoot.** The thermostat stopped because the room went above target +
  overrun. The next start then asks at most `power_softstart_limit` (10 % by default, the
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

## Where it comes from

A private set of algorithms for a diesel heater in a camper (2025-2026) used this as a
"latch" with a soft-start after it. There the timer started as soon as the room fell below
target + overrun, so a long pause could use it up before the heater started again; here it
starts at the next start.
