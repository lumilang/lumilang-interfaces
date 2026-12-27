# The MCP service and a panel

An AI agent signs in to the MCP service with a person's account and asks it to show a screen or run a tool on that
person's panel. The service and the panel talk through an MQTT broker that neither of them trusts. This file is what
both sides build against. Version 1; status: draft, nothing speaks it yet.

- `values.json` holds every number, message kind, reason and permission. Entries under `proposed` may still change, so
  each side keeps them in one place. Names in `code font` below that end in `_s`, `_ms` or `_max` are entries there.
- `../vectors/mcp-panel.json` holds the test vectors, `../tools/mcppanel.py` is the reference that makes and checks
  them. **Both sides run the vectors in their own tests**, either by reading the file or with
  `python3 tools/mcppanel.py check --with "<your program>"`.
- Reused, not repeated here: the code exchange of SEC-36, the registry and first-claim rule of SEC-11, the certificate
  of SRV-9 and its renewal of SEC-13.

## Words

| Word | Meaning |
|---|---|
| panel key | an ECDSA P-256 key the panel makes for this connection and never sends. It is not the key a panel's home server knows it by, so pairing, Unpair and a new panel key change nothing there |
| panel id | the first 16 bytes of SHA-256 over the panel key's DER SubjectPublicKeyInfo, lowercase hex |
| MCP key | an ECDSA P-256 key the service makes for one pairing and uses for no other |
| pairing id | 32 hex, derived by both sides from the exchange, never sent in the clear |
| account connection | the registry row and certificate; it lasts until released, removed or revoked |
| trust | the panel acting on what the MCP key signs; it ends at a time the panel holds |

Bytes in JSON are lowercase hex, except keys, signatures, requests and certificates, which are base64url without
padding. A public key is its 65-byte uncompressed point, a signature raw `r || s` over SHA-256. JSON is UTF-8 with no
duplicate names; a reader ignores names it does not know. Times are whole seconds since 1970.

Only library functions are used: X25519, SHA-256, SHA-512, HMAC-SHA256, ECDSA and ECDH on P-256, HKDF-SHA256 and
AES-256-GCM. The one part no library has, CPace's map from a code to a curve point, is the one SEC-36 already uses.

## 1. The broker

Two TLS listeners. The panel checks the broker's certificate against the public authorities and the host name it
dialed on both. TLS ends at the broker itself: a proxy that ends it would drop the client certificate.

| Listener | Who | Identity | May publish | May subscribe |
|---|---|---|---|---|
| pairing | a panel offering a code | user `pair`, no password; client id `pair-` and 32 random hex, new for each connection | `pair/<client id>/up` | `pair/<client id>/dn` |
| pairing | the MCP service | its own login; client id `mcp-service` and a suffix of its own | `pair/+/dn` | `pair/+/up` |
| panels | a paired panel | the certificate's common name, which is the panel id; its client id is the panel id too | `mcp/<panel id>/up` | `mcp/<panel id>/dn` |
| panels | the MCP service | its own certificate; client id as on the other listener | `mcp/+/dn` | `mcp/+/up` |

- The broker takes the identity from the certificate. The client id only has to match it: one client id space covers both
  listeners, so a freely chosen one could throw another client out. Everything else is refused, wildcard
  subscriptions included. No agent and no person gets a login.
- Two authorities sign, one for panels and one for the MCP service, and the broker takes a name only from the authority of its kind: the panels'
  authority can never make the service's certificate, whatever name and serial it writes. The check is of the signature, not of the issuer's name.
- One IPv4 address or IPv6 /64 holds at most `waiting_panels_per_address` guests at once, and one IPv4 /24 or IPv6 /48 at most
  `waiting_panels_per_network`, because one customer of a provider may hold a whole /48.
- A guest of the `pairing` listener may stay `guest_max_s`: the page's idle time and the life of a code shown last. A refused
  CONNECT there means busy, and the panel dials again as after a lost connection.
- It admits a certificate only while the registry lists its serial as active (SRV-9), and disconnects a revoked one within 60 s.
  It may learn of a new one some seconds late, so a panel whose trust lives takes a refusal for no more than a lost connection.
- It holds no signing key and never sees a code. Its retained store holds nothing of these topics: **no message is
  retained**, neither side acts on one that is, and there is no last will.
- QoS 0 for all but `release`, which is QoS 1. A lost connection starts a new session (section 3), in which a repeated
  message is refused anyway.
- A panel whose trust has ended or was never given stays off the `panels` listener, but for delivering a `release`.

