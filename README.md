# Heater Control

One control layer for any heater, in ESPHome and Home Assistant.

> [!WARNING]
> Version 0, under construction. Today this repository holds the contract, the ESPHome
> thermostat and a Home Assistant driver; more of the Home Assistant layer moves in step by step. Names can still change.

A diesel heater with ten power levels and two electric heaters on smart plugs look different,
but they ask for the same things: a thermostat people understand, a controller that reaches
the target without swinging, and a short safety list. This repository keeps those parts
generic and leaves only the last step, how this heater delivers power, to a driver.

## How it fits together

```text
thermostat and presets      target in °C, presence picks the preset, Automatic or Manual
        |
controller                  turns the target into a power request, 0 to 100 %,
        |                   or passes the target on to a heater that regulates itself
contract                    turn on, turn off, set power (%), set temperature (°C)
        |
driver                      nearest level, alternating between two levels, or stepless
        |
heater                      a diesel heater, electric heaters on plugs, a boiler, ...
```

- **The controller asks for a percentage.** Percentages always work, whatever the heater.
- **The driver decides how to deliver it.** A heater with levels picks the nearest one, or
  alternates between two neighbours over a period. A stepless heater just follows.
- **A heater that regulates itself gets the target.** A modulating boiler or a heat pump
  needs only a thin driver that passes the setpoint on; thermostat, presets and manual stay
  the same.
- **The driver reports back** its maximum power and what it delivers now, so the controller
  and the heat loss model work with real numbers.

The full contract is in [docs/contract.md](docs/contract.md).

## Two runtimes

| Runtime | For | Why |
| --- | --- | --- |
| ESPHome | a heater with its own ESP, such as a diesel heater over BLE | keeps regulating when Home Assistant or wifi is down |
| Home Assistant | heaters that Home Assistant switches, such as electric heaters on smart plugs | the plugs are Home Assistant entities already |

The two share the contract and the ideas, not the code.

## Layout

| Folder | What | Status |
| --- | --- | --- |
| `docs/` | the contract, the controller ideas, the safety list | contract: draft |
| [`esphome/`](esphome/README.md) | the thermostat as a package, with the setpoint controller, and alternating (PWM) between levels | version 0 |
| [`homeassistant/`](homeassistant/README.md) | a ready package, the levels and the driver for heaters on switches | version 0 |
| `setups/` | complete examples | planned |

## Implementations

A driver and an implementation live in their own repository, per heater. This repository
names no brand.

- [esphome-diesel-heater-climate](https://github.com/CZYK-Solutions/esphome-diesel-heater-climate):
  a Vevor diesel heater with this thermostat, on top of the BLE driver below.

## Related

- [Heater control: one layer for any heater](https://solutions.czyk.nl/projects/heater-control/): the story behind this
  repository, on CZYK. Solutions.
- [esphome-vevor-diesel-heater-ble](https://github.com/CZYK-Solutions/esphome-vevor-diesel-heater-ble):
  the driver for a Vevor diesel heater over BLE.
- [Home Assistant Playbook, Heating](https://github.com/CZYK-Solutions/home-assistant-playbook/blob/main/patterns/heating.md):
  the pattern in words: presets, presence, zones, manual first and safety.

## Disclaimer

> [!CAUTION]
> This project is provided for **educational purposes only**. It is not affiliated with or
> endorsed by any heater manufacturer.
>
> - You are fully responsible for the correct and safe operation of your own hardware.
> - Improper configuration or usage **may damage equipment** or lead to **fire hazards or
>   health risks**.
> - This software is provided **"as is", without warranty** of any kind.

## License

[MIT](LICENSE)
