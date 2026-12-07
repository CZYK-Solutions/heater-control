# Contributing

Issues and pull requests are welcome. One subject per pull request; see
[AGENTS.md](../AGENTS.md) for how this repository is worked on.

## Labels

Every issue and pull request gets labels, so the history stays easy to read.

**Type: exactly one.**

| Label | For |
| --- | --- |
| `bug` | Something did not work as intended and now does |
| `enhancement` | A new feature or new behaviour |
| `documentation` | Only text: README, contract, docs, diagrams |

A change to `docs/contract.md` that only writes down names or rules is `documentation`; when
it changes what a package does, it is `enhancement` or `bug`.

**Layer: zero or more.** Which side the change touches.

| Label | For |
| --- | --- |
| `esphome` | `esphome/`: packages, the C++ kernel, the host build |
| `homeassistant` | `homeassistant/`: package, blueprints, Jinja macros |
| `algorithm` | A control algorithm: `docs/algorithms/`, `tests/`, and its kernels |

A change that only touches the shared contract or the README has no layer label.

**For issues only:** `question`, `help wanted`, `good first issue`. **To close without a
change:** `duplicate`, `invalid`, `wontfix`.

Examples: a fix in the alternating blueprint is `bug` + `homeassistant`; a new algorithm with
an ESPHome kernel is `enhancement` + `algorithm` + `esphome`.
