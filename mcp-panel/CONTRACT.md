# The MCP service and a panel

An AI agent signs in to the MCP service with a person's account and asks it to show a screen on that
person's panel. The panel has no home server; it reaches the service through the panel entry at `lumilang.ai`, which neither of
them trusts. This file is what both sides build against. Version 3; status: draft for review, nothing speaks it yet. Version 2 signed every message with P-256 keys and left what goes to the panel readable at the entry; version 1 had a broker of its own with
client certificates and requests beyond screens; SEC-44 and SEC-45 decided against both, and no released panel spoke it.

- `values.json` holds every number, message kind and reason. Entries under `proposed` may still change, so
  each side keeps them in one place. Names in `code font` below that end in `_s`, `_ms` or `_max` are entries there.
- `suite.json` lists what has to be tested on each side, and where a test is missing; `../vectors/mcp-session.json` holds the session cases both sides run.
- `../vectors/mcp-panel.json` holds the test vectors, `../tools/mcppanel.py` is the reference that makes and checks
  them. **Both sides run the vectors in their own tests**, either by reading the file or with
  `python3 tools/mcppanel.py check --with "<your program>"`.
- Reused, not repeated here: the code exchange of SEC-36, and the registry and first-claim rule of SEC-11.

## Words

| Word | Meaning |
|---|---|
| panel key | an ECDSA P-256 key the panel makes for this connection and never sends. It is not the key a panel's home server knows it by, so pairing, Unpair and a new panel key change nothing there |
| panel id | the first 16 bytes of SHA-256 over the panel key's DER SubjectPublicKeyInfo, lowercase hex |
| link key | an X25519 key the panel makes for one pairing and uses for section 3 alone |
| MCP key | an X25519 key the service makes for one pairing and uses for section 3 alone |
| pairing id | 32 hex, derived by both sides from the exchange, never sent in the clear |
| account connection | the registry row and the panel's login; it lasts until released, removed or revoked |
| hold | a finger, knob or button of the panel kept down for `hold_ms`; nothing sent to the panel counts as one (SEC-41, SEC-63) |
| trust | the panel acting on what comes in a session with the MCP key; it ends at a time the panel holds |

Bytes in JSON are lowercase hex, except keys, signatures and passwords, which are base64url without padding. A public P-256 key is its 65-byte uncompressed point, an X25519 key its 32 bytes (RFC 7748), a signature raw `r || s` over SHA-256. JSON is UTF-8 with no
duplicate names; a reader ignores names it does not know. Times are whole seconds since 1970.

Only library functions are used: X25519, SHA-256, SHA-512, HMAC-SHA256, ECDSA on P-256 and AES-256-GCM. The connection's exchange is a published one, Noise's KK (section 3). The one part no library has, CPace's map from a code to a curve point, is the one SEC-36 already uses.

## 1. The panel entry

One address, `wss://<service>/api/lumilang/mqtt` on port 443: MQTT 3.1.1 in binary WebSocket messages, subprotocol `mqtt`. It belongs to the servers behind
`lumilang.ai` (SEC-45); there is no other host, port or client certificate. The address is built into the panel's firmware, and the panel
checks the certificate against the public authorities and that name from its first connection on, before it shows a code. It never dials without TLS.

| Who | Login | May publish | May subscribe |
|---|---|---|---|
| a panel offering a code | user `pair`, no password; client id `pair-` and 32 random hex, new for each connection | `pair/<client id>/up` | `pair/<client id>/dn` |
| a paired panel | user and client id: the panel id; password: the one from its pairing (section 2) | `mcp/<panel id>/up` | `mcp/<panel id>/dn` |

Nobody else gets a login: no agent and no person. How the MCP service reaches the entry is theirs to arrange inside the servers and is not reachable from outside.

- Any other topic, a wildcard, a retained message or a last will ends the connection. Neither side acts on a retained message.
- The entry keeps a password only as its SHA-256 and compares in constant time. A connection with a panel's right password replaces that panel's
  older one; one with a wrong password touches nothing.
- The entry holds no signing key and never sees a code. What it passes on, the other side judges by its session keys (section 3).
- Its limits are SEC-42's: `login_wait_s` to log in, `message_up_max` bytes, `messages_per_second` and `bytes_per_minute` from a panel, and
  connections per address, per block, per panel and in total. A connection over a limit ends itself only. Places are kept for paired panels:
  guests have `connections_guest_max` of them, and connections that have not logged in yet, a paired panel's own among them, `connections_unknown_max`.
- When the places for guests or for connections not logged in yet are full, a new one takes the oldest of the IPv4 /16 or IPv6 /32 that holds the most, in IPv6 of the
  /48 that holds most of it, never one with an exchange running. So a few networks can fill neither.
- One IPv4 address or IPv6 /64 holds at most `waiting_panels_per_address` guests at once, and one IPv4 /24 or IPv6 /48 at most
  `waiting_panels_per_network`, because one customer of a provider may hold a whole /48. A guest stays at most `guest_max_s`.
- A refusal that means "busy" is CONNACK 3, and the panel dials again as after a lost connection. CONNACK 4 or 5 means that the login is not known (section 5).
- QoS 0 for all but `release`, which is QoS 1. A lost connection starts a new session (section 3), in which a repeated message is refused anyway.
- A panel whose trust has ended or was never given does not log in, but for delivering a `release`.

