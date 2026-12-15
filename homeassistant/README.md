# Home Assistant layer

For heaters that Home Assistant switches itself, such as electric heaters on smart plugs. The
names follow [the contract](../docs/contract.md#in-home-assistant): the controller writes the
requests into helpers, the driver reads them and writes its reports.

## Quick start

One file does it all: [`packages/heater.yaml`](packages/heater.yaml). It holds a thermostat
(`climate.heater`), a simple controller, the levels, the helpers of the contract, the driver and
two safety rules (no temperature, too hot).

1. Import both blueprints with the links below.
2. Copy `packages/heater.yaml` into the `packages/` folder of your configuration.
3. Fill in the places marked `FILL IN`: the room temperature sensor, the power per heater and
   the switches.
4. Restart Home Assistant, set a target on `climate.heater` and turn it to Heat.

```mermaid
flowchart LR
  climate["climate.heater<br/>target, Heat or Off"] --> ctrl["Controller<br/>automation"]
  ctrl --> req["Request helpers<br/>on, power %"]
  powers["Power per heater<br/>720 W, 1110 W"] --> levels["Levels blueprint<br/>max power and<br/>levels 0, 39, 61, 100 %"]
  req --> drv["Driver blueprint<br/>nearest or alternating"]
  levels --> drv
  limit["Power limit %"] --> drv
  drv --> sw["Switches<br/>smart plugs"]
  safety["Safety automation<br/>no temperature, too hot"] -. "Off" .-> climate

  classDef helper fill:#f3f3f3,stroke:#999,color:#333
  classDef bp fill:#fff4d6,stroke:#c9962b,color:#5c4400
  class req,powers,limit helper
  class levels,drv bp
```

Yellow are the two blueprints; the rest is in the package.

The controller asks 50 % per degree below the target and adds a slow part near the target, so
the room settles on the target. The driver alternates between two levels in a 10-minute period.
In a simulated room with heaters of 720 and 1110 W it warmed up from 12 to 19 °C with 0.1 °C
overshoot and then held 19 °C within 0.1 °C. Bring your own controller by leaving this one out
and setting the two request helpers yourself.

## Algorithms

| File | What |
| --- | --- |
| [`heater_pi.jinja`](custom_templates/heater_pi.jinja) | one step of the [PI controller](../docs/algorithms/pi.md) as a macro, the same as the ESPHome version and checked against the same test cases |

Copy it to `custom_templates/` in your configuration and call it from a template:
`{% from 'heater_pi.jinja' import heater_pi_step %}`. Home Assistant loads new files there after
a restart, or with the action `homeassistant.reload_custom_templates`.

To try your own integral, pass `integral_error`: what the integral adds up this step, in °C,
instead of the error (for example 0 while far from the target). Left out, it is the error, so
the step behaves as the [PI page](../docs/algorithms/pi.md) describes:
`heater_pi_step(integral, error, dt, active, kp, ki, minimum, integral_error)`.

Pass `available` too when you know what the heaters can deliver now, in % (for example a shore
power limit): while the request reaches it, the integral does not grow, so the room does not
overshoot once the limit lifts. Left out, it is unknown:
`heater_pi_step(integral, error, dt, active, kp, ki, minimum, integral_error, available)`.

To look ahead, pass the room's `slope` (°C per minute, for example a derivative sensor of the
room divided by 60) and a `horizon` in minutes: the integral then adds up the predicted error
`error − slope × horizon`, so a room that warms fast overshoots less. Horizon 0 is off:
`heater_pi_step(integral, error, dt, active, kp, ki, minimum, none, available, slope, horizon)`.
The result also holds `integral_error`, what was added up.

## Blueprints

| Blueprint | Kind | What |
| --- | --- | --- |
| [`heater_levels.yaml`](blueprints/template/heater_levels.yaml) | template | the levels: every combination of the heaters, from low to high power |
| [`heater_switch_levels.yaml`](blueprints/automation/heater_switch_levels.yaml) | automation | the driver: turns the power request into a level and sets the switches |

Any number of heaters works: one heater is off and on, two are off, small, big and both, three
give up to seven levels above off.

### Levels

Give it one power entity per heater (a sensor that measures it, or an input_number with its
rated power) and it builds the levels by itself. Combinations with the same power count as one
level, and a maximum total power leaves out what a circuit cannot take. A heater whose power
entity is unavailable is left out, for example one that is not plugged in. "Heater first" puts
one heater alone at level 1, also when it is not the smallest, optionally only while something
is on: the quiet heater first while you sleep. The sensor it makes
is the maximum power of the contract, with the attributes `levels` (%) and `stages`
(`[watt, switch 1 on, switch 2 on, ...]`).

[![Import the levels blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FCZYK-Solutions%2Fheater-control%2Fblob%2Fmain%2Fhomeassistant%2Fblueprints%2Ftemplate%2Fheater_levels.yaml)

```yaml
template:
  - use_blueprint:
      path: CZYK-Solutions/heater_levels.yaml  # where the import put it
      input:
        powers:
          - sensor.living_room_heater_1_power
          - sensor.living_room_heater_2_power
        max_total_power_w: 2500
    name: living_room_heater_max_power
    unique_id: living_room_heater_max_power
```

Want a completely different order? Make a template sensor with the same two attributes and
point the driver to it.

### Driver: switches as levels

- **Nearest level** to the requested percentage, or **alternating (PWM)**: within a period,
  10 minutes by default, it runs the level above the request first and the level below for the
  rest, so the average matches. A controller that thinks in levels asks for the exact
  percentage of the level it wants.
- **Under the power limit**, straight away.
- **A new switch first**, then the old one off, when every level fits under the limit.
  Otherwise off first.
- **A minimum time per level**, optional. Switching off and lowering for the limit go straight
  away.
- **Only on a change** it switches: a new level, a restart, a new plan, or a plug that came
  back online. A plug switched by hand between changes stays as it is
  ([manual first](https://mcp.czyk.nl/solutions/ha-playbook/ha-manual-first/)), except over
  the power limit: a plug that should be off then goes off.
- **On Manual it sends nothing**, with the optional input *Manual*: a binary sensor that is on
  while the heater is on Manual. When it goes off, the driver sets the switches right again.

[![Import the driver blueprint.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FCZYK-Solutions%2Fheater-control%2Fblob%2Fmain%2Fhomeassistant%2Fblueprints%2Fautomation%2Fheater_switch_levels.yaml)

```yaml
automation:
  - alias: Living room heater - driver
    use_blueprint:
      path: CZYK-Solutions/heater_switch_levels.yaml  # where the import put it
      input:
        switches:
          - switch.living_room_heater_1
          - switch.living_room_heater_2
        plan: sensor.living_room_heater_max_power
        max_power: sensor.living_room_heater_max_power
        request_on: input_boolean.living_room_heater_request_on
        request_percentage: input_number.living_room_heater_power_request_percentage
        limit_percentage: sensor.living_room_heater_power_limit_percentage
        level: input_number.living_room_heater_level
        delivery: alternating
```

Keep the switches in the same order as the power entities. Add the helpers from the contract
(`input_boolean.living_room_heater_request_on`,
`input_number.living_room_heater_power_request_percentage` from 0 to 100 with step 0.01,
`input_number.living_room_heater_level`) and a power limit sensor in %; with no limit, a
template sensor that is always 100.

## Safety

The driver does not replace the safety list: a temperature that stops reporting, too hot, a
fault. Keep those in the package that owns the heating, see the
[Heating pattern](https://mcp.czyk.nl/solutions/ha-playbook/ha-heating/).
Set a power limit in the plug itself as well, where it has one, so the limit holds without
Home Assistant.
