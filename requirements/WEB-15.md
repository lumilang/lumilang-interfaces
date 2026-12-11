# WEB-15 — The LumiLang tools are npm packages, and LumiLang reaches them only by package name

## need

The checker, the XML form, the formatter and the language server were
files inside LumiLang that the docs site, CI and the tests reached
by path, and that a private repository copies. They are
npm packages under @LumiLang, in a directory that can become its
own repository unchanged, with one copy of each source, so every
consumer runs the same code by name. Nothing is published: a registry,
if any, is private.

## accepts

- lumilang-tools/ is an npm workspace of four packages: @lumilang/check (lumilang.schema.json, names.json, the motion and route models, lumiexpr, lumilangwalk, lumilangnames, schemacheck, `check()` returning structured findings, and the `lumilangcheck` command), @lumilang/xml, @lumilang/format (the `lumilang-format` command) and @lumilang/lsp (`lumilang-lsp --stdio`, and a browser worker entry)
- lumilang-tools/ is an npm workspace of four packages: each is ESM, versioned 0.x, packs d.ts built by tsc from its JSDoc, and has a README of at most 20 lines (lumilang-lsp's semantic-token legend table on top)
- every package is `"private": true` and UNLICENSED, with no LICENSE file, and no workflow publishes one
- nothing under lumilang-tools/ reads a path outside it, and a bundler takes each package's data through its `browser` export condition with no node:fs shim
- no source of the packages exists anywhere else in the lumilang repositories: the docs site, CI, the tests, the rapid-render hook and the example generators import a package name or run `node_modules/.bin/<command>` after one root `npm ci`, which links the packages through `file:` dependencies
- CI runs `npm pack --dry-run` of every package, and `lumilang-tools/test_pack.sh` installs the packed tarballs in an empty directory, runs lumilangcheck (accepting a good document, refusing a bad one), lumilang-format and lumilang-lsp through npx and imports each package
- test_lumilangcheck.mjs, test_lumiexpr.mjs, test_lsp.mjs, test_lumilangxml.mjs and test_format.mjs import the package names, and the docs build bundles the packages
- lumilang-tools/README.md says how the private repository would depend on the packages in place of its vendored copy
- lumilang-tools/ is the git submodule OWNER/lumilang-tools (private, its history carried over from LumiLang), pinned by commit
- a lab initialises it at start with GH_PAT, and every CI job that runs the packages checks it out through `.github/actions/submodules` (every submodule LumiLang pins, lumilang-tools included, generalized over `.gitmodules`) with the runner's GH_PAT (k8s/ci-runners/ubuntu-runner.yml, the labs' credential) and fails, naming it, when it is absent