**What this link carries on the panel.** Only the topics above. The panel subscribes to none of the topics by which a home server controls it: no
control line, update, power, brightness or output. That is the panel's own doing and holds whatever the entry or the service sends (SEC-44). A panel
has one server: with a home server kept, it does not open this link.

## 2. Pairing

### The code
Ten digits, shown as `4821 730 265`. A reader removes spaces and hyphens. The first four name the **window** and are given by the service, the other six
are secret and drawn on the panel from its hardware's random numbers.

Each code has a window of its own. While the pairing page is open the panel asks for a new one every `code_new_every_s`
and keeps the one before it, so two codes work at a time. A code is good for `code_valid_s` from the moment it is
shown, on the panel's own clock; the service ends the window that long after naming it, and gives its name to no other panel for `window_rest_s` more. Leaving
the page, a restart and an accepted pairing end every code. No message carries the six secret digits: the service has them only from the
agent or the person who typed them, and neither logs nor stores them.

There are 10,000 names, so nobody may gather them. A connection holds two at most and gets a new one no sooner than `code_new_every_s` after the last; one
address gets `windows_per_address` and one network `windows_per_network` in `windows_count_s`, counted over connections, so reconnecting starts nothing
anew. Above `windows_max` names in use, each new one takes a name of the IPv4 /16 or IPv6 /32 that holds the most: the
oldest one there, in IPv6 of the /48 that holds most of it, and never one with an exchange running. The panel that loses it gets `end` with `expired`.

### Messages
JSON, at most `pairing_message_max` bytes, on the guest's two topics. `t` names the message, `n` the panel's nonce for
the window. A window has one exchange at a time: while one runs the service sends no other `begin`. A second try waits for it to end and
then runs, or reads `code_wrong` when the wait of a normal answer is over, so it neither ends the first nor learns that the name is live.

| # | From | Message |
|---|---|---|
| 1 | panel | `{"v":3,"t":"open","n":<32 hex>,"board":<text>,"fw":<text>}` a window is wanted; `n` is fresh for each; both texts hold 1 to 64 printable characters, `unknown` where the panel has no name for its board |
| 2 | service | `{"t":"window","n":…,"name":"4821"}` or `{"t":"end","n":…,"why":"busy"}` |
| 3 | service | `{"t":"begin","n":…,"s":<service nonce, 32 hex>,"y":<share, 64 hex>,"service":<host name>,"account":<16 hex>}` once a code for this window arrived |
| 4 | panel | `{"t":"share","n":…,"s":…,"y":<share, 64 hex>,"pk":<panel key>,"link":<link key>,"sig":<signature>,"tag":<64 hex>}` |
| 5 | service | `{"t":"offer","n":…,"s":…,"offer":<sealed>}`, or `end` with `code` |
| 6 | panel | `{"t":"answer","n":…,"s":…,"a":"allow","until":<time>,"tag":<64 hex>}`, or `a` `refuse` or `timeout` with `until` 0; `released` and `release` too when it leaves another account. The tag covers both |
| 7 | service | `{"t":"bound","n":…,"s":…,"tag":<64 hex>}`, or `end` with `account`, `limit` or `fault`; the panel leaves and logs in as itself |

`account` is an opaque name the service keeps for an account and tells nobody else what it stands for. When it is the
account the panel is already connected to, the panel uses the panel key it has; otherwise it makes a new one.

### The exchange
It is SEC-36's CPace-X25519-SHA512 with the same framing and labels, so its code is used unchanged, with these inputs:

- password: the ten digits as read;
- the panel's text: its nonce for the window, the 32 hex as sent in `open`. The service sends its share before it can know
  which key the panel will use, so the panel id cannot stand here; the share's tag and `sig` bind the key;
- the server's text: `mcp3.<service>.<window>.<account>`, at most 127 bytes; no home server's id begins like this;
- session: the panel's nonce, then the service's. The service is the first party.

Both sides then hold one 64-byte `secret`, or two that differ. A share of low order ends the exchange. A tag named L
over a text is `HMAC-SHA256(HMAC-SHA256(secret, L), text)`, compared in constant time:

| Message | Label | Text |
|---|---|---|
| `share` | `mcp-share` | `pk` `.` `link` `.` `sig` |
| `offer` | `server-tag` | the sealed bytes, as in SEC-36: `<tag>.<sealed, hex>` with the key `login` |
| `answer` | `mcp-answer` | `a` `.` `until` `.` `released` `.` SHA-256 of `release` in hex, with `-` for each of the last two when it is not there |
| `bound` | `mcp-bound` | `ok` |

`sig` is the panel key over `lumilang-mcp-bind-3`, the panel's nonce, the service's nonce, the public key and the link key, joined by
line feeds. So nobody ties a link key of their own to a panel key that is registered already; the registry is given the link key for this check and does not keep it. It is the fresh proof of the key that SEC-11 asks for before a key joins an account.

The offer's text is `{"v":3,"pairing","panel","mcp","password","label","trust"}`: the pairing id, the panel id, the MCP key, the panel's
password for the entry (32 random bytes), the account's display name to show (cleaned and cut as `ai` is, section 4) and the length of trust. Whoever
holds a panel whose code somebody was talked into typing sees that name; it and the opaque `account` of `begin` are all a panel gets of the account before Allow. It names no address: the panel stays on the one in
its firmware. The pairing id is the first 32 hex of `HMAC-SHA256(secret, "mcp-pairing")`.

