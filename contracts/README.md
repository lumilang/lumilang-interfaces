# Compatible in both directions

Panels update themselves; a home updates when a person gets to it. So a new panel meets an old Home Assistant integration, and for a
while an old panel meets a new one. Both must go on working: pairing, screens, values, taps and updates.

## The rule

A change to what two parts say to each other works new with old and old with new.

| You may | How |
|---|---|
| add a field, a message or an ability | It is optional. Who does not know it ignores it or answers "not supported", and never restarts over it. A server sends it only to a panel that names it. |
| add a value to a list | The reader already has a fallback for a value it does not know. |
| offer a new way | Beside the old one. It is used when both sides name it. |

| You may not | Why |
|---|---|
| give a field another meaning, or use an old name again | The other side cannot tell. |
| make a field required, or stop sending one | The last release still sends or needs it. |
| make something longer than the stated limit | The last release cuts or refuses it. |

If a change cannot be made this way, talk about it before you build it. It then takes a new contract number: each side says the range it
speaks, the highest common number is used, and both numbers work until the old one may end. The notice that asks people to update ships
before the change that needs it.

**Security fails closed.** What the other side says about its version is no proof. It never switches a protection off, and two parts that
have used a protected connection do not go back to an open one without a person's word.

## What never changes

However old the two sides are, they can say these, outside any contract number: who I am, please update, and how far the update is
(`frozen` in `contracts.json`). So two parts that share nothing else can still get out of it.

## The numbers

`contracts.json` holds each contract's numbers and what each release speaks. A part that says nothing speaks 1.
`../vectors/announce.json` holds what released panels say, and a panel from the future: every server reads them as written there.
`python3 tools/contracts.py check` holds both files to these rules; `python3 tools/contracts.py table` writes the table below.

<!-- table -->
| Release | home-panel | design-format | adds |
|---|---|---|---|
| panel firmware-20261228-3b4c99ecc6ff … firmware-20261228-8f57727ec8a5 | 1 | 1 |  |
| panel firmware-20261230-85519c06b25b … firmware-20261231-878b08d3b060 | 1 | 1 | `setup_tsck` |
| panel firmware-20270101-03d90d58ae06 | 1 | 1 | `setup_tsck`, `trend` |
| integration v0.4.4 … v0.4.11 | 1 |  |  |
<!-- /table -->

Each change is also tried with the last released version of the other side: `scripts/versions_e2e.sh` in
[lumilang-homeassistant](https://github.com/lumilang/lumilang-homeassistant). A pull request says in one line what was tried:
`Tried with: old panel × new integration, new panel × old integration`, or why not.
