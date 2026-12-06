# Heater Control

One control layer for any heater, in ESPHome and Home Assistant.

> [!WARNING]
> Version 0, under construction. Today this repository holds the contract and the ESPHome layer; the Home
> Assistant layer moves in step by step. Names can still change.

A diesel heater with ten power levels and two electric heaters on smart plugs look different,
but they ask for the same things: a thermostat people understand, a controller that reaches
the target without swinging, and a short safety list. This repository keeps those parts
generic and leaves only the last step, how this heater delivers power, to a driver.

## How it fits together

```text
thermostat and presets      target in °C, presence picks the preset, Automatic or Manual
        |
controller                  turns the target into a power request, 0 to 100 %
        |
contract                    turn on, turn off, set power (%)
        |
driver                      nearest level, alternating between two levels, or stepless
        |
heater                      a diesel heater, electric heaters on plugs, ...
```

- **The controller asks for a percentage.** Percentages always work, whatever the heater.
- **The driver decides how to deliver it.** A heater with levels picks the nearest one, or
  alternates between two neighbours over a period. A stepless heater just follows.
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
| [`esphome/`](esphome/README.md) | thermostat, algorithms, thermal guard, manual control | moved in unchanged; generic names next |
| `homeassistant/` | blueprints, template macros, packages | planned |
| `drivers/` | how each kind of heater meets the contract | planned |
| `setups/` | complete examples: a diesel heater on an ESP, two electric heaters | planned |

## Related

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