**Check digits.** The first 8 bytes of `HMAC-SHA256(secret, "mcp-check")` as a big-endian number, modulo 10,000, in four digits. The panel shows them on the Allow
page; the service gives them to whoever typed the code, the AI app or the website, which show them to the person. Someone else who saw the code and typed it first
has another account and so another secret: the person sees digits that are not theirs, and a name that is not theirs. The digits are no protection against whoever runs the entry **and** knows the code (section 7).

**Why nobody in between can put in a key of their own:** the share's tag covers the panel key and the link key, and the offer's covers the
MCP key, the password and the panel id, all under a secret only the code gives. The panel takes an offer only
when its `v` is 3, its tag verifies and it names the panel's own id and the pairing id it derived; the service takes a key only
when tag and `sig` verify and both name it.

### What each side then does
- The panel sends `share` within `share_wait_s` of `begin`. The service answers every try that failed at that same moment,
  whatever was wrong, so the time tells nobody which names are live. A slower panel's code counts as not tried.
- The panel counts an exchange **before** it sends `share`. After `failed_exchanges_per_code_on_panel` without a good offer, over
  every code of the page together, it ends the page and offers no code until somebody asks for one by hand on the panel: a stranger
  guesses with a chance of 3 in a million per press of a person, and still meets the question on the glass. The service counts a wrong tag in
  `share` as a wrong code. Both can tell a wrong code only as a tag that does not verify.
- On the website the person first says that this is their panel. The service holds the `offer` back until then, for at most
  `bound_wait_s` less `offer_hold_less_s`; the panel gives an exchange without an offer up after `bound_wait_s`.
- A good offer uses up the code and ends the other one. The panel then shows the label and the check digits, asks whether both are the person's own, and offers Allow and Refuse. Allow takes a hold; Refuse is a press and has the
  focus first on a panel without touch. `ask_timeout_s` without an answer is `timeout`.
- On `allow` the panel stores its link key, the MCP key, the pairing id and the end, `until` = now + `trust` and never more than
  `trust_s`. It needs network time for that; without it the pairing page says so and offers no code.
- The service binds the key in the registry and stores the password's SHA-256 **only after** a good `allow`, then sends `bound`.
- A panel that has no `bound` `bound_wait_s` after `allow` drops the pairing. The service waits the same time after `bound` for the panel's first
  `status` as itself; without it, it releases the row. A panel whose login is refused before its first good message from the service in a session drops the pairing too. So a
  restart or a lost message on either side ends with both paired or neither.
- A panel that was connected to another account asks once, naming both. On `allow` it adds `"released":<old panel id>,"release":<release>`
  to `answer`, the old pairing's `release` (section 5) in base64url. Its signature covers the panel id but does not show it, so the
  service needs `released` to know whose key verifies it. It ends the old connection before it binds the new one.
- `end` with `account` says that the registry will never bind this key: another account holds it, or it was removed while the panel
  was off. The panel drops the key, and the next exchange makes a new one.

### Limits
As in `values.json`, counted by the service for the agent's tool and the website together. A refusal by the person on
the panel is no wrong code. The total counts only tries that reached a live window, and past it only accounts with a wrong try of their own in that time are refused, so that nobody can use it up for others. An address and its network count only for codes typed on the website. A try through an AI app comes from that app's servers, which many people share, so it counts for the account and in the total only. A window's name being unknown, taken back or wrong all read `code_wrong`, so nobody learns which names are live.

## 3. Connecting

Every connection starts with one exchange of two messages. It proves both ends to each other and gives each connection keys of its own; everything after it is
encrypted and authenticated with those keys, in both directions. No message is signed but `release` (below).

### The exchange
It is **Noise_KK_25519_AESGCM_SHA256** of the Noise Protocol Framework, revision 34 (2018-07-11, noiseprotocol.org/noise.html), unchanged. That text and not this one
defines every step; names in capitals or `code font` here are its names. In KK both ends know the other's lasting key before they start, which pairing gives them:

| Noise's name | Here |
|---|---|
| initiator | the panel, always |
| responder | the MCP service, always |
| initiator's static key `s` | the panel's **link key**: X25519, made by the panel for one pairing |
| responder's static key `s` | the **MCP key**: X25519, made by the service for one pairing |
| `prologue` | the text `lumilang-mcp-3`, `<service>`, `<panel id>`, `<pairing id>`, joined by line feeds, with none at the end. `<service>` is the host name in the panel's firmware; the panel refuses a `begin` that names another |
| payloads | JSON, below |

```
-> e, es, ss    hello
<- e, ee, se    welcome
```

**Sources of the parts.** The pattern, the key schedule, the nonce form and `Split()`: Noise revision 34. X25519: RFC 7748. AES-256-GCM: NIST SP 800-38D. SHA-256: FIPS 180-4.
HMAC: RFC 2104. HKDF, as Noise uses it: RFC 5869. The panel has all of them already, for SEC-36 and TLS, through PSA; the service has them in `node:crypto`. A `DH()` whose
output is all zeros ends the exchange. Neither side brings a cipher, a curve or a derivation of its own, and neither offers a choice of them.
Both sides run the published vectors for this very name, from the cacophony and snow projects, before any vector of ours.

### What goes over the wire
The payload of each MQTT message on `mcp/<panel id>/…` is bytes, not text:

