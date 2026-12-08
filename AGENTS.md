# Agent instructions

Instructions for AI agents working on this repository. Tool-specific files (`CLAUDE.md` and
others) point here. Local files in subfolders add to this file and win where they differ.

## What this is

A generic control layer for heaters, in ESPHome and Home Assistant. The contract in
[docs/contract.md](docs/contract.md) is the centre: everything above it (thermostat,
controller, safety) may not know which heater it drives, and everything below it (drivers)
may not know why power is asked.

## Conventions

- Language: English, plain words, short sentences.
- The Home Assistant side follows the
  [Home Assistant Playbook](https://github.com/CZYK-Solutions/home-assistant-playbook):
  [naming](https://github.com/CZYK-Solutions/home-assistant-playbook/blob/main/conventions/naming.md),
  [manual first](https://github.com/CZYK-Solutions/home-assistant-playbook/blob/main/conventions/manual-first.md)
  and the [Heating pattern](https://github.com/CZYK-Solutions/home-assistant-playbook/blob/main/patterns/heating.md).
- ESPHome: `id:` first, `name:` second, then `platform:` and the rest. Power in `W`, energy
  in `kWh`.
- Generic parts carry no brand or fuel in their names: `heater_*`, never `vevor_*` or
  `diesel_*`. Brand and fuel belong in the repository of that driver or implementation, never
  here.
- A change to the contract comes first, in `docs/contract.md`, before the code that needs it.
- Entity names and ids that existing installs use do not change without a migration note.

## Git and release

- Every change through a pull request, never straight to `main`.
- One subject per pull request.
- Label every issue and pull request: one type and the layers it touches
  ([.github/CONTRIBUTING.md](.github/CONTRIBUTING.md#labels)).
- Flashing devices and releasing Home Assistant is done by the owner, not by an agent.

## Boundaries

- Never read, write or commit secrets: `secrets.yaml`, `.env`, tokens, keys, API encryption
  keys.
- Examples in `setups/` hold no MAC addresses, IP addresses, wifi names or personal details.
- Safety rules (overheating, no temperature reading, power limit) are never weakened to make
  something else work.
- Nothing here is copied from a private repository with its history; code comes in as a
  clean copy.

## Working

- Small fix: do it, check it, say what changed.
- Larger change: a short plan with choices first, build after approval.
- Before handing over: `esphome config` on every example that the change touches, and say
  what was not tested on a real heater.

## Decisions

- 2026-12-06: the controller asks for power as a percentage; the driver decides how to
  deliver it (nearest level, alternating, stepless).
- 2026-12-06: two runtimes, ESPHome and Home Assistant, share the contract and not the code.
- 2026-12-06: this repository is generic only. A driver and an implementation per heater
  live in their own repository and pull this one in as a package.
- 2026-12-06: two kinds of controller under one thermostat: a power controller (%) and a
  setpoint controller (°C) for heaters that regulate themselves.
- 2026-12-06: in Home Assistant the contract is a set of entities with a role (helpers for the
  requests, sensors for the reports), not scripts; shared blueprints take them as inputs.
- 2026-12-06: the first Home Assistant driver is a blueprint (switches as levels); the level
  plan comes from a template blueprint (every combination, low to high) or from the setup,
  and the driver delivers by nearest level or by alternating (PWM) within a period.
- 2026-12-06: a driver states its levels in % with level 0 first: in ESPHome the global
  `heater_levels` (`std::vector<float>`), in Home Assistant the attribute `levels`.
- 2026-12-06: in ESPHome a driver defines every report id (`heater_max_power`, `heater_power`,
  `heater_level`, `heater_running`, `heater_fault`); what it cannot give stays unknown.
- 2026-12-06: alternating (PWM) is a shared building block per runtime, not part of every
  driver: in Home Assistant the driver blueprint, in ESPHome the package `alternating.yaml`.
- 2026-12-06: setups such as Bassie (ESPHome) and Bobbie (Home Assistant) try their own
  algorithms first; once one has proven itself there, it may move here as a generic part, as
  alternating (PWM) did.
- 2026-12-06: licence MIT, the same as the driver and the playbook.
- 2026-12-07: a simple public power controller (PI) in `esphome/power_controller.yaml`, so the
  open chain runs a heater on power from your own sensor without a private repository. It is
  meant to be extended (`heater_power_adjust`) or replaced by your own controller.
- 2026-12-07: the power controller is the one owner of the tick in ESPHome. Your own algorithm
  plugs in through `heater_power_adjust` (with `power_builtin: "false"`) and sets the request,
  the delivery (alternating or nearest) and a limit per tick; it never extends
  `run_heat_control` next to it or runs an interval of its own.
- 2026-12-08: a guard that holds a heater below its maximum (a thermal guard on the burner)
  lives in the driver, so every controller above it is protected. The driver reports what it
  can deliver now (`heater_power_available`, %), and the PI stops its integral from growing
  while its request reaches that.
- 2026-12-08: two ideas proven on two setups moved into the shared PI. Looking ahead
  (the integral adds up `error − slope × horizon`) is part of the step in both kernels;
  soft-start after an overshoot is part of the ESPHome power controller. Both are off by
  default.
