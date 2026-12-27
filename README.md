<p align="center">
  <a href="https://lumilang.ai">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/lumilang/.github/main/profile/images/logo-dark.svg">
      <img src="https://raw.githubusercontent.com/lumilang/.github/main/profile/images/logo-light.svg" width="320" alt="LumiLang">
    </picture>
  </a>
</p>

<h1 align="center">LumiLang interfaces</h1>

<p align="center">The contracts the LumiLang repositories share, so that an engine, a server and a panel agree.</p>

<p align="center"><a href="https://lumilang.ai">lumilang.ai</a> · <a href="https://lumilang.ai/docs/">Docs</a> · <a href="https://github.com/lumilang/lumilang-engine">Engine</a> · <a href="https://github.com/lumilang/lumilang-tools">Tools</a> · <strong>Interfaces</strong> · <a href="https://github.com/lumilang/lumilang-homeassistant">Home Assistant</a></p>

<p align="center">
  <a href="https://lumilang.ai/gallery/#marble"><img src="https://raw.githubusercontent.com/lumilang/.github/main/profile/images/screens/marble.webp" width="32%" alt="A round thermostat with a ring to turn, set to 21.5 degrees"></a>
  <a href="https://lumilang.ai/gallery/#washer"><img src="https://raw.githubusercontent.com/lumilang/.github/main/profile/images/screens/washer.webp" width="32%" alt="A washing machine in the dark theme, ready to start a cotton wash"></a>
  <a href="https://lumilang.ai/gallery/#thermostat"><img src="https://raw.githubusercontent.com/lumilang/.github/main/profile/images/screens/thermostat.webp" width="32%" alt="A round thermostat: 19.0 degrees in the room, set to 22.5"></a>
</p>

<p align="center">Tap a picture to try that screen in your browser.</p>

> LumiLang is an early preview. These contracts may still change.

## What this repository is

LumiLang describes a screen in one small file, and the engine draws it on microcontrollers like the ESP32. Several
repositories build that together. This one holds what they must agree on:

- `requirements.yml` and `requirements/`: the shared requirements register. An entry states a durable property: its
  title and metadata in `requirements.yml`, its need, what accepts it and notes in `requirements/<ID>.md`.
  `requirements/FIELDS.md` names the fields.
- `ids.json`: the ids each repository may use.
- `vectors/`: test vectors that two implementations must answer alike.
- `mcp-panel/`: what a panel and the MCP service say to each other (a draft; nothing speaks it yet).
- `tools/`: the register tools every LumiLang repository runs.

Code carries `@req <ID>` markers. `python3 tools/reqtrace.py check` holds both directions: every marker names an
entry, and every entry that needs code has it.

## Quick start

You need Python 3.11 or newer with PyYAML, and Git.

```sh
git clone https://github.com/lumilang/lumilang-interfaces.git && cd lumilang-interfaces
python3 tools/reqtrace.py check          # every marker and every entry resolve
python3 tools/reqtrace.py show UI-7      # print one entry
```

## Tests

```sh
python3 tools/test_reqtrace.py && python3 tools/test_conservation.py
python3 tools/reqidcheck.py selftest && python3 tools/leakcheck.py selftest
python3 tools/leakcheck.py check
```

The workflow runs these too, and `python3 tools/reqidcheck.py check`, which refuses a new id that another register
already uses. That comparison needs read access to every register, some of them not public: when a pull request adds
an id, the step stops and says so, and a maintainer runs the comparison.

## How the repositories fit together

A document says what a screen shows. The tools check it, the engine draws it, and a server such as the Home
Assistant integration sends it to a panel together with the values it shows.

| Repository | What it holds |
|---|---|
| [lumilang-engine](https://github.com/lumilang/lumilang-engine) | The LumiLang language and the engine that draws it. |
| [lumilang-tools](https://github.com/lumilang/lumilang-tools) | The document checker, the formatter and the editor support. |
| [lumilang-interfaces](https://github.com/lumilang/lumilang-interfaces) | The contracts the repositories share: requirements, ids and test vectors. |
| [lumilang-homeassistant](https://github.com/lumilang/lumilang-homeassistant) | LumiLang for Home Assistant: your devices on LumiLang screens. |
| [.github](https://github.com/lumilang/.github) | Shared workflows, the contributor agreement and the organisation profile. |

The engine, the tools and the Home Assistant integration each hold lumilang-interfaces as a submodule; the engine
also holds lumilang-tools. The [organisation page](https://github.com/lumilang) says what is
not public yet.

## Contributing

Pull requests are welcome. Each author signs the contributor licence agreement once per repository; the CLA check on the
pull request links it. See [CONTRIBUTING.md](https://github.com/lumilang/.github/blob/main/CONTRIBUTING.md).

## Licence

AGPL-3.0-only, see [LICENSE](LICENSE). The licence does not grant the LumiLang name or logo.
