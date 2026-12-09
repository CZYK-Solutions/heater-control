# ESPHome layer

For a heater with its own ESP. The thermostat runs on the device, so the heater keeps
regulating when Home Assistant or wifi is down.

`thermostat.yaml` is a package, not a device. It knows nothing about a specific heater: a
driver brings the heater, your own config brings the board and wifi.

## What is in the package

| Id | What |
| --- | --- |
| `heater_thermostat` | a `thermostat` climate entity: target, deadband, minimum run and off times |
| `run_heat_control` | the control loop, called when the thermostat starts heating and when the target changes |
| `heater_setpoint_control` | the setpoint controller: passes the target to the heater, which regulates itself |
| `heater_fallback_temperature` | port for the heater's own room sensor, used when the main sensor drops out |
| `heater_thermostat_turns_off` | global, `true` by default: idle or off switches the heater off. Set it to `false` while on Manual, so the heater is left alone |

## What a driver brings

The scripts of the [contract](../docs/contract.md):

| Script | Used for |
| --- | --- |
| `heater_turn_off` | the thermostat is satisfied or switched off |
| `heater_set_temperature(temperature: float)` | the setpoint controller; only sends on a change |
| `heater_set_power(percentage: int)` | a power controller |

A driver that has no use for one of them still defines it, empty.

## Use

```yaml
substitutions:
  sensor: my_room_temperature   # id of your room sensor
  heat_overrun: "1.5"
  heat_deadband: "0.5"

packages:
  driver: !include my-heater-driver.yaml
  thermostat:
    url: https://github.com/CZYK-Solutions/heater-control
    files: [esphome/thermostat.yaml]
    ref: main

sensor:
  # Optional: the heater's own room sensor as fallback.
  - id: !extend heater_fallback_temperature
    lambda: return id(my_heater_room_temperature).state;
```

Without `sensor` the thermostat regulates on `heater_fallback_temperature`.

## Two kinds of controller

- **Setpoint controller**, in this package. The heater gets the target in °C and does the
  rest. This is all a modulating boiler, a heat pump or a heater with its own thermostat
  needs: a thin driver that fills in `heater_set_temperature`.
- **Power controller**, a second package. It sets `heater_setpoint_control_enabled` to
  `false`, extends `run_heat_control`, and calls `heater_set_power` with a percentage. It can
  still hand over to the heater with `heater_setpoint_control`.
  `power_controller.yaml` is a ready one; see [Power controller](#power-controller).

```yaml
globals:
  - id: !extend heater_setpoint_control_enabled
    initial_value: 'false'

script:
  - id: !extend run_heat_control
    then:
      - lambda: |-
          if (id(heater_thermostat).action != climate::CLIMATE_ACTION_HEATING) return;
          float error = id(heater_thermostat).target_temperature - id(heater_thermostat).current_temperature;
          id(heater_set_power).execute((int) clamp(error * 50.0f, 10.0f, 100.0f));
```

## Alternating between two levels

`alternating.yaml` is a second package, for a power controller on a heater with coarse
levels. Asked for 34 % on levels 0, 10 ... 100, it runs 40 % for part of each period and 30 %
for the rest, higher level first, so the average is 34 %. It calls the driver's
`heater_set_power` with exactly one level at a time, and only on a change.

```mermaid
---
config:
  themeVariables:
    xyChart:
      plotColorPalette: "#e0a93a, #1d3557"
---
xychart-beta
  title "Asked for 34 %, then 37 % (period 10 min)"
  x-axis "minute" [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]
  y-axis "power (%)" 0 --> 50
  bar [40, 40, 40, 40, 30, 30, 30, 30, 30, 30, 40, 40, 40, 40, 40, 40, 40, 30, 30, 30]
  line [34, 34, 34, 34, 34, 34, 34, 34, 34, 34, 37, 37, 37, 37, 37, 37, 37, 37, 37, 37]
```

The bars are the level the driver gets, the line is the request.

It needs the driver's levels in the global `heater_levels` (see the
[contract](../docs/contract.md)). A stepless driver states `{0, 100}`; then the request is passed on as it is.

0 % does not mean off: with `alternating_allow_off: "false"` the heater runs its lowest level.
To switch off, call `heater_alternating_stop` and then `heater_turn_off`.

A period starts at the first request. The split is fixed at that moment, from the request
then, so it does not jitter within a period; a new request counts from the next period. A
controller that wants it sooner (the room drops fast, a fan speeds up) calls
`heater_alternating_restart`. A limit works straight away: no level above it, also halfway
through a period. A controller that calls `heater_alternate` every few seconds sets the pace;
otherwise the package ticks every 5 s by itself.

