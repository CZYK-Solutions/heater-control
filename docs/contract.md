# The heater contract

Status: draft, version 0.

The contract is the line between the generic layer and one heater. Above it are the
thermostat, the controller and the safety list. Below it is a driver that knows one kind of
heater. Neither side looks past the line.

## In short

- The controller **asks**: on, off, and a power from 0 to 100 %.
- The driver **decides how**: the nearest level, alternating between two levels, or stepless.
- The driver **reports**: its maximum power, what it delivers now, and a fault.
- A driver **may offer more**: its own temperature control, a burner temperature, a fuel
  counter.

```mermaid
sequenceDiagram
  participant C as Controller
  participant D as Driver
  participant H as Heater
  C->>D: turn on
  C->>D: set power 34 %
  D->>H: level 3 (nearest), or levels 4 and 3 (alternating)
  D-->>C: max power, power now, running, fault
  C->>D: set power 34 % (again, a few seconds later)
  Note over D: no change, nothing sent
  C->>D: turn off
  D->>H: stop, with its own shutdown routine
```

## Where the target goes

A target temperature and a power request are two different things, at two different places:

| From | To | What |
| --- | --- | --- |
| thermostat | controller | a target in °C |
| controller | driver | a power request in % |

The thermostat holds the target, the presets and on or off. The controller compares the
target with the room temperature, its slope and the heat loss, and turns that into a
percentage. The heater never needs to know the target.

There are two kinds of controller, and they share everything above them:

| Controller | Sends | For |
| --- | --- | --- |
| power controller | a power request in % | a heater that only knows levels or power |
| setpoint controller | the target in °C | a heater that regulates itself: a modulating boiler, a heat pump, a heater with its own thermostat |

The setpoint controller is the thinnest one there is: it passes the target on. Its driver
only has to accept a temperature.

## What the controller asks

| Request | Meaning |
| --- | --- |
| turn on | the heater may heat; power follows |
| turn off | the heater stops, including its own shutdown routine |
| set power, 0 to 100 % | the share of the maximum power wanted from now on |

100 % is everything the heater, or the group of heaters, can deliver. 0 % with the heater on
means the lowest the driver can hold; off is a separate request, because many heaters have a
start and stop routine that should not run on every small change.

The setpoint controller asks one thing more:

| Request | Meaning |
| --- | --- |
| set temperature, in °C | the heater heats to this target by itself, and switches on if needed |

The controller may repeat a request every few seconds. The driver only sends it to the
heater when it changed.

In ESPHome these are the scripts `heater_turn_on`, `heater_turn_off`,
`heater_set_power(percentage)` and `heater_set_temperature(temperature)`.

## How the driver delivers it

The driver is free to choose, as long as the average over its period matches the request as
well as the heater allows:

- **Nearest level.** A heater with ten levels turns 34 % into level 3.
- **Alternating.** Asked for 34 %, the driver runs level 4 for part of a period and level 3
  for the rest, higher level first. This is what makes a heater with coarse levels hold a
  temperature without slow swings.
- **Stepless.** A heater that modulates just follows.

Alternating is a shared building block per runtime, so a driver only needs to give one level:

- **Home Assistant**: the driver blueprint, with delivery `alternating`.
- **ESPHome**: the package `esphome/alternating.yaml`. The controller calls
  `heater_alternate(percentage)` instead of `heater_set_power`; the package hands the driver
  exactly one of its levels at a time, so a driver that gives the nearest level is enough.

Rules for every driver:

- **A minimum time per level**, so relays and burners are spared. The controller may skip it
  when switching off or shedding power.
- **Only send a change.** A level that someone chose on the heater's own panel is not
  overwritten until the request changes.
- **Never above the request because of rounding** when the request comes from a power limit.

## What the driver reports

| Report | Unit | Used for |
| --- | --- | --- |
| maximum power | W | turning a percentage into watts: the heat loss model, a power limit |
| delivered power now | % or W | the heat loss model |
| power available now | % | what the heater can deliver now: 100 normally, lower while a guard of the driver holds it back (an overheating burner), 0 while the heater runs its own start and follows no request (a diesel heater igniting on its highest level). A controller stops its integral from winding up once its request reaches it |
| running | on or off | knowing a request was followed; a heater that warms up or cools down first |
| fault | text or code | the safety list and a notification |

A driver that cannot measure may estimate: the level it set times the power of that level.

In ESPHome a driver defines these ids, all of them, like the scripts: a report it cannot give
stays unknown (`NAN`, or an empty text). Mark them `internal: true` when Home Assistant
should not see them.

| Report | ESPHome | Unit |
| --- | --- | --- |
| maximum power | sensor `heater_max_power` | W |
| delivered power now | sensor `heater_power` | W |
| power available now | sensor `heater_power_available` | % |
| level now | sensor `heater_level` | the index in the levels, 0 is off |
| running | binary_sensor `heater_running` | on while it heats, also while it warms up |
| fault | text_sensor `heater_fault` | empty when there is none |