| Bytes | Message | From |
|---|---|---|
| `03 01`, then the first Noise message | `hello`; its payload `{"at":<time>,"max":<largest message it takes>}` | panel |
| `03 02`, then the second Noise message | `welcome`; its payload `{}`, or `{"no":<why>}` | service |
| `03 03`, `n` in 8 bytes, big-endian, then a Noise transport message | a **part** of a message | both |
| `03 04`, nothing after it | `call` | service |
| `03 05`, a signature in 64 bytes, then an expiry in decimal digits | `release` (section 5); all of this, the two first bytes too, is what `answer` carries | panel |

The first byte is the version of this contract. A `hello` or `welcome` has at most `handshake_message_max` bytes, these two included; its payload is a JSON object, and in `hello` both `at` and `max` are whole numbers and `max` is above 0. A message that starts otherwise, or is not of its form, is dropped without an answer and only counted.

### Keys, and what each is bound to
| Key | Made | Lives | Bound to |
|---|---|---|---|
| panel key (ECDSA P-256) | by the panel, one for each account connection | until that connection ends | the registry row (SEC-11). Signs `share` and `release`, nothing else |
| link key (X25519) | by the panel, one for each pairing, in `share` | in the panel's secret storage, until the pairing ends | the pairing: the tag of `share` covers it |
| MCP key (X25519) | by the service, one for each pairing, in `offer` | in the service's store, until the pairing ends | the pairing: the tag of `offer` covers it |
| `e` of each side | new for each exchange, from the system's cryptographic random numbers; on the panel from the generator PSA uses, seeded from the hardware's entropy source, which `esp_random` has only while a radio or the SAR ADC source is on. The panel makes no key before that generator was seeded while such a source was on | in memory, until `Split()` or the next try | one exchange |
| two transport keys | `Split()`: the first for up, the second for down | in memory, until the session ends | both lasting keys, both `e`, the prologue, and one direction |

- **Both identities**: the transport keys come from both static keys, as KK mixes them. The panel id, the pairing id, the service and the version stand in the prologue, which is not in the keys but in the hash both
  handshake messages are checked against: with another prologue on either side the exchange fails and there is no session.
- **One connection:** both `e` are new each time, so no two sessions share a key, also not after a restart or with a store set back to an older copy.
- **One direction:** each key encrypts one way only. Neither end can be sent its own messages back.
- No key of the exchange is used for anything else, and none of SEC-36's keys is used here.

### Counting: no message twice, none out of turn
- `n` is Noise's nonce. Each side counts its own from 0, one up for each part, and writes the number beside it, as section 11.4 of Noise allows. The sender raises `n` **before** the part leaves.
- The receiver takes the first part of a session with any `n`, 0 included, and every later one only when its `n` is above the last it took; only then it decrypts. It remembers `n` only after the part decrypted, so a false one moves nothing. Gaps are fine: a lost part stays lost.
- The highest `n` sent or taken is `number_max`, 2^32 − 1. A side that has used it sends nothing more in this session: the panel starts a new exchange, the service sends `call`. The counters stand in memory only.
- A part holds one byte, `1` for the first part of a message plus `2` for the last, and then up to `part_down_max` or `part_up_max` bytes of the message; with any other value of that byte it is dropped. The parts of one message have consecutive `n`.
  A gap throws away what was gathered. A first part throws it away too and begins the new message. A part that is not a first one and continues nothing is dropped. The first part holds the whole expiry and kind, or it is dropped.
- The receiver has a largest message: the panel's is `max` in its `hello`, the service's is `message_up_whole_max`. It is checked **before** a part is added; more bytes throw away what was gathered. One message is gathered at a time.
- **Nothing of a message is acted on, shown or answered before its last part was taken.**
- A message is `<expiry>.<kind>.<payload>`. Its number, which `re` in an answer repeats, is the `n` of its first part, and names a message of the same session only. Its expiry is judged **when the last part was taken**, before anything is acted on, and what is half gathered is thrown away when its
  expiry passes. So whoever runs the entry can hold a message back, but no part of it for longer than that.
- An expiry is good when `now − clock_tolerance_s ≤ expiry ≤ now + frame_expiry_max_s + clock_tolerance_s`, on both sides alike. A sender uses its own time + `frame_default_expiry_s`. A panel without network time takes nothing and sends no `hello`.

### Starting, starting again
- The panel subscribes, then sends `hello`. With no good `welcome` it makes a new `e` and a new `hello` after each of `hello_retry_s`, then at the last of them. It wipes the `e` before, so it takes only the answer to its last one.
- **A message that does not decrypt changes nothing**: both sides read a handshake message on a copy of their state and keep the copy only when it verified.
- The service first counts: a panel gets `hellos_per_minute`, checked before any computing; one more is dropped. It takes a `hello` whose `at` is within `clock_tolerance_s` of its own clock before or after, plus `frame_default_expiry_s` for one that was on its way, and each only once:
  it remembers a hash of it for as long as its `at` can be good. To one outside that time that verifies it answers `{"no":"clock"}`. So both ends that have a session also take each other's messages.
- The service's answer is a new session that **waits**, beside the old one. Only one waits for a panel, the newest. The first part from the panel that decrypts in it makes it **the** session and ends the old one; the panel sends `status` at once for that. Until then the service sends nothing in it but the `welcome`.
  So a `hello` sent again or held back by somebody else ends nothing that works, and neither does one from a thief of the MCP key alone (Noise, section 7.7: the first message of KK is open to that).
