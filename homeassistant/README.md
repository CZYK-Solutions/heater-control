# Home Assistant layer

For heaters that Home Assistant switches itself, such as electric heaters on smart plugs. The
names follow [the contract](../docs/contract.md#in-home-assistant): the controller writes the
requests into helpers, the driver reads them and writes its reports.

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
level, and a maximum total power leaves out what a circuit cannot take. The sensor it makes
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

Want your own order, for example the quiet heater first at night? Make a template sensor with
the same two attributes and point the driver to it.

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
- **Every minute** it sets the switches right again, so a plug switched by hand or one that
  came back online follows the request.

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
[Heating pattern](https://github.com/CZYK-Solutions/home-assistant-playbook/blob/main/patterns/heating.md#safety).
Set a power limit in the plug itself as well, where it has one, so the limit holds without
Home Assistant.
