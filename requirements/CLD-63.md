# CLD-63 — A store item is one of six kinds, and each version declares what it needs, so a panel and Home Assistant see whether it fits before anything is installed

## need

Decided 2026-10-02: the examples are extracted and shown in Home
Assistant, where users can view, reuse, remix and share their work.
A person browsing needs "works on your panel" to be true. That depends on
what a version uses: node types, emits, state, globals, theme tokens,
library components and the kinds of entity it binds. An author cannot be
trusted to type that list.

## accepts

- an item is a widget, scene, layout, theme, component or starter, and its payload is that kind's LumiLang JSON or Home Assistant spec and nothing else (CLD-56)
- each version records the node types, emits, state keys, globals, theme tokens and theme contract, library components, Home Assistant entity domains and domain contracts with their versions (`cover@1`) it needs, derived from the payload at publish, never typed by the author
- every emit is recorded, the short form (`"tap": "open"`) and `drag-end` included, and every key a `set` action or drag part writes, by a fixture
- given a panel's offer, the store lists only versions whose every requirement is offered; a test with one node type missing from the offer finds the version left out
- entity domains and domain contracts are matched in Home Assistant, so a filter never tells the store which entities a home has; a version naming a contract version HA does not implement is listed as not fitting
- a theme item is values for a named, versioned theme contract (FMT-9) and is refused against a contract it does not name

## note

Widens CLD-56's three kinds to six (amended there). Requirements per
version are the store's `version_requirements`; design: lumilang-fleet-api
`store/DESIGN.md` section 2.1. Theme contract: #1440.
