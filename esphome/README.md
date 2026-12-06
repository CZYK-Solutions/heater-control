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

## Implementations

| Heater | Repository |
| --- | --- |
| Vevor diesel heater over BLE | [esphome-diesel-heater-climate](https://github.com/CZYK-Solutions/esphome-diesel-heater-climate): this thermostat on top of the [BLE driver](https://github.com/CZYK-Solutions/esphome-vevor-diesel-heater-ble) |