## How a driver states its levels

A driver states which levels it has, in % of the maximum power, level 0 first (off).
Alternating needs them: it has to know the two levels around a request. A controller may
use them, for example to stop its integral from winding up at the highest level, or to
think in levels; it does not have to.

- **Home Assistant**: the attribute `levels` of `sensor.{heater}_max_power`, next to `stages`
  for a driver on switches. See [In Home Assistant](#in-home-assistant).
- **ESPHome**: a global `heater_levels` of type `std::vector<float>`. A diesel heater with ten
  equal levels:

  ```yaml
  globals:
    - id: heater_levels
      type: std::vector<float>
      initial_value: '{0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100}'
  ```

  A driver whose levels change, for example because it learns their power, writes the global
  from a lambda. A stepless driver keeps it at `{0, 100}`: everything in between is possible.

## Several heaters as one

A group of heaters is one heater to the controller. Two electric heaters of 720 W and
1110 W are a heater of 1830 W with the levels 0, 39, 61 and 100 %.

```mermaid
---
config:
  themeVariables:
    xyChart:
      plotColorPalette: "#e0a93a"
---
xychart-beta
  title "Two heaters as one: four levels"
  x-axis ["off", "720 W on", "1110 W on", "both on"]
  y-axis "% of 1830 W" 0 --> 100
  bar [0, 39, 61, 100]
```

 The driver owns the
order: which heater is the first level, and that the new one goes on before the old one
goes off when both fit under the limit.

## A power limit

A power limit is a maximum percentage, set by something outside the controller: a shore
power limit, an energy saving mode. The driver delivers at most that, straight away, without
the minimum time per level.

## Optional capabilities

A driver says which of these it has; the generic layer works without them.

| Capability | What it adds |
| --- | --- |
| own temperature control | the heater takes a target in °C and regulates itself, so the setpoint controller can drive it. In ESPHome: `heater_set_temperature(temperature)` |
| burner or element temperature | a thermal guard that lowers the power before the heater trips. The guard lives in the driver, so every controller above it is protected; the driver caps `heater_set_power` and reports the cap as power available now |
| fuel counter | consumption, a tank estimate, cost |
| power measurement | the real power per heater, learned instead of typed in |

A boiler or heat pump that reaches a setpoint by itself is the first row taken to its end:
its driver has only that capability, and the setpoint controller is all it needs.

## Manual

On Manual the generic layer sends nothing. The panel on the heater works, and what someone
chose there stays. The safety list still applies; see the
[manual first](https://mcp.czyk.nl/solutions/ha-playbook/ha-manual-first/)
convention.

In ESPHome that includes the thermostat: while on Manual, set the global
`heater_thermostat_turns_off` to `false`, so idle or off no longer switches the heater off.

## In Home Assistant

Home Assistant works with states, not calls. So the contract in Home Assistant is a set of
entities with a role: the controller writes the requests into helpers, the driver reads them
and writes its reports into sensors. A helper keeps the last request across a restart, shows
on a dashboard, and lets the driver set the heater right again after a restart or when a device
comes back. Between changes a driver sends nothing, so a choice made on the device stands; only
the power limit may switch something off that someone switched on by hand.

`{heater}` is the concept the heater belongs to, as in the
[naming](https://mcp.czyk.nl/solutions/ha-playbook/ha-naming/)
convention: `living_room_heater`, `habitat_climate_heater`.

Requests, written by the controller:

| Role | Entity | Meaning |
| --- | --- | --- |
| on | `input_boolean.{heater}_request_on` | on: the heater may heat; off: the heater stops |
| power | `input_number.{heater}_power_request_percentage` | 0 to 100 %, the share of the maximum power |
| power limit | `sensor.{heater}_power_limit_percentage` | at most this, straight away; set by the setup, not by the controller |
| target | `input_number.{heater}_temperature_request_c` | only for a heater that regulates itself |

Reports, written by the driver:

| Role | Entity | Meaning |
| --- | --- | --- |
| maximum power | `sensor.{heater}_max_power` | W; attribute `levels`: the levels in %, from 0 to 100 |
| delivered power | `sensor.{heater}_power` | W, measured or estimated |
| level | `input_number.{heater}_level` | the level it delivers now, as an index in `levels`; 0 is off |
| running | `binary_sensor.{heater}_running` | on while the heater heats |
| fault | `binary_sensor.{heater}_fault` | device class `problem`; attribute `faults`: a list of texts |

The entity ids are the recommended names. A driver or controller that is shared as a
blueprint takes them as inputs, so an existing install can keep its own ids and still follow
the contract.

A controller that wants to think in levels may: it reads `levels` and asks for exactly the
percentage of the level it wants. The driver then gives that level. Levels with the same
power count as one level.

## Open points

None right now.
