# The MCP service and a panel

An AI agent signs in to the MCP service with a person's account and asks it to show a screen on that
person's panel. The panel has no home server; it reaches the service through the panel entry at `lumilang.ai`, which neither of
them trusts. This file is what both sides build against. Version 2; status: draft, nothing speaks it yet. Version 1 had a broker of its own with
client certificates and requests beyond screens; SEC-44 and SEC-45 decided against both, and no released panel spoke it.

- `values.json` holds every number, message kind and reason. Entries under `proposed` may still change, so
  each side keeps them in one place. Names in `code font` below that end in `_s`, `_ms` or `_max` are entries there.
- `../vectors/mcp-panel.json` holds the test vectors, `../tools/mcppanel.py` is the reference that makes and checks
  them. **Both sides run the vectors in their own tests**, either by reading the file or with
  `python3 tools/mcppanel.py check --with "<your program>"`.
- Reused, not repeated here: the code exchange of SEC-36, and the registry and first-claim rule of SEC-11.

## Words

| Word | Meaning |
|---|---|
| panel key | an ECDSA P-256 key the panel makes for this connection and never sends. It is not the key a panel's home server knows it by, so pairing, Unpair and a new panel key change nothing there |
| panel id | the first 16 bytes of SHA-256 over the panel key's DER SubjectPublicKeyInfo, lowercase hex |
| MCP key | an ECDSA P-256 key the service makes for one pairing and uses for no other |
| pairing id | 32 hex, derived by both sides from the exchange, never sent in the clear |
| account connection | the registry row and the panel's login; it lasts until released, removed or revoked |
| hold | a finger, knob or button of the panel kept down for `hold_ms`; nothing sent to the panel counts as one (SEC-41, SEC-63) |
| trust | the panel acting on what the MCP key signs; it ends at a time the panel holds |

Bytes in JSON are lowercase hex, except keys, signatures and passwords, which are base64url without padding. A public key is its 65-byte uncompressed point, a signature raw `r || s` over SHA-256. JSON is UTF-8 with no
duplicate names; a reader ignores names it does not know. Times are whole seconds since 1970.

Only library functions are used: X25519, SHA-256, SHA-512, HMAC-SHA256, ECDSA and ECDH on P-256, HKDF-SHA256 and
AES-256-GCM. The one part no library has, CPace's map from a code to a curve point, is the one SEC-36 already uses.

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
- The entry holds no signing key and never sees a code. What it passes on, the other side judges by its signature (section 3).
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
| 1 | panel | `{"v":2,"t":"open","n":<32 hex>,"board":<text>,"fw":<text>}` a window is wanted; `n` is fresh for each; both texts hold 1 to 64 printable characters, `unknown` where the panel has no name for its board |
| 2 | service | `{"t":"window","n":…,"name":"4821"}` or `{"t":"end","n":…,"why":"busy"}` |
| 3 | service | `{"t":"begin","n":…,"s":<service nonce, 32 hex>,"y":<share, 64 hex>,"service":<host name>,"account":<16 hex>}` once a code for this window arrived |
| 4 | panel | `{"t":"share","n":…,"s":…,"y":<share, 64 hex>,"pk":<panel key>,"sig":<signature>,"tag":<64 hex>}` |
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
- the server's text: `mcp2.<service>.<window>.<account>`, at most 127 bytes; no home server's id begins like this;
- session: the panel's nonce, then the service's. The service is the first party.

Both sides then hold one 64-byte `secret`, or two that differ. A share of low order ends the exchange. A tag named L
over a text is `HMAC-SHA256(HMAC-SHA256(secret, L), text)`, compared in constant time:

| Message | Label | Text |
|---|---|---|
| `share` | `mcp-share` | `pk` `.` `sig` |
| `offer` | `server-tag` | the sealed bytes, as in SEC-36: `<tag>.<sealed, hex>` with the key `login` |
| `answer` | `mcp-answer` | `a` `.` `until` `.` `released` `.` SHA-256 of `release` in hex, with `-` for each of the last two when it is not there |
| `bound` | `mcp-bound` | `ok` |