```mermaid
flowchart LR
  req["heater_alternate(34)"] --> run{"Period<br/>running?"}
  run -- "no, ended,<br/>or restart called" --> split["New period:<br/>40 % for 4 min,<br/>then 30 % for 6 min"]
  run -- yes --> keep["Keep the split"]
  split --> lim{"Level above<br/>the limit?"}
  keep --> lim
  lim -- yes --> low["Highest level at<br/>or below the limit"]
  lim -- no --> now["Level for<br/>this moment"]
  low --> set["heater_set_power(level)<br/>only on a change"]
  now --> set
```

| Id | What |
| --- | --- |
| `heater_alternate(percentage: float)` | start or change the request; safe to call every tick |
| `heater_alternating_restart` | start a new period now, with the request at that moment |
| `heater_alternating_set_limit(percentage: float)` | at most this, straight away: a power limit or a burner guard; 100 lifts it |
| `heater_alternating_stop` | stop; call it before `heater_turn_off` or before calling `heater_set_power` yourself |

| Substitution | Default | What |
| --- | --- | --- |
| `alternating_period_seconds` | `600` | one period: the high level, then the low level |
| `alternating_min_seconds` | `60` | a shorter part is not run, the heater stays on one level |
| `alternating_allow_off` | `false` | `true` alternates with off below the lowest level (an electric heater on a relay); keep `false` for a heater that should not start often, such as a diesel heater |

```yaml
packages:
  driver: !include my-heater-driver.yaml
  thermostat:
    url: https://github.com/CZYK-Solutions/heater-control
    files: [esphome/thermostat.yaml, esphome/alternating.yaml]
    ref: main

script:
  - id: !extend run_heat_control
    then:
      - lambda: |-
          if (id(heater_thermostat).action != climate::CLIMATE_ACTION_HEATING) {
            id(heater_alternating_stop).execute();
            return;
          }
          float error = id(heater_thermostat).target_temperature - id(heater_thermostat).current_temperature;
          id(heater_alternate).execute(clamp(error * 50.0f, 10.0f, 100.0f));
```

## Power controller

`power_controller.yaml` is a ready power controller: it turns the error (target minus room)
into a power request with a proportional and an integral part (PI), and hands it to
alternating. Include it together with `alternating.yaml`. It switches the setpoint controller
off and runs every 5 s.

