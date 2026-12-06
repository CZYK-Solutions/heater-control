# Home Assistant layer

For heaters that Home Assistant switches itself, such as electric heaters on smart plugs. The
names follow [the contract](../docs/contract.md#in-home-assistant): the controller writes the
requests into helpers, the driver reads them and writes its reports.

## Blueprints

| Blueprint | What |
| --- | --- |
| [`heater_switch_levels.yaml`](blueprints/automation/heater_switch_levels.yaml) | driver: heaters on switches as one heater with levels |

### Driver: switches as levels

Two heaters on two plugs are one heater with levels: off, the small one, the big one, both.
The driver turns the power request into one of those levels:

- **Nearest level** to the requested percentage. A controller that thinks in levels asks for
  the exact percentage of the level it wants.
- **Under the power limit**, straight away.
- **A new switch first**, then the old one off, when every level fits under the limit.
  Otherwise off first.
- **A minimum time per level**, optional. Switching off and lowering for the limit go straight
  away.
- **Every minute** it sets the switches right again, so a plug switched by hand or one that
  came back online follows the request.

Import it with this link:

[![Open your Home Assistant instance and show the blueprint import dialog.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FCZYK-Solutions%2Fheater-control%2Fblob%2Fmain%2Fhomeassistant%2Fblueprints%2Fautomation%2Fheater_switch_levels.yaml)

The setup brings what the driver cannot know: which levels there are. Two template sensors do
that, for example for two heaters of 720 and 1110 W:

```yaml
template:
  - sensor:
      # Levels: [watt, heater 1 on, heater 2 on], level 0 first.
      - name: living_room_heater_plan
        state: "{{ 3 }}"
        attributes:
          stages: "{{ [[0, false, false], [720, true, false], [1110, false, true], [1830, true, true]] }}"
      # Contract: maximum power in W, with the levels in %.
      - name: living_room_heater_max_power
        unit_of_measurement: W
        device_class: power
        state: "{{ state_attr('sensor.living_room_heater_plan', 'stages') | map(attribute=0) | max }}"
        attributes:
          levels: >
            {% set stages = state_attr('sensor.living_room_heater_plan', 'stages') %}
            {% set m = stages | map(attribute=0) | max %}
            {{ stages | map(attribute=0) | map('multiply', 100 / m) | map('round', 2) | list }}
```

Any number of heaters works: one column per switch in `stages`, in the order of the switches
in the blueprint. One heater of 2000 W is simply on or off:

```yaml
stages: "{{ [[0, false], [2000, true]] }}"
```

Three heaters give up to eight levels; list only the ones you want.

Then add the helpers from the contract (`input_boolean.living_room_heater_request_on`,
`input_number.living_room_heater_power_request_percentage` from 0 to 100 with step 0.01,
`input_number.living_room_heater_level`), a power limit sensor in %, and an automation from
the blueprint.

The plan is yours: put the smallest heater first, or the quiet one at night. Levels with the
same power count as one level; leave the second one out.

## Safety

The driver does not replace the safety list: a temperature that stops reporting, too hot, a
fault. Keep those in the package that owns the heating, see the
[Heating pattern](https://github.com/CZYK-Solutions/home-assistant-playbook/blob/main/patterns/heating.md#safety).
Set a power limit in the plug itself as well, where it has one, so the limit holds without
Home Assistant.