`sig` is the panel key over `lumilang-mcp-bind-2`, the panel's nonce, the service's nonce and the public key, joined by
line feeds. It is the fresh proof of the key that SEC-11 asks for before a key joins an account.

The offer's text is `{"v":2,"pairing","panel","mcp","password","label","trust"}`: the pairing id, the panel id, the MCP key, the panel's
password for the entry (32 random bytes), the account's display name to show (cleaned and cut as `ai` is, section 4) and the length of trust. Whoever
holds a panel whose code somebody was talked into typing sees that name; it and the opaque `account` of `begin` are all a panel gets of the account before Allow. It names no address: the panel stays on the one in
its firmware. The pairing id is the first 32 hex of `HMAC-SHA256(secret, "mcp-pairing")`.

**Check digits.** The first 8 bytes of `HMAC-SHA256(secret, "mcp-check")` as a big-endian number, modulo 10,000, in four digits. The panel shows them on the Allow
page; the service gives them to whoever typed the code, the AI app or the website, which show them to the person. Someone else who saw the code and typed it first
has another account and so another secret: the person sees digits that are not theirs, and a name that is not theirs.

**Why nobody in between can put in a key of their own:** the share's tag covers the panel key and the offer's covers the
MCP key, the password and the panel id, all under a secret only the code gives. The panel takes an offer only
when its tag verifies and it names the panel's own id and the pairing id it derived; the service takes a key only
when tag and `sig` verify and both name it.

### What each side then does
- The panel sends `share` within `share_wait_s` of `begin`. The service answers every try that failed at that same moment,
  whatever was wrong, so the time tells nobody which names are live. A slower panel's code counts as not tried.
- The panel counts an exchange **before** it sends `share`. After `failed_exchanges_per_code_on_panel` without a good offer, over
  every code of the page together, it ends the page and offers no code until somebody asks for one by hand on the panel: a stranger
  guesses with a chance of 3 in a million per press of a person, and still meets the question on the glass. The service counts a wrong tag in
  `share` as a wrong code. Both can tell a wrong code only as a tag that does not verify.
- On the website the person first says that this is their panel. The service holds the `offer` back until then, for at most
  `bound_wait_s` less ten seconds; the panel gives an exchange without an offer up after `bound_wait_s`.
- A good offer uses up the code and ends the other one. The panel then shows the label and the check digits, asks whether both are the person's own, and offers Allow and Refuse. Allow takes a hold; Refuse is a press and has the
  focus first on a panel without touch. `ask_timeout_s` without an answer is `timeout`.
- On `allow` the panel stores the MCP key, the pairing id and the end, `until` = now + `trust` and never more than
  `trust_s`. It needs network time for that; without it the pairing page says so and offers no code.
- The service binds the key in the registry and stores the password's SHA-256 **only after** a good `allow`, then sends `bound`.
- A panel that has no `bound` `bound_wait_s` after `allow` drops the pairing. The service waits the same time after `bound` for the panel's first
  `hello` as itself; without it, it releases the row. A panel whose login is refused before its first `welcome` drops the pairing too. So a
  restart or a lost message on either side ends with both paired or neither.
- A panel that was connected to another account asks once, naming both. On `allow` it adds `"released":<old panel id>,"release":<frame>`
  to `answer`, the old pairing's `release` (section 5). The frame's signature covers the panel id but does not show it, so the
  service needs `released` to know whose key verifies it. It ends the old connection before it binds the new one.
- `end` with `account` says that the registry will never bind this key: another account holds it, or it was removed while the panel
  was off. The panel drops the key, and the next exchange makes a new one.

### Limits
As in `values.json`, counted by the service for the agent's tool and the website together. A refusal by the person on
the panel is no wrong code. The total counts only tries that reached a live window, and past it only accounts with a wrong try of their own in that time are refused, so that nobody can use it up for others. An address and its network count only for codes typed on the website. A try through an AI app comes from that app's servers, which many people share, so it counts for the account and in the total only. A window's name being unknown, taken back or wrong all read `code_wrong`, so nobody learns which names are live.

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
   panel key bound at pairing, whatever login the sender used. Nothing of the frame is read as a command before this;
