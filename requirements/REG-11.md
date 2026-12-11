# REG-11 — A product submodule holds its product and nothing else of ours

## need

Products leave this repository as submodules so each can be published
alone (SEGREGATION.md). A submodule that carries business ideas,
research citations, people's or devices' identities, internal
hostnames or a path back into the private integrator cannot be
published without an audit, and the audit is repeated by hand on every
pin. Today no check reads a submodule's content at all.

## accepts

- a check run by CI and `.githooks/pre-push` over every submodule at its pin refuses, naming file and line, a denylisted term, a citation of research/, ~/research, decisions.md or lumilang-business, a MAC outside the locally administered range, an address outside RFC 5737/3849 and loopback/SLIRP, an internal hostname or unlisted slug, and a secret
- the denylist lives in this repository, never in a submodule
- the same check refuses a submodule file that names a path of this repository or `../`, and a file here that reaches into a submodule other than through its declared interface
- the check run over a submodule's whole history reports every hit, and a submodule is made public only with that report empty
- each submodule has a LICENSE file and its own CI, on self-hosted runners, that passes from a clone of the submodule alone and publishes an SBOM
- the check fails, rather than passing, when a submodule is not checked out