- A session that waits longer than `session_wait_s` is wiped.
- **Both ends find back to one session.** When the service drops a waiting session so, or gets a part from the panel that decrypts neither in the session nor in the waiting one, it sends `call`, at most once in `call_answer_every_s`. A part dropped only because its `n` is not above the last causes none.
  And the panel sends `status` again when it got nothing in a new session for `answer_wait_s`, and after a second time without an answer a new `hello`; the service answers every `status` with the kind `heard`, after a pending `end-approval`. It takes `statuses_per_minute` of them from a panel and passes over the rest, so a panel sends fewer, and its last state always.
- The panel's old session goes with the first good `welcome`.
- **A new session, for whatever reason, ends what was open in the old one**, on both sides: every question, every design that waits, every message half gathered. Nothing of it is answered, drawn or sent later, and a press on a question of the old one does nothing.
  What is on the glass, the trust and an approval stay as they are.
- After a lost connection, a restart or a new version on either side there is no session: nothing is resumed, and a new exchange starts. After a lost connection the panel dials again after `reconnect_first_s`, doubling to `reconnect_max_s` with some randomness, so that a returning entry is not met by every panel at once.
- The panel starts a new exchange also when a session is older than `session_max_s`, at a moment when no question is open.
  Each side ends and wipes a session `session_end_after_max_s` after `session_max_s`, the panel too, whether or not a new one stands; the age is measured on a clock that cannot be set back. So a stolen transport key opens a day at most.
- `{"no":…}` in `welcome` says why there is no session, and gives none; the panel shows it, keeps its own trust as it was, and tries again after `reconnect_max_s`. The reasons are `clock`, and `trust_ended` as long as the service still has the MCP key. Without that key the service is silent, and the panel's own end holds.
  A `no` ends and displaces no session at the service, running or waiting. On the panel it does not count as a good `welcome`: an old session goes on until its own end. After `clock` the panel asks for network time again before its next `hello`.
- `call` asks for a new `hello`: when the service lost its sessions or its own connection to the entry, and in the two cases above. After such a loss it counts a panel as not connected until it hears it.
  While the service has no session for a panel whose trust it holds as running and which is not switched off, it repeats `call` after `call_answer_every_s`, doubling to `reconnect_max_s`, until a session stands. `call` is **not authenticated**: a panel answers with at most one `hello` in `call_answer_every_s`, and its
  session goes on until a good `welcome` came. A false one costs an exchange, and with it a question that was open: whoever runs the entry can stop a message anyway.
- **A login that is refused** (CONNACK 4 or 5) is no proof of anything, since the entry says it. A panel whose pairing was once in use keeps it, says on its AI page that the service does not know it, and dials again after `reconnect_max_s`; only its own end, a person at the panel or `remove` in a session drops the pairing. The two exceptions are in
  sections 2 and 5: before its first good message from the service in a session, which the panel stores as having happened, and when all it has left to say is a `release`.

### Wiping
- Each `e`, the chaining key and the handshake hash: as soon as `Split()` is done, the exchange fails or a new one starts.
- The transport keys on the panel: when its connection to the entry is lost, a new session begins, the session is too old (above), or the trust, the pairing or the account connection ends, and at Off.
- The transport keys in the service, which is not told when a panel leaves the entry: when a newer session took over, a waiting one ran out, the session is too old (above), its own connection to the entry is lost, or the pairing ends or is switched off.
- The link key: from storage, when the pairing ends in any way (section 5). The MCP key: the same, from the store.
- Wiping means overwriting in a way the compiler keeps (`mbedtls_platform_zeroize` on the panel). In the service's language a copy may stay in memory until it is reused; it writes no session key to disk, a log or an error text.

### Version 2 is refused
Nothing is negotiated. The version stands in the wire's first byte, in the prologue, in the server's text of the pairing code's exchange (`mcp3.…`) and in `open`. The service answers an `open` with another `v` with `end` and `version`, drops frames of version 2 like noise, and
deletes pairings of version 2 when it starts; the panel does the same with what it kept. No released panel spoke version 2.

## 4. Requests and answers

From the service. A request is known by its number (section 3); `re` in the answer repeats it. This table is all an agent can ask of a panel (SEC-44); there is
no permission that adds to it.

| Kind | Payload |
|---|---|
| `screen` | `{"agent":<connection>,"ai":<name>,"design":<name>}`, a line feed, then the LumiLang document itself. `agent` is 32 hex by which the service names one AI connection: one sign-in of one AI app to one account, and never the same for two. `ai` is what the AI app calls itself, `design` what the agent calls the design; each 1 to `shown_name_max` characters, none of them a control, format, private or unassigned one (Unicode category C), so none that is invisible or turns the direction |
| `state` | `{"agent":<connection>,"state":{…}}`: the values to merge into the agent screen that is shown |
| `clear` | `{"agent":<connection>}` |
| `end-approval` | `{"agent":<connection>}`: the person ended the approval on the account page, or that sign-in is over; there is no kind that gives, changes or lengthens one |
| `heard` | `{}`: the answer to a `status`; nothing else comes of it |
| `ask-renew` | `{}`, see section 5 |
| `remove` | `{}`, see section 5 |

From the panel, all in a session:

