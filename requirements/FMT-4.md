# FMT-4 — LumiLang's vocabulary is one kebab-case word list the schema and the firmware are held to

## need

Every key and closed value the format defines is listed once, in
lumilang-tools/packages/lumilangcheck/names.json, spelled in kebab-case, unlike the names a document
chooses and, where the meaning matches, with the CSS or HTML word for
it (#905). The schema must name exactly those words, and the
firmware's word table and ids are generated from the list, so a word
cannot exist in one place and not the other. There are no aliases:
a device renders documents written for the firmware of its own commit.

One exception, for a limited time: a key that already shipped and got a new
name stays readable under the old one, because Home Assistant and a panel are
updated apart, and a saved screen must not lose a part after either update.
The only one is `poc-trend`, now `trend` (UI-38). It goes when the oldest
supported version of both Home Assistant's integration and the firmware knows
`trend`, and not before 2027-07-01.

## accepts

- `python3 tools/lumilanggen.py --check` fails when lumilang.schema.json names a word lumilang-tools/packages/lumilangcheck/names.json does not list, or the reverse (`--selftest` shows both)
- the old names are one list, `renamed` in lumilang-tools/packages/lumilangcheck/old-form-exceptions.json: lumilanggen gives each the id of its new name and refuses one that is a key itself or renames to none (`--selftest`), and lumilangcheck reads it with a warning that says the new name and a safe fix (`test_paint_on_node.mjs`)
- a panel that reads a renamed key by its new name announces that name in `caps` (DEV-18), and a sender writes the old name for a panel that does not
- lumilanggen refuses a word in lumilang-tools/packages/lumilangcheck/names.json that is not kebab-case
- the word index holds the word count: lumilanggen refuses 65,536 words, and `--selftest` shows 65,535 fit
- the table keeps each word's vocabularies as one byte, an index into the table's distinct vocabulary masks, and lumilanggen refuses a schema that needs a 257th mask (`--selftest` shows 256 fit)
- `lumilang_value_id` answers, for every key and every word of the table, the word's value when the schema's vocabulary of that key holds it and free text when not, and `lumilang_key_id` finds every key word (`python3 lumilang/test_lumilang.py`)
