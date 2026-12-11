# SEC-3 — An agent acts through a panel only while somebody has said it may

## need

NET-2 says an operation is authorized, transparent and scope-bound, and NET-3
that a person at the panel can see it.  Neither answers what a remote agent raises: not what may be
reached but who said so, for how long, and on which panel. A panel is the only
thing inside a home an agent can reach, and `tcp_connect` driven from outside
makes it a pivot onto the household network, which needs consent, not
configuration.

Consent must be reachable from the phone, where a person is while an agent
works, and from the panel, where reaching for it must be enough to stop it;
neither may be the only one.  A grant expires and names which panels. It composes
with NET-2: a grant cannot widen a scope, and a scope cannot outlive a grant.

## accepts

- no tool that acts on the network runs without a grant that is unexpired and names the panel it is running through
- a grant can be given from the phone application and from the panel itself, and either can be used when the other is unavailable
- a grant carries an expiry, and expires without anybody acting
- a grant names the panels it covers, and a panel not named refuses
- a grant can be revoked at the panel, and revocation takes effect before the next tool call rather than at the next expiry
- what a grant permitted, and what was done under it, is visible at the panel while it happens (NET-3) and afterwards
- the default is no grant, and a panel with no grant refuses every tool that acts, while still answering what it is and whether it is well

## note

Deliberately silent on the mechanism. Whether a grant is a signed token,
a row the broker checks or a value in NVS is a decision for whoever
builds it, and the shape above is what it has to satisfy however it is
done. Worth recording that the capability set is already a second,
independent bound: under PLG-1 an agent's reach through a panel is
exactly the capabilities composed into that panel's image, enforced at
compose time. A grant cannot add a capability the image does not carry,
which means this requirement governs *when* rather than *what* - and the
two together are stronger than either.