Mosquitto alone cannot hold the second line of this: with `use_identity_as_username` it admits every certificate of the
authority, listed or not. The broker built for it judges each CONNECT and each topic in a plugin instead.

## 2. Pairing

### The code
Eight characters of Crockford base32, shown as `7K2Q-X9MD`. A reader removes spaces and hyphens, takes lower case, and
reads O as 0, I and L as 1. The first three characters name the **window** and are given by the service, the other five
are secret and drawn on the panel from its hardware's random numbers.

Each code has a window of its own. While the pairing page is open the panel asks for a new one every `code_new_every_s`
and keeps the one before it, so two codes work at a time. A code is good for `code_valid_s` from the moment it is
shown, on the panel's own clock; the service ends the window that long after naming it. Leaving the page, a restart and
an accepted pairing end every code. No message carries the five secret characters: the service has them only from the
agent or the person who typed them, and neither logs nor stores them.

### Messages
JSON, at most `pairing_message_max` bytes, on the `pairing` listener. `t` names the message, `n` the panel's nonce for
the window. The panel handles one exchange at a time; a new `begin` ends the one before it.

| # | From | Message |
|---|---|---|
| 1 | panel | `{"v":1,"t":"open","n":<32 hex>,"board":<text>,"fw":<text>}` a window is wanted; `n` is fresh for each; both texts hold 1 to 64 printable characters, `unknown` where the panel has no name for its board |
| 2 | service | `{"t":"window","n":…,"name":"7K2"}` or `{"t":"end","n":…,"why":"busy"}` |
| 3 | service | `{"t":"begin","n":…,"s":<service nonce, 32 hex>,"y":<share, 64 hex>,"service":<host name>,"account":<16 hex>}` once a code for this window arrived |
| 4 | panel | `{"t":"share","n":…,"s":…,"y":<share, 64 hex>,"csr":<PKCS#10>,"sig":<signature>,"tag":<64 hex>}` |
| 5 | service | `{"t":"offer","n":…,"s":…,"offer":<sealed>}`, or `end` with `code` |
| 6 | panel | `{"t":"answer","n":…,"s":…,"a":"allow","until":<time>,"tag":<64 hex>}`, or `a` `refuse` or `timeout` with `until` 0; `released` and `release` too when it leaves another account |
| 7 | service | `{"t":"cert","n":…,"s":…,"der":<certificate>,"tag":<64 hex>}` |
| 8 | panel | `{"t":"done","n":…,"s":…,"tag":<64 hex>}`, and it leaves the listener |

`account` is an opaque name the service keeps for an account and tells nobody else what it stands for. When it is the
account the panel is already connected to, the panel uses the panel key it has; otherwise it makes a new one.

### The exchange
It is SEC-36's CPace-X25519-SHA512 with the same framing and labels, so its code is used unchanged, with these inputs:

- password: the eight characters as read;
- the panel's text: its nonce for the window, the 32 hex as sent in `open`. The service sends its share before it can know
  which key the panel will use, so the panel id cannot stand here; the share's tag and `sig` bind the key;
- the server's text: `mcp1.<service>.<window>.<account>`, at most 127 bytes; no home server's id begins like this;
- session: the panel's nonce, then the service's. The service is the first party.

Both sides then hold one 64-byte `secret`, or two that differ. A share of low order ends the exchange. A tag named L
over a text is `HMAC-SHA256(HMAC-SHA256(secret, L), text)`, compared in constant time:

| Message | Label | Text |
|---|---|---|
| `share` | `mcp-share` | `csr` `.` `sig` |
| `offer` | `server-tag` | the sealed bytes, as in SEC-36: `<tag>.<sealed, hex>` with the key `login` |
| `answer` | `mcp-answer` | `a` `.` `until` |
| `cert` | `mcp-cert` | `der` |
| `done` | `mcp-done` | `ok` |

`sig` is the panel key over `lumilang-mcp-bind-1`, the panel's nonce, the service's nonce and the public key, joined by
line feeds. It is the fresh proof of the key that SEC-11 asks for before a key joins an account.

The offer's text is `{"v":1,"pairing","panel","mcp","broker","renew","label","trust"}`: the pairing id, the panel id,
the MCP key, the address of the `panels` listener, the address that renews a certificate, the masked account to show and
the length of trust. The pairing id is the first 32 hex of `HMAC-SHA256(secret, "mcp-pairing")`.

