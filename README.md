<p align="center">
  <a href="https://lumilang.ai">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/lumilang/.github/main/profile/images/logo-dark.svg">
      <img src="https://raw.githubusercontent.com/lumilang/.github/main/profile/images/logo-light.svg" width="320" alt="LumiLang">
    </picture>
  </a>
</p>

<h1 align="center">LumiLang interfaces</h1>

<p align="center">The agreements between engine, panel and server, in one place.</p>

<p align="center"><a href="https://lumilang.ai">lumilang.ai</a> · <a href="https://lumilang.ai/docs/">Docs</a> · <a href="https://github.com/lumilang/lumilang-engine">Engine</a> · <a href="https://github.com/lumilang/lumilang-tools">Tools</a> · <strong>Interfaces</strong> · <a href="https://github.com/lumilang/lumilang-firmware">Firmware</a> · <a href="https://github.com/lumilang/lumilang-homeassistant">Home Assistant</a></p>

<p align="center">
  <a href="https://lumilang.ai/gallery/#marble"><img src="https://raw.githubusercontent.com/lumilang/.github/main/profile/images/screens/marble.webp" width="32%" alt="A round thermostat with a ring to turn, set to 21.5 degrees"></a>
  <a href="https://lumilang.ai/gallery/#washer"><img src="https://raw.githubusercontent.com/lumilang/.github/main/profile/images/screens/washer.webp" width="32%" alt="A washing machine in the dark theme, ready to start a cotton wash"></a>
  <a href="https://lumilang.ai/gallery/#thermostat"><img src="https://raw.githubusercontent.com/lumilang/.github/main/profile/images/screens/thermostat.webp" width="32%" alt="A round thermostat: 19.0 degrees in the room, set to 22.5"></a>
</p>

<p align="center"><sub>Real renders by the LumiLang engine. Tap one to try it in your browser.</sub></p>

> LumiLang is growing fast, and your feedback shapes it: [tell us](https://github.com/lumilang/lumilang-interfaces/issues) what works and what you would like next.
> These contracts may still change; every repository pins the version it uses.

## What it is

LumiLang is built across several repositories. Whatever two of them must agree on lives here, once:

| In here | What it is |
|---|---|
| [`requirements.yml`](requirements.yml), `requirements/` | The shared requirements register: each entry is a lasting property, its title in the YAML and its need and acceptance in `requirements/<ID>.md`. [Fields](requirements/FIELDS.md). |
| [`ids.json`](ids.json) | The ids each repository may use. |
| [`contracts/`](contracts/README.md) | The rule that a change works with the last release of the other side, the contract numbers, and what each release speaks. |
| [`vectors/`](vectors) | Test vectors that two implementations must answer alike. |
| [`mcp-panel/`](mcp-panel/CONTRACT.md) | What a panel and the MCP service say to each other. A draft; nothing speaks it yet. |
| `tools/` | The register tools every LumiLang repository runs. |

Code points back at the register with `@req <ID>` markers, and the check holds both directions: every marker names an
entry, and every entry that needs code has it.

## Quick start

You need Python 3.11 or newer with PyYAML, and Git.

```sh
git clone https://github.com/lumilang/lumilang-interfaces.git && cd lumilang-interfaces
python3 tools/reqtrace.py check          # every marker and every entry resolve
python3 tools/reqtrace.py show UI-7      # print one entry
```

<details>
<summary><strong>Running the tests</strong></summary>

```sh
python3 tools/test_reqtrace.py && python3 tools/test_conservation.py
python3 tools/reqidcheck.py selftest && python3 tools/leakcheck.py selftest
python3 tools/leakcheck.py check
```

The workflow also runs `python3 tools/reqidcheck.py check`, which refuses a new id that another register already uses.
It needs read access to every register, some not public: when a pull request adds an id, the step says so, and a
maintainer runs the comparison.

</details>

## The LumiLang family

**A document** says what a screen shows. The **tools** check it, the **engine** draws it, the **firmware** puts it on a
board, and a server such as **Home Assistant** sends it there together with the values it shows.

| Repository | Its part |
|---|---|
| [lumilang-engine](https://github.com/lumilang/lumilang-engine) | The LumiLang language, and the engine that draws it. |
| [lumilang-tools](https://github.com/lumilang/lumilang-tools) | Checks and formats a document before a panel gets it. |
| [lumilang-firmware](https://github.com/lumilang/lumilang-firmware) | Turns an ESP32 board with a display into a panel. |
| [lumilang-homeassistant](https://github.com/lumilang/lumilang-homeassistant) | Puts your Home Assistant devices on panels. |
| **lumilang-interfaces** (you are here) | What the repositories agree on: requirements, ids, test vectors. |
| [.github](https://github.com/lumilang/.github) | Shared workflows, the contributor agreement, the organisation page. |

## Contributing and licence

Pull requests are welcome, see [CONTRIBUTING.md](https://github.com/lumilang/.github/blob/main/CONTRIBUTING.md). Report a security problem as [SECURITY.md](https://github.com/lumilang/.github/blob/main/SECURITY.md) says.

AGPL-3.0-only, see [LICENSE](LICENSE). The licence does not grant the LumiLang name or logo.
