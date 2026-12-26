# LumiLang interfaces

The contracts several LumiLang repositories keep together: the shared requirements register (`requirements.yml`,
one file per entry under `requirements/`), the ids each repository may use (`ids.json`), test vectors that two
implementations must agree on (`vectors/`), what a panel and the MCP service say to each other (`mcp-panel/`), and the
register tools every LumiLang repository runs (`tools/`).

More at https://lumilang.ai; every LumiLang repository is at https://github.com/lumilang. The engine, the panel
firmware and the Home Assistant integration hold this repository as a submodule at `lumilang-interfaces/`.

## The register
- An entry states a durable property: its title and metadata in `requirements.yml`, its need, what accepts it and
  notes in `requirements/<ID>.md`. `requirements/FIELDS.md` names the fields.
- Code carries `@req <ID>` markers; `python3 tools/reqtrace.py check` holds both directions: every marker names an
  entry, every entry that needs code has it.
- `python3 tools/reqtrace.py show <ID>` prints one entry; `python3 tools/register_format.py write` restores the
  file's order.

## Test
Needs Python 3.11 or newer and PyYAML.

```sh
python3 tools/test_reqtrace.py && python3 tools/test_conservation.py
python3 tools/reqidcheck.py selftest && python3 tools/leakcheck.py selftest
python3 tools/reqtrace.py check
python3 tools/mcppanel.py check    # needs cryptography 45 or newer
```

The workflow's last steps also read a private register to check that nothing private reached this one. A fork's
pull request gets no secret, so its run stops there with that reason; a maintainer runs it from a branch here.

## Contributing
Pull requests are welcome. Each author signs the contributor licence agreement once (the CLA check on the pull
request links it); see [CONTRIBUTING.md](https://github.com/lumilang/.github/blob/main/CONTRIBUTING.md).

## Licence
AGPL-3.0-only (`LICENSE`).