**Why nobody in between can put in a key of their own:** the share's tag covers the panel key and the offer's covers the
MCP key, the broker's address and the panel id, all under a secret only the code gives. The panel takes an offer only
when its tag verifies and it names the panel's own id and the pairing id it derived; the service takes a request only
when tag, `sig` and the request's own signature verify and all name one key.

### What each side then does
- The panel sends `share` within `share_wait_s` of `begin`. The service answers every try that failed at that same moment,
  whatever was wrong, so the time tells nobody which names are live. A slower panel's code counts as not tried.
- The panel counts an exchange **before** it sends `share`. After `failed_exchanges_per_code_on_panel` without a good offer, over
  every code of the page together, it ends the page and offers no code until somebody asks for one by hand on the panel: a stranger
  guesses with a chance of 30 in 32^5 (one in 1.1 million) per press of a person, and locks nobody out. The service counts a wrong tag in `share` as a wrong code. Both can tell a wrong code only as a tag that does not verify.
- On the website the person first says that this is their panel. The service holds the `offer` back until then, for at most
  `certificate_wait_s` less ten seconds; the panel gives an exchange without an offer up after `certificate_wait_s`.
- A good offer uses up the code and ends the other one. With `ask_on_panel` the panel then shows the label and asks;
  only a finger, knob or button on the panel answers, and `ask_timeout_s` without one is `timeout`. Without it the panel sends `allow` at once.
- On `allow` the panel stores the MCP key, the pairing id and the end, `until` = now + `trust` and never more than
  `trust_s`. It needs network time for that; without it the pairing page says so and offers no code.
- The service binds the key in the registry and issues the certificate **only after** a good `allow`. It is P-256, for
  exactly this key, common name the panel id, client authentication only (SRV-9). The panel refuses one for another key or name.
- A panel that has no certificate `certificate_wait_s` after `allow` drops the trust. A service that got no `done` waits
  the same time for the panel's `hello` on the other listener, which counts as `done`; after that it releases the row.
- A panel that was connected to another account asks once, naming both. On `allow` it adds `"released":<old panel id>,"release":<frame>`
  to `answer`, the old pairing's `release` (section 5). The frame's signature covers the panel id but does not show it, so the
  service needs `released` to know whose key verifies it. It ends the old connection before it binds the new one.
- `end` with `account` says that the registry will never bind this key: another account holds it, or it was removed while the panel
  was off. The panel drops the key, and the next exchange makes a new one.

### Limits
As in `values.json`, counted by the service for the agent's tool and the website together. A refusal by the person on
the panel is no wrong code. A window's name being unknown, taken back or wrong all read `code_wrong`, so nobody learns which names are live.

## 3. Connecting

Every connection starts with one signed exchange, and everything after it is bound to that exchange. A **frame** is

```
<signature, 86 characters> . <sequence> . <expiry> . <kind> . <payload>
```

with no spaces, decimal numbers without leading zeros, and the payload to the end of the message. The signature covers
these lines, joined by line feeds, then the frame from the sequence on:

```
lumilang-mcp-frame-1
<dn or up>
<panel id>
<pairing id>
<session id, or - where there is none yet>
```

What the lines name is known to both sides and not sent, so a frame moved to another panel, pairing, direction or
connection does not verify.

**Taking a frame.** In this order, and any failure drops it with no answer, only a count:
1. it was not retained, and has the form above;
2. the signature verifies: the panel with the MCP key it trusts and only while the trust lives, the service with the
   panel key bound at pairing, whatever certificate the sender holds. Nothing of the frame is read as a command before this;
3. the kind belongs where it came: `hello`, `welcome`, `no`, `call` and `release` have sequence 0 and no session, every other kind a session;
4. in a session the sequence is above the last one taken in that direction (it starts at 1, gaps are fine, at most 2^32 − 1);
5. the expiry has not passed and is at most `frame_expiry_max_s` ahead (`release`: `release_expiry_s`), with `clock_tolerance_s` as the reference has it.

A sender uses `frame_default_expiry_s`. A panel without network time takes nothing.

**The exchange.** The panel subscribes, then sends
`hello` `{"v":1,"r":<32 random hex>,"e":<a P-256 public key made for this connection>,"max":<largest frame it takes>}`.
The service answers with
`welcome` `{"v":1,"hello":<SHA-256 of the whole hello frame, hex>,"r":<32 random hex>,"e":<its own>}`,
and the panel takes only a welcome that names the hello it sent last, and only the first. Then