| Kind | Payload |
|---|---|
| `status` | `{"until":<time>,"board":…,"fw":…,"width":…,"height":…}` first in every session and after every change; while an approval runs also `"approval":{"agent":…,"until":<time>}` |
| `asking` | `{"re":<number>,"design":<hash>}`: the person is asked about this `screen`; its `answer` follows. `<hash>` here and below is the SHA-256 of the document, in hex |
| `answer` | `{"re":<number>,"ok":true,"data":…}` or `{"re":…,"ok":false,"why":<reason>}` with `text` for a person; to a `screen` with `"design":<hash>` too |
| `undone` | `{"design":<hash>}`: the person took it back |
| `input` | `{"agent":<connection>,"design":<hash>,"id":<name>,"event":"tap"}`, or with `"event":"value","value":…`, from an agent screen only; the service gives it to that connection and to no other. The name of a tap is what the document's `emit` gives; that of a value is the node's id, or its `emit` where it has none |
| `off` | `{}`: the person switched AI off on the panel, see section 5 |

### A person at the panel decides what is shown
Pairing lets an agent **ask** to show a design; it shows none by itself. The answer is given on the panel's own glass and nowhere else (SEC-71).

- A `screen` that passes the checks below, and for which no approval runs, is held, not drawn, and the panel sends `asking`. The panel's own page names the
  AI (`ai`), the design (`design`) and the account whose access it uses, and says so when no design of this connection was shown since the pairing. The two
  names are shown as the AI's own words. It says before the press where Undo leads: the design before, or the home screen. It offers:
  - **Show**: this design once. It has the focus on a panel without touch.
  - **Always show for** `approval_days`: this design, and later ones of this AI connection, for that time.
  - **Not now**: `declined`; the design is dropped and what was shown before stays.
- Only a press made on the panel answers, and only one that began at least `prompt_deaf_ms` after the page appeared; "Always show for" takes a hold.
  No website, tool, message, script or tap sent from afar answers.
- `design_ask_timeout_s` without an answer is `timed_out`, and the design is dropped. Nothing dropped is shown later.
- One question at a time. A newer `screen` of the same connection takes the place of the one asked about, which is answered `replaced`; the page and its
  `prompt_deaf_ms` start anew, so a press meant for one design never answers for another. Another connection's is answered `busy`: it cannot slip its design
  under a question the person is reading.
- Show is for that one document, by its SHA-256. A changed version asks again. The document on the glass already is `ok` at once and changes nothing.
- While the panel's own pages, another app in use or a touch in the last `quiet_before_ask_s` has the glass, a question waits; its time starts when it
  shows. A design under an approval waits the same way, for at most `design_ask_timeout_s`, and the approval is judged again at the moment it would be drawn; the panel sends `asking` for it too, so that the service goes on waiting for the answer.
- Taps and values within `prompt_deaf_ms` after a design appeared are not sent: they were meant for what was there before.
- **Undo** is on the band as long as the design is shown, however it got there. It removes the design at once, puts back the one before where
  the panel has the memory to hold it, else the panel's home screen, and sends `undone`. One design is held, so a second Undo leads to the home screen. Under an
  approval "End now" stands beside it, since the design before may be of the same AI.
- After `declined`, `timed_out` or `undone` every `screen` is answered `busy` for `design_ask_gap_s`, and each further one in a row doubles that time.
  After `design_asks_in_a_row` without a yes the panel asks nothing more until the person opens its AI page. A `replaced` question goes on with the time of the first. These count
  over all connections, for questions. The designs of the connection with a running approval are held up by an `undone` of its own alone, so no other connection can silence it.
- A panel takes `screens_per_minute` and `states_per_second` of each connection, and twice that of all together, and answers `busy` above it; the service holds the same limits. The
  connection with a running approval keeps its own share, whatever the others use. Presses on the band, the AI page and
  Settings are handled before any message (SEC-46).

**An approval** is what "Always show for" gives. While it runs, a `screen` of that connection is drawn without a question.
- The panel alone gives it, holds it and judges it. It is bound to the pairing id and to `agent`; one is kept, and a newer one takes its place.
- Its end is fixed at the press: the time chosen, but never later than the access ends as it stands then (section 5). The page shows that date before the press. A later renewal of the access does not move it.
- It ends at the earliest of: that time, the end of the access, "End now" on the panel, `end-approval`, Off, Unpair, and a new pairing with the same or
  another account. `agent` stays the same while a sign-in's tokens are refreshed; an AI that signs in again has another. The service then sends `end-approval` for
  every older connection of that AI app, which is one with the same registered client or the same name, in doubt the same, and no design of it until the panel has confirmed. The older
  connection, perhaps the same app on another device, may ask again. A connection is served no more, and its approval ends the same way, when the person signs the AI out or removes it.
- **What it showed ends with it.** Once an approval has ended, for whatever reason, a design drawn under it takes no more `state` and sends no `input`. "End now", `end-approval`
  and Off remove it from the glass, and the panel forgets a design held for Undo that was drawn under it; at its own end it stays, still, and the band says that the approval has ended.
- The service stops designs of that connection the moment the person ends the approval on the account page, whether the panel is connected or not. It keeps the `end-approval`
  until the panel's `status` no longer names the approval, sends it before anything else in each new session, and the page says that the panel has not heard it yet.
