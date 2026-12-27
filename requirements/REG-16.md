# REG-16 — Nothing private is in a public repository, and the check that says so repeats nothing of it

## need

The LumiLang repositories are read by strangers, and so are the logs of their
CI runs. A host name of the private infrastructure, a private requirement or
business wording that reaches one of them cannot be taken back: a later commit
that removes it leaves it in the history. A check that finds such a name and
prints it publishes it a second time, in a log nobody thinks of as a page.

## accepts

- a private id, title, sentence, term, tailnet host or business wording in the register, and a marker to a private id, a term no file may carry or a tailnet host in any file, fails the check
- the same in a file's name fails it, and so do a term, a host or a link in the message of a commit the pull request adds
- a UTF-16 file and the plain strings of a binary file are read like text; a host whose dots are escaped (JSON, percent, HTML, a pattern's backslash, brackets) counts as the host
- a leak that one commit of a pull request adds and a later one removes still fails it
- for a hit the check prints the file, the line and the kind of rule, and never the text found, a part of it or what stands around it; a file is named only when the base commit already has that name, and is otherwise given by its number in git's listing, because a new name can hold the text in any spelling
- an error is said in the check's own words, without another tool's message or a traceback, and exits 2, never 0
- `leakcheck.py selftest` plants made-up names, runs the command as CI does and fails when one is missed or repeated in the output

## note

2026-12-26: until then a hit in a register file printed part of the private
term. No public run had done so. The private names are in a private repository;
a run without access to it holds only the public part of the rule. Not
covered: compressed or encoded content (archives, Git LFS objects, base64),
a dot escaped in another way or twice (octal, `&period;`, `%252e`, `[dot]`),
pictures, a pull request's title, description and branch name.