3. the kind belongs where it came: `hello`, `welcome`, `no`, `call` and `release` have sequence 0 and no session; every other kind, a kind not known here too, has a session;
4. in a session the sequence is above the last one taken in that direction (it starts at 1, gaps are fine, at most 2^32 − 1);
5. the expiry has not passed and is at most `frame_expiry_max_s` ahead (`release`: `release_expiry_s`), with `clock_tolerance_s` as the reference has it.

A sender uses `frame_default_expiry_s`. A panel without network time takes nothing.

**The exchange.** The panel subscribes, then sends
`hello` `{"v":2,"r":<32 random hex>,"e":<a P-256 public key made for this connection>,"max":<largest frame it takes>}`.
The service answers with
`welcome` `{"v":2,"hello":<SHA-256 of the whole hello frame, hex>,"r":<32 random hex>,"e":<its own>}`,
and the panel takes only a welcome that names the hello it sent last, and only the first. Then

```
session id = SHA-256("lumilang-mcp-session-1" LF || SHA-256(hello frame) || SHA-256(welcome frame)), 64 hex
up key     = HKDF-SHA256(secret: ECDH of the two e, salt: the session id's 32 bytes, info: "lumilang-mcp-up-1"), 32 bytes
```

Both one-connection private keys are wiped once the up key is made. Nothing about sequences is ever written to flash.

- With no welcome the panel sends a new hello after each of `hello_retry_s`, then at the last of them.
- The service takes a hello once: it remembers the hash of each until it has expired. The session before stays until the first good frame inside the new one, so a hello sent again by somebody else ends nothing.
- A lost session ends every question, and every design that waits, on both sides. Nothing of it is answered or drawn later.
- `no` `{"hello":…,"why":…}` in place of a welcome says why not, as long as the service has the key to sign it; without it the service is silent, and the panel's own end holds; at `pairing_unknown` or `trust_ended` the panel disconnects and shows it, and keeps its own trust as it was.
- A service that lost its sessions, or its own connection to the entry, counts no panel as connected until it hears it, and sends `call` `{"r":<32 random hex>}`; a panel answers with a new hello, at most once in `call_answer_every_s`.
- After a lost connection the panel dials again after `reconnect_first_s`, doubling to `reconnect_max_s` with some
  randomness, so that a returning entry is not met by every panel at once.

**What the panel sends is encrypted** (`encrypt_up`). In a session its frame is sealed whole, signature included:

```
e . <sequence> . <AES-256-GCM of the frame, 16-byte tag last>
```

with the up key, the sequence as a 12-byte big-endian nonce, and `lumilang-mcp-up-1`, panel id, pairing id, session id
and sequence, joined by line feeds, as associated data. The sequence inside must be the one outside. The entry is left
with the topic, the size, the time and the count. A panel built without `encrypt_up` leaves out `e` in its hello and
sends plain frames; a service that wants encryption answers `no` with `encryption_required`, and one that sent `e` in
its welcome refuses a plain frame. What the service sends is signed, not encrypted: whoever runs the entry can read a screen.

Signing and taking a frame are one function each on both sides. Version 1 signs every frame. Should that cost too much
on the smallest chip, a later version may sign only `hello` and `welcome` and seal the rest under keys made there; nothing else would change.

## 4. Requests and answers

From the service. A request is known by its sequence; `re` in the answer repeats it. This table is all an agent can ask of a panel (SEC-44); there is
no permission that adds to it.

| Kind | Payload |
|---|---|
| `screen` | `{"agent":<connection>,"ai":<name>,"design":<name>}`, a line feed, then the LumiLang document itself. `agent` is 32 hex by which the service names one AI connection: one sign-in of one AI app to one account, and never the same for two. `ai` is what the AI app calls itself, `design` what the agent calls the design; each 1 to `shown_name_max` characters, none of them a control, format, private or unassigned one (Unicode category C), so none that is invisible or turns the direction |
| `state` | `{"agent":<connection>,"state":{…}}`: the values to merge into the agent screen that is shown |
| `clear` | `{"agent":<connection>}` |
| `end-approval` | `{"agent":<connection>}`: the person ended the approval on the account page, or that sign-in is over; there is no kind that gives, changes or lengthens one |
| `ask-renew` | `{}`, see section 5 |
| `remove` | `{}`, see section 5 |

