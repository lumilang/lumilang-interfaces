# FMT-22 — Every word of LumiLang's vocabulary is in an example and in a test

## need

A word the format defines but no example shows or no test names is a word an author cannot learn from
and nothing holds in place: a rename or a refusal changes it unseen. Every key in names.json is used by a document of lumilang/examples or lumilang/lib and named by a test, every
value a key's closed vocabulary admits is carried by an example and by a test, and every (key, value) pair by
an example or a test; a key with a closed vocabulary refuses a word the schema does not define. Today's
gaps are baselined and may only shrink, and a new word closes its gaps in the pull request that adds it.

## accepts

- `python3 tools/keywordcheck.py check` fails on a key no example uses, a key no test names, a value no example or no test carries, and a (key, value) pair neither carries, unless `tools/keyword-baseline.json` lists it; and on a listed gap that is now closed
- `python3 tools/keywordcheck.py selftest` shows each of the five gaps and the baseline's two failures on a scratch tree, and exit 2 on a tree with no example
- `python3 lumilang/test_vocabulary_refusal.py` shows lumilangcheck refusing every closed-vocabulary key's swapped word, and `--selftest` shows it fails when the word is not swapped
- `node lumilang/test_keyword_words.mjs` shows each word no other test names accepted in `lumilang/fixtures/keyword_words.json`, and the rules bounding `max-radius`, `fill-blur`, `fill-glow`, `touch-action` and `ramps` refusing; `lumilang/fixtures/colour_sweep.py --check` shows the colour-token fixture current
- `tools/keywordcheck.py record` refuses to add a gap without `--approve`
- the header of `tools/keywordcheck.py` and `QUALITY-GATES.md` state what an example and a test are