```
session id = SHA-256("lumilang-mcp-session-1" LF || SHA-256(hello frame) || SHA-256(welcome frame)), 64 hex
up key     = HKDF-SHA256(secret: ECDH of the two e, salt: the session id's 32 bytes, info: "lumilang-mcp-up-1"), 32 bytes
```

Both one-connection private keys are wiped once the up key is made. Nothing about sequences is ever written to flash.

- With no welcome the panel sends a new hello after each of `hello_retry_s`, then at the last of them.
- `no` `{"hello":…,"why":…}` in place of a welcome says why not; at `pairing_unknown` or `trust_ended` the panel disconnects and shows it, and keeps its own trust as it was.
- A service that lost its sessions, or its own connection to the broker, counts no panel as connected until it hears it, and sends `call` `{"r":<32 random hex>}`; a panel answers with a new hello, at most once in `call_answer_every_s`.
- After a lost connection the panel dials again after `reconnect_first_s`, doubling to `reconnect_max_s` with some
  randomness, so that a returning broker is not met by every panel at once.

**What the panel sends is encrypted** (`encrypt_up`). In a session its frame is sealed whole, signature included:

```
e . <sequence> . <AES-256-GCM of the frame, 16-byte tag last>
```

with the up key, the sequence as a 12-byte big-endian nonce, and `lumilang-mcp-up-1`, panel id, pairing id, session id
and sequence, joined by line feeds, as associated data. The sequence inside must be the one outside. The broker is left
with the topic, the size, the time and the count. A panel built without `encrypt_up` leaves out `e` in its hello and
sends plain frames; a service that wants encryption answers `no` with `encryption_required`, and one that sent `e` in
its welcome refuses a plain frame. What the service sends is signed, not encrypted: the broker's operator can read a screen.

Signing and taking a frame are one function each on both sides. Version 1 signs every frame. Should that cost too much
on the smallest chip, a later version may sign only `hello` and `welcome` and seal the rest under keys made there; nothing else would change.

## 4. Requests and answers

From the service. A request is known by its sequence; `re` in the answer repeats it.

| Kind | Payload | Permission |
|---|---|---|
| `screen` | the LumiLang document itself | `screens` |
| `state` | the state to merge into the shown agent screen | `screens` |
| `clear` | `{}` | `screens` |
| `tool` | `{"tool":<name>,"args":{"verb":<the whole control line, such as `TAP 160 120`>}}`; the first word is the verb a permission lists. What other arguments a tool takes is not defined yet: a panel whose image cannot run the tool answers `failed` | as `values.json` lists it |
| `ask-renew` | `{}` | none, see section 5 |
| `remove` | `{}` | none, see section 5 |

From the panel, all signed with the panel key:

| Kind | Payload |
|---|---|
| `status` | `{"until":<time>,"permissions":[…],"board":…,"fw":…,"width":…,"height":…}` first in every session and after every change |
| `answer` | `{"re":<sequence>,"ok":true,"data":…}` or `{"re":…,"ok":false,"why":<reason>}` with `permission` where that is the reason and `text` for a person |
| `input` | `{"id":<name>,"event":"tap"}` or `{"id":<name>,"event":"value","value":…}`, from an agent screen only. The name of a tap is what the document's `emit` gives; that of a value is the node's id, or its `emit` where it has none |
| `log` | `{"text":…}` while a log was asked for and `logs` is allowed |

- **Permissions.** The panel decides, on every request, whatever the service checked before. Pairing gives `screens`
  alone; stopping a script (`tools_without_permission`) needs none. A tool or verb in no list is refused with
  `unknown_tool`, so a new one starts as not allowed. The other permissions are allowed by hand on the panel, once, until switched off there; no message grants one. A refusal is a signed
  answer, `permission`, that names it; the service tells the agent where on the panel to allow it.
- A tool that reaches the network or Bluetooth from a script needs that permission too.
- A `tool` whose `values.json` entry says so works only while an agent screen is shown; otherwise `no_screen`. The panel says the same,
  to any verb that reads or touches the glass or asks how the panel is, while something of its own or another app is in front.
- Whatever a permission started ends with it, and all of it with the access: a script or plugin the agent started, the log level it set,
  its press. `scripts` starts no plugin that is the panel's own, and stops only what the agent started.
- A `screen` that is cleared, or whose access ends, before it was drawn is answered `failed`; the next one is taken at once.
- A panel that also has a home server refuses `screen` with `home_server` until it is decided who allows an agent's screen there (SEC-35).
- An `input` goes to the service only. It calls nothing in the home. A tap a tool injects never reaches a prompt, the MCP app or the mark that leads to it.
- Signing and checking take a good part of a second on the smallest chips, so the panel does both off the task that
  draws, and sends at most one `input` for a name per `input_every_ms`: a dragged slider reports its latest value, and always its last.