From the panel, all signed with the panel key:

| Kind | Payload |
|---|---|
| `status` | `{"until":<time>,"board":…,"fw":…,"width":…,"height":…}` first in every session and after every change; while an approval runs also `"approval":{"agent":…,"until":<time>}` |
| `asking` | `{"re":<sequence>,"design":<hash>}`: the person is asked about this `screen`; its `answer` follows. `<hash>` here and below is the SHA-256 of the document, in hex |
| `answer` | `{"re":<sequence>,"ok":true,"data":…}` or `{"re":…,"ok":false,"why":<reason>}` with `text` for a person; to a `screen` with `"design":<hash>` too |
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
- Its end is a time on the clock, and beside it the powered hours are counted down in storage: each hour is taken off **before** it is used, so a restart costs up to
  an hour and never gives one. Beside each approval the panel stores the latest time it has seen since the press, with each of these writes. It moves that
  time on only when a good frame's expiry agrees with the clock (section 3, rule 5), so one false network time locks nothing for good, and it starts anew at the next press. While the clock is
  behind it by more than `clock_tolerance_s`, or there is no network time, no approval counts. So neither a clock set back, a restart, a power cut nor all of them together lengthen
  it, as long as the service is honest about the time: days without power are counted by the clock alone, and a clock set back far fails rule 5.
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
- Signing and checking take a good part of a second on the smallest chips, so the panel does both off the task that
  draws, and sends at most one `input` for a name per `input_every_ms`: a dragged slider reports its latest value, and always its last.
- A frame above the panel's `max` is not sent by the service; the agent gets `too_big` with the size.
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
- **Keys.** The MCP key is never replaced over the link, whoever signs the request. A new MCP key takes a new code. The
  panel key stays until the account connection ends.
- **Password.** It ends with the account connection. Who has it can take the panel's place at the entry: throw the panel off the link and read what is sent down meanwhile, which is signed but not encrypted. Without the
  panel key they can neither open a session nor answer, so nothing is sent for long: the service sends designs only in a session.
- **Expiry.** The panel drops the MCP key and every agent screen, document and open question, disconnects and
  stays off the entry. The panel key and password stay. The service signs nothing for the pairing any more.
- **Off.** A single press on the panel's AI page (SEC-47). The panel stores it first, removes the agent screen, any question and any approval, discards what waits, sends
  `off` if it is connected, and closes the link; while off it opens none, over restarts and updates. The end keeps counting. Only a press on the panel
  switches on again; no message does, and the service has none for it. The service then answers the agent `switched_off`.
- **Unpair on the panel.** As expiry, at once and offline too. The panel then owes the service a
  `release` frame, payload `{}`, no session: sent on its up topic when it can connect, or with the next pairing's `answer`.
  The service verifies it with the bound panel key, releases the row and ends the password. The panel drops key,
  password and `release` when the entry refuses the login, or after `release_expiry_s`. That key is never used again.
- **Removal by the service** (website, account). The service stops signing for the agent at once, sends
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

- Whoever runs the entry can drop or delay messages, see sizes and times, and read screens sent to a panel.
- Whoever steals an MCP key can ask to show designs on that one panel, and under an approval show them, until its end, Off or Unpair.
- The service gets the code, so a hostile service could pair the panel and show another account's name.
- A signature proves who sent a tap's report, not that a finger made it, when the panel's own firmware is replaced.
- **While an approval runs, whoever has taken over the account or that AI connection can put designs of their choice on this panel**, false or alarming ones too, and
  read taps on them. They reach no setting, firmware, other screen or device of the home. End now, Off and the approval's own end stop it.
- **Taps include what a person types.** A design can ask for a password and send it to the AI. The band says that an AI made the screen; no check of the panel can tell a question
  that is meant well from one that is not.
- The service names the connection. A service that lies about `agent` can show designs under an approval given to another AI of that account.
- **A design shown once can change its words through `state`** as long as it is on the glass and the access lasts. A person who pressed Show agreed to the design, not to every
  value it will show; whoever takes over that AI connection can change them, without an approval.
- The key the service names at pairing is proven by the code alone. Whether a root key in the firmware has to sign it as well (SEC-45, proposed) is open.