- A store set back to an older copy has forgotten ends. So the service writes beside its store, where a copy of the store does not reach, a number that only grows, and compares both at its start. It is raised before every write that ends something (an approval, a sign-in, a trust, a pairing), first beside the store, then in it, and only then is the end confirmed to anybody. When either write fails, the numbers stay unlike until the next start.
  If the two differ or one is missing, the store counts as older: the service then opens no session before the account service has confirmed the pairing's row, and sends `end-approval` for an approval named in the first `status` of each pairing after that start, and ends every AI connection it holds, so each signs in again;
  the pairing is then marked as done in the store. At that start the service first marks every pairing as not yet done, in the store, and only then sets both numbers to one new value above either; a pairing's mark outlasts further starts.
- Its end is a time on the clock, and beside it the powered hours are counted down in storage: each hour is taken off **before** it is used, so a restart costs up to
  an hour and never gives one. Beside each approval the panel stores the latest time it has seen since the press, with each of these writes. It moves that
  time on only when a good message's expiry agrees with the clock (section 3), so one false network time locks nothing for good, and it starts anew at the next press. While the clock is
  behind it by more than `clock_tolerance_s`, or there is no network time, no approval counts. So neither a clock set back, a restart, a power cut nor all of them together lengthen
  it, as long as the service is honest about the time: days without power are counted by the clock alone, and with a clock set back far no message's expiry is good.
- Nothing extends it: not use, a newer design, a renewal of the access or any message. More time takes a new answer to a new question, after it has ended.
- While it runs the panel says so in its Settings and on its AI page, with the AI's name, the end and "End now"; Settings can be reached from every agent screen.
  The account page shows it and can end it. It cannot give one.

### Rules for every request
- **An agent screen is drawn without a loader and without a script.** The panel fetches nothing for it, whatever address stands in the document or comes later through
  `state`: showing a screen is no permission to reach the home's network. What a document may hold is a list of allowed kinds, bindings and actions, and everything else is refused with
  `document`, so a kind the format gains later starts as not allowed. The list is `design` in `values.json`, and the next section says what it means. `state` can bring values, never a kind, a binding, an action or an address.
- `state` changes values of the shown design and asks nothing. It is taken only from the connection whose design is shown, so it names `agent`,
  as `clear` does; another connection's is refused with `no_screen`. Without a shown agent screen it is refused with `no_screen`, while a question stands too.
- The panel refuses any other kind with `unknown_kind`, so a new one starts as not allowed.
- An agent screen is laid out below a band the panel draws itself, which says that an AI made it and leads to the AI page (SEC-46).
- An `input` goes to the service only. It calls nothing in the home. A tap sent from afar never reaches a question, the AI page or the band.
- The exchange of section 3 takes a good part of a second on the smallest chips, so the panel does it off the task that
  draws. It sends at most one `input` for a name per `input_every_ms`: a dragged slider reports its latest value, and always its last.
- A message above the panel's `max` is not sent by the service; the agent gets `too_big` with the size.
- The service answers the agent `no_answer` after `answer_wait_s` without `asking` or `answer`, `not_connected` while there is no session. After `asking`
  it says `waiting`, and that a person at the panel has to press Show.
- The service publishes only when the account owns the panel and the trust it knows has not ended.
- What a panel sends is untrusted: the service takes only the fields above, at their types and lengths, and marks them to the agent as data.

### What a design may hold
`design` in `values.json` lists it, and a document member, element, action, picture source or verb the list does not name is refused with `document`. Which other members an element has is the format's; the panel refuses one it does not know, and one
  added to the format is judged before a service takes it. The service judges the text it is about to send, and the
panel judges the text it was sent: neither relies on the other. Without Home Assistant nobody else looks.

- **Members of the document**: `top`. So no `script`; no `shared`, which other parties would write to; no `on`, whose swipes would take the place of the
  panel's own way back and home; no `components`: parts are written out before sending. `members_refused` stand nowhere.
- **Elements**: `kinds`, by `type`, wherever they stand: in rows, overlays and drawings too. An `input` takes `input_kinds`; a design never asks for a password or a PIN.
- **Actions**: `actions`. `emit` reaches the service only; `set` writes the design's own state. Beside them an action may carry a movement, `action_looks`. No `nav`, and no `emit` whose
  name is one of `verbs_refused`, or starts with one of them that ends in a dot, under which a panel's own pages move; a name put together from values begins with a fixed part and a dot (`pick.{.key}`).
- **A picture** is an icon's name (`icon_name`), a choice between names that all stand in the document, or pixels inline as `data`. No link, no content hash, and **no value**:
  neither `state` nor anything a panel or a home reports ever becomes a picture's source, since asking for it would carry the value out.
- **Icons** may come with the document (`icons.pushed`, inline `data`), never from a `provider`.
- **Values of the panel** (`g.…`, and `tick`): `globals` alone, which is the time. A design that could read another one could send it with a tap.
- The panel draws it with the loader off, so a source this list missed still loads nothing.
- A yes is for the document. Its `state` comes from the AI without a question, at first and as long as the design is shown: every text, number, colour, size and place it binds, the rows of its
  lists, and which of its own parts and icons are seen. It adds no part, picture or action.
- When a sign-in is over, the service sends `clear` after `end-approval`, and both again until the panel has answered, so that a design shown once goes too. Either
  message also drops a question about a design of that connection, which is answered `declined`: no later press shows it.

## 5. The end, and more time

**Only the panel moves the end.** It holds `until` itself and also counts the hours it was powered, each taken off in storage before it is used, and the latest
time it has seen since the pairing, as for an approval (section 4); whichever runs out first ends the trust. The service takes the end from `status` and never beyond now + `trust_s`. It has no message that extends anything.