Why: a heater that regulates itself can do it crudely. The one we measured reads its own
sensor in whole degrees, sets its level only from how far it is below target right now (a P
term without an I term), switches off at the target instead of turning down, and ignites
again 2 °C lower. When its lowest level is more than the room needs, it ignites again and
again; when it is not enough, it warms up slowly and stays below the target. This controller
reaches the target quickly and holds it. When even the lowest level is too much it still has
to stop now and then, but it stays on that level longer, so it ignites less often. The whole
story, with a night of measurements against this controller:
[What a Vevor 8 kW diesel heater taught me about writing a heating algorithm](https://solutions.czyk.nl/articles/vevor-8kw-diesel-heater-algorithm/).

What it adds over letting the heater regulate itself:

- **Your own room sensor.** The heater runs on power, so it follows the `sensor` you give the
  thermostat, not the sensor inside the heater. Yours can sit where it matters in the room,
  with finer steps and a faster response.
- **A wider range.** The thermostat can hold targets the heater itself refuses. A heater with
  a minimum of 8 °C can keep a space at 2 °C as a frost guard, which saves energy (diesel, or
  power for an electric heater).
- **No error left over.** The integral part keeps adding power while the room stays below
  target, where a heater with only a proportional rule settles too low.

```mermaid
flowchart TD
  t["Every 5 s:<br/>heating?"] -- yes --> iadj["heater_power_integral_adjust<br/>(your own integral)"]
  iadj --> pi["PI: Kp × error<br/>+ integral"]
  t -- no --> nan["request = NAN"]
  pi --> adj["heater_power_adjust<br/>(your own steps)"]
  nan --> adj
  adj --> q{"request<br/>NAN?"}
  q -- yes --> stop["leave the heater:<br/>alternating stops"]
  q -- "no, alternating" --> alt["heater_alternate(%)"]
  q -- "no, nearest" --> near["heater_set_power(%)"]
  alt --> drv["Driver"]
  near --> drv
```

| Substitution | Default | What |
| --- | --- | --- |
| `power_kp` | `20` | % of power per °C below target |
| `power_ki` | `1` | % added per minute, per °C below target |
| `power_min` | `0` | the request never goes below this while heating; 0 lets alternating pick the lowest level |
| `power_interval` | `5s` | how often the controller runs |
| `power_builtin` | `true` | `false` skips the PI: your own algorithm fills the request |
| `power_resend` | `true` | send the level every tick, not only on a change, so a missed command or a heater that stopped by itself gets it again |
| `power_softstart_limit` | `10` | the highest request during a soft-start; best the heater's lowest level |

Two settings show up as numbers in Home Assistant, both 0 (off) by default:

| Number | What |
| --- | --- |
| `Heater PI Horizon (min)` | how far the integral looks ahead: it adds up the predicted error, so a room that warms fast overshoots less ([PI page](../docs/algorithms/pi.md#looking-ahead)) |
| `Heater Softstart (min)` | after an overshoot, the next start asks at most `power_softstart_limit` for this long, and so does every tick near the top of the band ([soft-start](../docs/algorithms/softstart.md)) |

The diagnostic sensors `Heater PI Integral` (%), `Heater PI Integral Error` (°C) and
`Heater PI Slope` (°C/h) show what the PI remembers, what it added up and how fast the room
warms.

```yaml
substitutions:
  sensor: my_room_temperature

packages:
  driver: !include my-heater-driver.yaml
  heater-control:
    url: https://github.com/CZYK-Solutions/heater-control
    files: [esphome/thermostat.yaml, esphome/alternating.yaml, esphome/power_controller.yaml]
    ref: main
```

It is deliberately simple. Extend it with your own steps: every tick the request lands in the
global `heater_power_request` (%), then the script `heater_power_adjust` runs, then the
request goes out. A step of your own changes the request there:

```yaml
script:
  - id: !extend heater_power_adjust
    then:
      - lambda: |-
          if (!id(heater_power_heating)) return;
          // Far below target: full power.
          float error = id(heater_thermostat).target_temperature - id(heater_thermostat).current_temperature;
          if (error > 3.0f) id(heater_power_request) = 100.0f;
```

### Your own integral

The integral part is where a PI is most often tuned: when to let it grow, and how fast. To try
your own without touching the controller, change what the integral adds up. Every tick while
the PI heats, the error lands in `heater_power_error` (°C), the minutes since the last tick
in `heater_power_minutes` and the room's slope in `heater_power_slope` (°C per minute), the
script `heater_power_integral_adjust` runs, and then the PI step adds
`ki × heater_power_integral_error × minutes` to the integral. By default
`heater_power_integral_error` is NAN: the step then uses the error, or the predicted error when
`Heater PI Horizon` is above 0. The proportional part always uses the error itself.

```yaml
script:
  - id: !extend heater_power_integral_adjust
    then:
      - lambda: |-
          // Only let the integral grow within 1 °C of the target.
          if (fabsf(id(heater_power_error)) > 1.0f) id(heater_power_integral_error) = 0.0f;
```

The integral does not grow while the request already reaches what the heater can deliver
now: the driver reports that in the sensor `heater_power_available` (%, 100 normally, lower
while its thermal guard holds the burner back). A driver that cannot tell leaves it unknown,
and then only the 0-100 % bounds apply.

You can also set `heater_power_integral` itself there, for example to start it at the power
the room needed last time. An idea that works out can then move into the shared step, with
its own spec and test cases (see [the PI page](../docs/algorithms/pi.md)).

### Your own algorithm

With `power_builtin: "false"` the PI is skipped and your algorithm fills the request in
`heater_power_adjust`. The package keeps the rest: one tick, the limit, and getting the
request to the heater. The port runs every tick, also when the thermostat does not heat, so
your algorithm can act on that too. Per tick it can set:

| Global | Default each tick | What |
| --- | --- | --- |
| `heater_power_request` | PI result, or NAN | the power in %; NAN leaves the heater alone (manual mode, a start-up delay, your own off) |
| `heater_power_delivery` | `0` | `0` alternating (split over two levels), `1` nearest (`heater_set_power` with the request, the driver picks its nearest level) |
| `heater_power_limit` | `100` | at most this %, for both deliveries (a burner guard, a power budget) |
| `heater_power_hold` | `false` | `true` does nothing at all this tick and keeps what runs, also the alternating period (a few seconds of waiting after a target change) |

`heater_power_heating` says whether the thermostat heats. After the request went out,
`heater_power_level` holds what the driver got (-1: nothing) and the script
`heater_power_delivered` runs, for your own sensors and logs. Switching to nearest or to NAN
stops alternating by itself.

```yaml
substitutions:
  power_builtin: "false"

script:
  - id: !extend heater_power_adjust
    then:
      - lambda: |-
          if (!id(heater_power_heating)) return;
          float error = id(heater_thermostat).target_temperature - id(heater_thermostat).current_temperature;
          id(heater_power_request) = clamp(30.0f + 25.0f * error, 10.0f, 100.0f);
          id(heater_power_delivery) = 1;  // nearest
          id(heater_power_limit) = id(my_burner_limit);
```

Do not extend `run_heat_control` next to this package and do not add an interval of your
own: then two controllers send power. Or leave this package out and write your own controller
on `run_heat_control`, as in the example under alternating above. The diagnostic sensor
`Heater Power Request` shows what the controller asks.

## Implementations

| Heater | Repository |
| --- | --- |
| Vevor diesel heater over BLE | [esphome-diesel-heater-climate](https://github.com/CZYK-Solutions/esphome-diesel-heater-climate): this thermostat on top of the [BLE driver](https://github.com/CZYK-Solutions/esphome-vevor-diesel-heater-ble) |
