# FMT-35 — Every option of the language is found, with one meaning, wherever the language is described

## need

People and AIs learn the language in different places: the specification, the checker's messages, the editor's hover, the
documentation, the guide an AI reads. An option that one place lacks does not exist for whoever learns there, and one described
two ways is used wrongly by half of them. Each new option had to be carried to all these places by memory, and some were missed.

## accepts

- a test takes every key and every fixed word of the schema and fails, naming the place, when the specification, the checker, the editor's hover and completion or the published reference lacks it
- a guide written short for an AI may leave a word out only where a list in that guide says so; an option that changes how a control answers the finger is never left out (same test on each guide)
- the default and the allowed values read the same in every place: they come from the schema or are compared with it (same test)
- a change that adds an option and misses a place fails its own check, not a later one (CI of each repository that describes the language)
- the contributor guide of the engine lists these places once, and each other place links that list

## note

The same check for the website's reference and for the AI guides of the services that are not public still has to be written into their registers. Nothing checks this yet. WEB-12 already draws hover and completion from the schema; FMT-22 asks for an example and a test of every word,
FMT-24 that the renderer reads it. Not covered: how well a text explains, which a reader judges.