- A frame above the panel's `max` is not sent by the service; the agent gets `too_big` with the size.
- The service answers the agent `no_answer` after `answer_wait_s`, `not_connected` while there is no session.
- The service publishes only when the account owns the panel and the trust it knows has not ended.

## 5. The end, and more time

**Only the panel moves the end.** It holds `until` itself and also counts the hours it was powered; whichever runs out
first ends the trust. The service takes the end from `status` and never beyond now + `trust_s`. It has no message that extends anything.

- **Renewal.** In the last `renew_prompt_last_s` the panel asks its person, and the MCP app offers it at any time while
  the trust lives. A tap sets `until` to now + `trust_s` for the MCP key it already holds, and the panel sends `status`.
  `ask-renew` only makes the panel show that prompt: at most once in `renew_ask_every_s`, not before the last
  `renew_prompt_last_s`, not after a Decline. The code is not needed again. After the end it is.
- **Keys.** The MCP key is never replaced over the broker, whoever signs the request. A new MCP key takes a new code. The
  panel key stays until the account connection ends.
- **Certificate.** The panel renews it over HTTPS at the offer's `renew` address, signed with the panel key (SEC-13, SRV-9), while the
  trust lives: `POST` `{"id":<panel id>,"ts":<time>,"signature":…}`, the signature over `renew`, the panel id, `ts` and an empty
  line, joined by line feeds, and `ts` within five minutes of the server's clock. The answer is JSON; the panel takes
  `credential.leaf_pem`, checks that it is for its own key and name, and stores it before it dials again. It asks from
  `certificate_renew_after_s` after the certificate's start until `certificate_grace_s` after its end. `revoked`, `not_found` and
  `past_grace` are final, and only a new code helps; anything else, a lost answer too, is asked again later. The certificate before is
  admitted no longer, so the connection ends once and the panel dials again. This does not move the end. A certificate that lapsed
  meanwhile is replaced by the next pairing.
- **Expiry.** The panel drops the MCP key, the permissions and every agent screen, document and script, disconnects and
  stays off the broker. The panel key and certificate stay. The service signs nothing for the pairing any more.
- **Unpair on the panel.** As expiry, at once and offline too. The panel then owes the service a
  `release` frame, payload `{}`, no session: sent on its up topic when it can connect, or with the next pairing's `answer`.
  The service verifies it with the bound panel key, releases the row and revokes the certificate. The panel drops key,
  certificate and `release` when the broker refuses the certificate, or after `release_expiry_s`. That key is never used again.
- **Removal by the service** (website, account). The service stops signing for the agent at once, sends
  `remove`, and revokes the certificate without waiting for an answer. The panel does as at expiry and drops the panel key too.
  A panel that was off never hears it and keeps what it shows until its own end.
- **A deleted account.** Each of its panels goes as at a removal. The account service has this service forget the account the moment
  the deletion is confirmed, and deletes its own last row of it only once this service says that nothing is left: no pairing, no MCP
  key, no try with a code, no AI client.
- **What the service keeps.** The MCP key goes at the end of the trust, whatever ended it. A pairing past its end stays for
  `ended_kept_s` after `until`, without a key, to verify a late `release` and to show the person which panel it was; then the service
  ends the account connection too and deletes the row. The panel's next pairing then ends with `account` once, and it makes a new key.
  A row that waits for the account service's answer stays until that came.

## 6. Reasons

`why` in `values.json` lists them all. To the agent and the website, from the service: `code_missing` (open the MCP app
on the panel and give the code), `code_wrong`, `code_expired`, `limited` with `retry_after_s`, `waiting` (the panel is asking),
`refused`, `timed_out`, `panel_unknown`, `trust_ended` (pair again with a new code), `not_connected`, `no_answer`, and
every reason of an `answer`. A reader that does not know a reason treats it as `failed`. No reason carries the code, a key or the account.

## 7. What this does not do

- Whoever runs the broker can drop or delay messages, see sizes and times, and read screens sent to a panel.
- Whoever steals an MCP key controls that one panel, within its permissions, until its end or Unpair.
- The service gets the code, so a hostile service could pair the panel and show another account's name.
- A signature proves who sent a tap's report, not that a finger made it, when the panel's own firmware is replaced.
