# PI controller

The simplest controller in heater-control: it turns how far the room is below its target
into a power request in %, following the [contract](../contract.md). The driver decides how
that power is made (a level, alternating between two levels, a modulating burner).

This page describes the algorithm on its own, without sensors or entities, so the ESPHome
and Home Assistant versions can be checked against the same description. The ESPHome version
is [`esphome/heater_pi.h`](../../esphome/heater_pi.h), called by
[`esphome/power_controller.yaml`](../../esphome/power_controller.yaml).

## One step

The controller runs in ticks. Each tick is one step:

```mermaid
flowchart TD
  in["error e = target − room<br/>dt = minutes since last tick"] --> act{"Active?"}
  act -- no --> off["I = 0<br/>request: none"]
  act -- yes --> sat{"kp · e + I ≥ available<br/>and ei > 0?"}
  sat -- yes --> keep["I stays"]
  sat -- no --> i["I = I + ki · ei · dt<br/>ei = e − slope · horizon<br/>unless a setup passes its own"]
  keep --> cl["I = clamp(I, 0, 100)"]
  i --> cl
  cl --> p
  p["request = clamp(kp · e + I, min, 100)"]
```

- **Input:** the error `e` in °C (target minus room temperature), the time `dt` in minutes
  since the previous step, and whether the controller is active.
