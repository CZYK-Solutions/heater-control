# ESPHome layer

For a heater with its own ESP. The thermostat and the controller run on the device, so the
heater keeps regulating when Home Assistant or wifi is down.

> [!WARNING]
> Version 0. These files moved here unchanged from two private repositories and still carry
> names from the Vevor diesel heater they were built for. Making them generic is the next
> step; ids and entity names stay the same until then.

## What is here

| Path | What |
| --- | --- |
| `thermostat.yaml` | A complete device config: the driver, a `thermostat` climate entity (`heater_thermostat`) and the control loop `run_heat_control`. By default the heater regulates itself on the target temperature (`algorithm_vevor`). |
| `thermostat/` | The parts of the thermostat: the climate entity, the default algorithm and the driver entities that the thermostat hides. |
| `algorithms/algorithms.yaml` | Optional, on top of the thermostat: a `Heater Algorithm` select with eight controllers that turn the target into a power request, a thermal guard on the burner temperature and manual control. |
| `algorithms/` | The controllers, described in [algorithms/README.md](algorithms/README.md). |

## Use

The thermostat alone:

```yaml
substitutions:
  name: heater-climate
  friendly_name: Heater Climate
  mac_address: "AA:BB:CC:DD:EE:FF"   # BLE address of the heater

packages:
  heater:
    url: https://github.com/CZYK-Solutions/heater-control
    files: [esphome/thermostat.yaml]
    ref: main

logger:
api:
ota:
wifi:
captive_portal:
```

With the algorithms, add the second file after the first:

```yaml
substitutions:
  sensor: my_room_temperature   # id of your own room sensor; default is the heater's own
  heat_overrun: "1.5"
  heat_deadband: "0.2"

packages:
  heater:
    url: https://github.com/CZYK-Solutions/heater-control
    files:
      - esphome/thermostat.yaml
      - esphome/algorithms/algorithms.yaml
    ref: main
```

While this repository is private, the package also needs `username` and `password` (a token
that can read this repository).

## What the algorithms expect

The algorithms talk to the heater through the contract in
[docs/contract.md](../docs/contract.md): `heater_turn_off` and `heater_set_power(percentage)`.
Today they also read these ids directly; they become optional capabilities in the next step:

| Id | From | Used for |
| --- | --- | --- |
| `heater_thermostat`, `climate_error`, `algorithm_vevor` | `thermostat.yaml` | target, error, the heater's own regulation |
| `heater_burner_state`, `heater_burner_status`, `heater_speed` | the driver | knowing the burner runs and on which level |
| `heater_burner_temperature` | the driver | the thermal guard |
| `fan_control`, `fan_min_speed` | a roof fan package, such as [esphome-maxxfan-ir](https://github.com/CZYK-Solutions/esphome-maxxfan-ir) | feed-forward for the extra cooling of a running fan (v2.3) |

A config without a fan package does not validate with the algorithms yet.

## Driver

`thermostat.yaml` pulls in
[esphome-vevor-diesel-heater-ble](https://github.com/CZYK-Solutions/esphome-vevor-diesel-heater-ble),
the driver for a Vevor diesel heater over BLE. Read its README first: hardware, the BLE
address and the disclaimer.