- **Renewal.** In the last `renew_prompt_last_s` the panel asks its person, and its AI page offers it at any time while
  the trust lives. A hold sets `until` to now + `trust_s` for the MCP key it already holds, and the panel sends `status`.
  `ask-renew` only makes the panel show that prompt: at most once in `renew_ask_every_s`, not before the last
  `renew_prompt_last_s`, not after a Decline. The code is not needed again. After the end it is.
- **Keys.** The MCP key and the link key are never replaced over the link, whoever asks. A new MCP key takes a new code. The
  panel key stays until the account connection ends.
- **Password.** It ends with the account connection. Who has it can take the panel's place at the entry: throw the panel off the link and receive what is sent meanwhile, which they cannot read. Without the
  link key they can neither open a session nor answer.
- **Expiry.** The panel drops the link key, the MCP key and every agent screen, document and open question, disconnects and
  stays off the entry. The panel key and password stay. The service opens no session for the pairing any more.
- **Off.** A single press on the panel's AI page (SEC-47). The panel stores it first, removes the agent screen, any question and any approval, discards what waits, sends
  `off` if it is connected, and closes the link; while off it opens none, over restarts and updates. The end keeps counting. Only a press on the panel
  switches on again; no message does, and the service has none for it. The service then answers the agent `switched_off`.
- **Unpair on the panel.** As expiry, at once and offline too. The panel then owes the service a
  `release`, which needs no session: sent on its up topic when it can connect, or with the next pairing's `answer`. The panel makes it at once, by the panel key over
  `lumilang-mcp-release-3`, the panel id, the pairing id and the expiry, joined by line feeds; the expiry is `release_expiry_s` ahead. Sent twice it does nothing more.
  The service checks that the expiry has not passed and is at most `release_expiry_s` ahead, with `clock_tolerance_s`, verifies it with the bound panel key, releases the row and ends the password. The panel drops key,
  password and `release` when the entry refuses the login, or after `release_expiry_s`. That key is never used again.
- **Removal by the service** (website, account). The service takes nothing more from the agent at once, sends
  `remove`, and ends the password without waiting for an answer; the entry closes the connection. The panel does as at expiry and drops the panel key too.
  A panel that was off never hears it and keeps what it shows until its own end.
- **A deleted account.** Each of its panels goes as at a removal. The account service has this service forget the account the moment
  the deletion is confirmed, and deletes its own last row of it only once this service says that nothing is left: no pairing, no MCP
  key, no try with a code, no AI client.
- **What the service keeps.** The MCP key goes at the end of the trust, whatever ended it. A pairing past its end stays for
  `ended_kept_s` after `until`, without a key, to verify a late `release` and to show the person which panel it was; then the service
  ends the account connection too and deletes the row. The panel's next pairing then ends with `account` once, and it makes a new key.
  A row that waits for the account service's answer stays until that came.

## 6. Reasons

`why` in `values.json` lists them all. To the agent and the website, from the service: `code_missing` (open the AI page
on the panel and give the code), `code_wrong`, `code_expired`, `limited` with `retry_after_s`, `waiting` (the panel is asking),
`refused`, `timed_out`, `panel_unknown`, `trust_ended` (pair again with a new code), `switched_off` (on the panel, and only there on again), `not_connected`,
`no_answer`, and every reason of an `answer`. A reader that does not know a reason treats it as `failed`. No reason carries the code, a key or the account.

## 7. What this does not do

- Whoever runs the entry can drop messages, hold them back until they expire, and see sizes, counts and times. They read nothing and change nothing.
- The entry sees which panel id a message is for. The exchange hides no identity from it: it knows both already.
- Whoever steals an MCP key, and can reach the entry as the service, is the service to that one panel: they can ask to show designs, under an approval show them, read taps and what is typed, and send `remove`, until the end, Off or Unpair.
- Whoever steals a link key, knows the MCP key's public half and the pairing id, and can publish on the panel's up topic, is that panel to the service: they read the designs sent to it, send false taps and a false `until`, and take the place of the real one. It gives nothing on the panel itself, and past
  sessions stay closed. All of it stands in the panel's storage, so whoever holds the panel and can read its flash has it.
- **Whoever runs the entry and learns a code while it works can sit between the two ends of a pairing**: one exchange with each. The check digits do not show it, since four digits can be hit by trying. Such a person would then read and change everything until the access ends.
- The service gets the code, so a hostile service could pair the panel and show another account's name.
- A session proves which panel sent a tap's report, not that a finger made it, when the panel's own firmware is replaced.
- **While an approval runs, whoever has taken over the account or that AI connection can put designs of their choice on this panel**, false or alarming ones too, and
  read taps on them. They reach no setting, firmware, other screen or device of the home. End now, Off and the approval's own end stop it.
- **Taps include what a person types.** A design can ask for a password and send it to the AI. The band says that an AI made the screen; no check of the panel can tell a question
  that is meant well from one that is not.
- The service names the connection. A service that lies about `agent` can show designs under an approval given to another AI of that account.
- **A design shown once can change its words through `state`** as long as it is on the glass and the access lasts. A person who pressed Show agreed to the design, not to every
  value it will show; whoever takes over that AI connection can change them, without an approval.
- The key the service names at pairing is proven by the code alone. Whether a root key in the firmware has to sign it as well (SEC-45, proposed) is open.