- **Optional input:** the integral error `ei` in °C, what the integral adds up. Left out, it
  is the error `e`. A setup can pass something else to try its own integral without changing
  the controller; see [Trying your own integral](#trying-your-own-integral).
- **Optional input:** what the heater can deliver now, `available` in %, as its driver reports
  it: 100 normally, lower while a guard of the driver holds it back, 0 while the heater runs
  its own start (ignition) and follows no request. Left out, it is unknown.
- **Optional input:** the room's `slope` in °C per minute and a `horizon` in minutes. With
  both, and a horizon above 0, `ei` is the predicted error `e − slope · horizon`; see
  [Looking ahead](#looking-ahead). Left out, or horizon 0, `ei` is `e`.
- **State:** the integral `I` in %. That is all it remembers.
- **Not active, or no room temperature:** `I` goes back to 0 and there is no request. What
  "no request" means is up to the runtime: in ESPHome the request is `NAN` and the heater is
  left alone; in Home Assistant the request is switched off.
- **Active:** the integral grows by `ki · ei · dt` and stays between 0 and 100 % (the integral
  alone never asks for less than nothing or more than everything). Anti-windup: while the
  request `kp · e + I` already reaches `available` and `ei` is positive, the integral does not
  grow, because the heater cannot give more anyway; it may still shrink. Without this, the
  integral fills up during a long warm-up at full power or under a guard, and the room
  overshoots afterwards. The request is
  `kp · e + I`, kept between `min` and 100 %.
- **First step:** `dt` is 0, so the integral does not change on the step that starts it.

The proportional part reacts to how far off the room is now. The integral part adds up the
time spent below target, so a room that needs, say, 30 % settles at the target instead of
just under it.

## Parameters

| Parameter | Unit | ESPHome default | Meaning |
| --- | --- | --- | --- |
| `kp` | % per °C | 20 | Power per degree below target. At 5 °C below, the request is full. |
| `ki` | % per °C per minute | 1 | How fast the integral grows per degree below target. |
| `min` | % | 0 | Lowest request while active. 0 lets the driver pick its lowest level. |
| tick | time | 5 s | How often a step runs. `dt` follows from it. |
| `horizon` | minutes | 0 (number `Heater PI Horizon`) | How far the integral looks ahead. 0 is off. |

"Active" is decided around the algorithm, not in it. In ESPHome it is: the thermostat is in
Heat, its action is Heating, and the room temperature is known.

## Examples

With `kp` 20, `ki` 1 and `min` 0. These and more are the test cases in
[`tests/pi.yaml`](../../tests/pi.yaml); [`tests/pi_reference.py`](../../tests/pi_reference.py)
is a reference version of the step in Python that runs them, on every pull request.
The ESPHome step is [`esphome/heater_pi.h`](../../esphome/heater_pi.h); the same check runs it
against these cases, and CI also compiles the packages for the host platform. The Home
Assistant step is the macro `heater_pi_step` in
[`homeassistant/custom_templates/heater_pi.jinja`](../../homeassistant/custom_templates/heater_pi.jinja),
checked against the same cases.

| # | `I` before | `e` (°C) | `dt` (min) | Active | `I` after | Request (%) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 1.0 | 0 | yes | 0 | 20 |
| 2 | 10 | 0.5 | 1 | yes | 10.5 | 20.5 |
| 3 | 0 | 6.0 | 1 | yes | 6 | 100 (capped) |
| 4 | 0.5 | −1.0 | 1 | yes | 0 | 0 |
| 5 | 40 | 2.0 | 1 | no | 0 | none |

## Trying your own integral

When the integral grows, and how fast, is the part most worth tuning. A room that warms up
fast fills the integral while it is still far below target, and then overshoots. Instead of
changing the shared step for every idea, a setup passes its own integral error `ei`:

- in ESPHome, set the global `heater_power_integral_error` in the script
  `heater_power_integral_adjust` (see [the ESPHome README](../../esphome/README.md));
- in Home Assistant, pass `integral_error` to `heater_pi_step`.

The proportional part keeps using `e`. With `ei` left out, nothing changes. An idea that
proves itself in a real setup moves into this page, with test cases, and then into both
kernels. The cases for `ei` itself are in [`tests/pi.yaml`](../../tests/pi.yaml).

| # | `I` before | `e` (°C) | `ei` (°C) | `dt` (min) | `I` after | Request (%) |
| --- | --- | --- | --- | --- | --- | --- |
| 6 | 10 | 2.0 | 0.5 | 1 | 10.5 | 50.5 |
| 7 | 10 | 1.0 | −1.0 | 2 | 8 | 28 |

## Looking ahead

A room that warms fast fills the integral while it is still below target, and overshoots once
it gets there. With a horizon the integral adds up where the room will be, not where it is:
`ei = e − slope · horizon`, with `slope` how fast the room warms (°C per minute). Warming fast,
the predicted error turns small or negative before the target, so the integral stops growing
or shrinks in time. A room stuck below target has slope 0 and fills the integral as usual. A
room that cools fills it faster. The proportional part keeps using `e`.

In ESPHome the slope is a line through the room readings of the last 5 minutes (0 until there
are 4 minutes since the start), shown as `Heater PI Slope`; the horizon is the number
`Heater PI Horizon`. In Home Assistant, pass `slope` and `horizon` to `heater_pi_step`, for
example from a derivative sensor of the room.

Tried on two setups before it moved here (December 2026): a diesel heater in a camper warmed
from 8.8 to 14 °C in 20 minutes with horizon 5 and peaked at 14.5 °C; two electric heaters in
a caravan went from 14.3 to 19 °C in 42 minutes without overshoot.

| # | `I` before | `e` (°C) | slope (°C/min) | horizon (min) | `dt` | `I` after | Request (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 8 | 10 | 2.0 | 0.3 | 5 | 1 | 10.5 | 50.5 |
| 9 | 10 | 1.0 | 0.4 | 5 | 1 | 9 | 29 |
| 10 | 10 | 1.0 | 0 | 5 | 1 | 11 | 31 |

## Home Assistant today

The controller in [`homeassistant/packages/heater.yaml`](../../homeassistant/packages/heater.yaml)
is the same idea but does not yet follow this page: `kp` is 50, the integral only grows
while the room is within 1 °C of the target, it steps once a minute and on a thermostat
change, it has no `min`, and it counts as active whenever the thermostat is in Heat. The macro
above already follows this page; the package moves onto it in a later step, once the
differences are settled.
