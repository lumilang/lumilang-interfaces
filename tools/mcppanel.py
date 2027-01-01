#!/usr/bin/env python3
"""mcppanel - the reference of mcp-panel/CONTRACT.md: what a panel and the MCP service say to each other.

    mcppanel.py check [--with COMMAND]   recompute vectors/mcp-panel.json; with a command, hold that program to it too
    mcppanel.py write                    write the vectors again from the made-up keys below
    mcppanel.py answer                   answer the questions `check --with` asks, one JSON object a line

`check --with` starts COMMAND once, writes one question a line on its input and reads one answer a line. A question is
{"do": NAME, ...inputs}, an answer {"out": VALUE} with null for "refused"; `answer` is this file as such a program and
shows the names and inputs. Needs Python 3.11 and `cryptography` 45 or newer, whose functions do all the cryptography;
only CPace's map from the code to a curve point (SEC-36) and the order of Noise's steps are written here, and the published
vectors in vectors/lan-join-cpace.json and vectors/noise-kk.json hold them.
"""
import argparse
import base64
import hashlib
import hmac
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VECTORS = ROOT / "vectors" / "mcp-panel.json"
SESSIONS = ROOT / "vectors" / "mcp-session.json"
KK_VECTORS = ROOT / "vectors" / "noise-kk.json"
VALUES = json.loads((ROOT / "mcp-panel" / "values.json").read_text())
FIELD, CURVE_A = 2**255 - 19, 486662
P256_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
SPKI_P256 = bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d030107034200")
MESSAGE = re.compile(rb"([1-9][0-9]{0,15})\.([a-z-]{1,16})\.(.*)", re.DOTALL)
RELEASE = re.compile(rb"\x03\x05(.{64})([1-9][0-9]{0,15})", re.DOTALL)
NOISE = b"Noise_KK_25519_AESGCM_SHA256"
HELLO, WELCOME, PART, CALL = (bytes([VALUES["types"]["version"], VALUES["types"][name]]) for name in ("hello", "welcome", "part", "call"))
NUMBER_MAX = VALUES["fixed"]["number_max"]


def b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def unb64(text):
    raw = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    if b64(raw) != text:
        raise ValueError("not canonical base64url")
    return raw


def mac(key, text):
    return hmac.digest(key, text, "sha256")


# --- P-256: every key is its 65-byte point in base64url, every signature raw r || s

def private_key(number):
    from cryptography.hazmat.primitives.asymmetric import ec
    return ec.derive_private_key(int(number, 16), ec.SECP256R1())


def public_text(key):
    from cryptography.hazmat.primitives import serialization as s
    return b64(key.public_key().public_bytes(s.Encoding.X962, s.PublicFormat.UncompressedPoint))


def public_key(text):
    from cryptography.hazmat.primitives.asymmetric import ec
    raw = unb64(text)
    if len(raw) != 65 or raw[0] != 4:
        raise ValueError("not an uncompressed P-256 point")
    return ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), raw)


def sign(number, text):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    made = private_key(number).sign(text, ec.ECDSA(hashes.SHA256(), deterministic_signing=True))   # the same vectors each time
    r, s = utils.decode_dss_signature(made)
    return b64(r.to_bytes(32, "big") + s.to_bytes(32, "big"))


def verify(public, text, signature):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    try:
        raw = unb64(signature)
        r, s = int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")
        if len(raw) != 64:
            return False
        public_key(public).verify(utils.encode_dss_signature(r, s), text, ec.ECDSA(hashes.SHA256()))
        return True
    except (ValueError, InvalidSignature):
        return False


def panel_id(public):
    """As the panel and the registry derive it (SRV-9): 128 bits of SHA-256 over the DER SubjectPublicKeyInfo."""
    return hashlib.sha256(SPKI_P256 + unb64(public)).hexdigest()[:32]


# --- the code and its exchange: CPace as SEC-36 has it, with the texts below in place of the server's id

def code_read(typed):
    """What a person or an agent typed, as the panel showed it; None when it is no code."""
    code = re.sub(r"[\s-]", "", typed)
    good = len(code) == VALUES["proposed"]["code_characters"] and set(code) <= set(VALUES["fixed"]["code_alphabet"])
    return code if good else None


def framed(*parts):
    out = b""
    for part in parts:
        size, head = len(part), b""
        while size > 0x7F:
            head, size = head + bytes([size & 0x7F | 0x80]), size >> 7
        out += head + bytes([size]) + part
    return out


def generator(code, context, session):
    pad = bytes(max(0, 128 - len(framed(b"CPace255")) - len(framed(code)) - 1))
    digest = hashlib.sha512(framed(b"CPace255", code, pad, context, session)).digest()[:32]
    number = int.from_bytes(digest, "little") & (2**255 - 1)
    first = -CURVE_A * pow(1 + 2 * number * number, FIELD - 2, FIELD) % FIELD
    on_curve = pow(first * (first * first + CURVE_A * first + 1) % FIELD, (FIELD - 1) // 2, FIELD) in (0, 1)
    return (first if on_curve else (-CURVE_A - first) % FIELD).to_bytes(32, "little")


def multiply(scalar, point):
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
    return X25519PrivateKey.from_private_bytes(scalar).exchange(X25519PublicKey.from_public_bytes(point))


def server_text(service, window, account):
    return f"mcp3.{service}.{window}.{account}"


def exchange(code, panel, server, panel_nonce, server_nonce, server_scalar, panel_scalar):
    session = bytes.fromhex(panel_nonce) + bytes.fromhex(server_nonce)
    point = generator(code.encode(), framed(b"lumilang-pair-2", panel.encode(), server.encode()), session)
    server_share, panel_share = (multiply(bytes.fromhex(s), point) for s in (server_scalar, panel_scalar))
    shared = multiply(bytes.fromhex(server_scalar), panel_share)
    secret = hashlib.sha512(framed(b"CPace255_ISK", session, shared, server_share, server.encode(), panel_share, panel.encode())).digest()
    return {"server_share": server_share.hex(), "panel_share": panel_share.hex(), "secret": secret.hex()}


def tag(secret, label, text):
    return mac(mac(bytes.fromhex(secret), label.encode()), text).hex()


def bind_text(panel_nonce, server_nonce, public, link):
    return f"lumilang-mcp-bind-3\n{panel_nonce}\n{server_nonce}\n{public}\n{link}".encode()


def offer_seal(secret, body):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    sealed = AESGCM(mac(bytes.fromhex(secret), b"login")).encrypt(bytes(12), body.encode(), None)
    return tag(secret, "server-tag", sealed) + "." + sealed.hex()


def offer_open(secret, offer):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    given, _, sealed = offer.partition(".")
    if not hmac.compare_digest(given.encode(), tag(secret, "server-tag", bytes.fromhex(sealed)).encode()):
        return None
    return AESGCM(mac(bytes.fromhex(secret), b"login")).decrypt(bytes(12), bytes.fromhex(sealed), None).decode()


def offer_judge(secret, panel, offer):
    """Whether the panel may show the offer: its tag, the contract's version, its own id and the pairing id it derived."""
    text = offer_open(secret, offer)
    said = json.loads(text) if text else {}
    return said.get("v") == VALUES["version"] and said.get("panel") == panel and said.get("pairing") == pairing_id(secret)


def pairing_id(secret):
    return mac(bytes.fromhex(secret), b"mcp-pairing").hex()[:32]


def check_digits(secret):
    return f"{int.from_bytes(mac(bytes.fromhex(secret), b'mcp-check')[:8], 'big') % 10000:04}"


# --- a session: Noise_KK_25519_AESGCM_SHA256, revision 34; the names in Handshake are that text's

def x25519_public(scalar):
    from cryptography.hazmat.primitives import serialization as s
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    return X25519PrivateKey.from_private_bytes(scalar).public_key().public_bytes(s.Encoding.Raw, s.PublicFormat.Raw)


def hkdf(chaining_key, material):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    out = HKDF(hashes.SHA256(), 64, chaining_key, b"").derive(material)
    return out[:32], out[32:]


def aead(key, n):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return AESGCM(key), bytes(4) + n.to_bytes(8, "big")


class Handshake:
    def __init__(self, prologue, panel_static, mcp_static):
        self.h = NOISE.ljust(32, b"\0")
        self.ck, self.k, self.n = self.h, None, 0
        for known in (prologue, panel_static, mcp_static):
            self.mix_hash(known)

    def mix_hash(self, data):
        self.h = hashlib.sha256(self.h + data).digest()

    def mix_key(self, scalar, point):
        self.ck, self.k = hkdf(self.ck, multiply(scalar, point))
        self.n = 0

    def seal(self, payload):
        cipher, nonce = aead(self.k, self.n)
        sealed = cipher.encrypt(nonce, payload, self.h)
        self.mix_hash(sealed)
        self.n += 1
        return sealed

    def open(self, sealed):
        cipher, nonce = aead(self.k, self.n)
        payload = cipher.decrypt(nonce, sealed, self.h)
        self.mix_hash(sealed)
        self.n += 1
        return payload

    def split(self):
        up, down = hkdf(self.ck, b"")
        return {"up": up.hex(), "down": down.hex()}


def prologue_text(service, panel, pairing):
    return f"lumilang-mcp-3\n{service}\n{panel}\n{pairing}".encode()


def hello_make(prologue, link, mcp_public, once, payload):
    """The first Noise message and the panel's state after it."""
    state, own = Handshake(prologue, x25519_public(link), mcp_public), x25519_public(once)
    state.mix_hash(own)
    state.mix_key(once, mcp_public)
    state.mix_key(link, mcp_public)
    return own + state.seal(payload), state


def hello_take(prologue, mcp, link_public, noise):
    """The payload and the service's state after it."""
    state = Handshake(prologue, link_public, x25519_public(mcp))
    state.mix_hash(noise[:32])
    state.mix_key(mcp, noise[:32])
    state.mix_key(mcp, link_public)
    return state.open(noise[32:]), state


def welcome_make(prologue, mcp, link_public, once, hello, payload):
    _, state = hello_take(prologue, mcp, link_public, hello)
    own = x25519_public(once)
    state.mix_hash(own)
    state.mix_key(once, hello[:32])
    state.mix_key(once, link_public)
    return {"noise": (own + state.seal(payload)).hex(), **state.split()}


def welcome_take(prologue, link, mcp_public, once, hello_payload, noise):
    _, state = hello_make(prologue, link, mcp_public, once, hello_payload)
    state.mix_hash(noise[:32])
    state.mix_key(once, noise[:32])
    state.mix_key(link, noise[:32])
    return {"payload": state.open(noise[32:]).hex(), **state.split()}


def hello_judge(prologue, mcp, link_public, now, message):
    """What the service answers a hello it has not seen before: `welcome`, `clock`, or None for silence."""
    fixed = VALUES["fixed"]
    if message[:2] != HELLO or not 2 + 48 <= len(message) <= fixed["handshake_message_max"]:
        return None
    said, room = json.loads(hello_take(prologue, mcp, link_public, message[2:])[0]), fixed["clock_tolerance_s"]
    if not isinstance(said, dict) or type(said.get("at")) is not int or type(said.get("max")) is not int or said["max"] < 1:
        return None
    return "welcome" if now - fixed["frame_default_expiry_s"] - room <= said["at"] <= now + room else "clock"


def welcome_judge(prologue, link, mcp_public, once, hello_payload, message):
    """What the panel does with a welcome: `session`, `no`, or None for one it drops."""
    if message[:2] != WELCOME or not 2 + 48 <= len(message) <= VALUES["fixed"]["handshake_message_max"]:
        return None
    said = json.loads(raw(welcome_take(prologue, link, mcp_public, once, hello_payload, message[2:])["payload"]))
    return None if not isinstance(said, dict) else "no" if "no" in said else "session"


# --- messages in parts

def part_make(key, n, flags, piece):
    cipher, nonce = aead(key, n)
    return PART + n.to_bytes(8, "big") + cipher.encrypt(nonce, bytes([flags]) + piece, b"")


def message_parts(key, n, piece_max, expiry, kind, payload):
    text = f"{expiry}.{kind}.{payload}".encode()
    pieces = [text[at:at + piece_max] for at in range(0, len(text), piece_max)]
    return [part_make(key, n + at, (at == 0) + 2 * (at == len(pieces) - 1), piece) for at, piece in enumerate(pieces)]


def expiry_good(expiry, now, room):
    late = VALUES["fixed"]["clock_tolerance_s"]
    return now - late <= expiry <= now + room + late


def parts_take(key, message_max, arrivals):
    """The messages to act on, from (time, bytes) in the order they came. Each part is judged as it comes: number, tag, place in its
    message, size; the expiry when the last one was taken."""
    from cryptography.exceptions import InvalidTag
    last, gathered, taken = -1, None, []
    for now, message in arrivals:
        n = int.from_bytes(message[2:10], "big")
        if message[:2] != PART or len(message) < 10 + 1 + 16 or not last < n <= NUMBER_MAX:
            continue
        cipher, nonce = aead(key, n)
        try:
            plain = cipher.decrypt(nonce, message[10:], b"")
        except InvalidTag:
            continue
        follows, last = n == last + 1, n
        flags, piece = plain[0], plain[1:]
        if flags > 3:
            gathered = None
            continue
        if flags & 1:
            gathered = {"number": n, "text": b""} if MESSAGE.fullmatch(piece) else None
        elif not follows:
            gathered = None
        if gathered is None:
            continue
        if len(gathered["text"]) + len(piece) > message_max:
            gathered = None
            continue
        gathered["text"] += piece
        if flags & 2:
            expiry, kind, payload = MESSAGE.fullmatch(gathered["text"]).groups()
            if expiry_good(int(expiry), now, VALUES["fixed"]["frame_expiry_max_s"]):
                taken.append({"number": gathered["number"], "kind": kind.decode(), "payload": payload.hex()})
            gathered = None
    return taken


# --- the one signed message: a panel leaves its account

def release_text(panel, pairing, expiry):
    return f"lumilang-mcp-release-3\n{panel}\n{pairing}\n{expiry}".encode()


def release_make(number, panel, pairing, expiry):
    return b"\x03\x05" + unb64(sign(number, release_text(panel, pairing, expiry))) + str(expiry).encode()


def release_take(public, panel, pairing, now, message):
    parts = RELEASE.fullmatch(message)
    if not parts or not expiry_good(int(parts[2]), now, VALUES["fixed"]["release_expiry_s"]):
        return False
    return verify(public, release_text(panel, pairing, int(parts[2])), b64(parts[1]))


# --- the questions

def hexed(value):
    return value.hex() if isinstance(value, bytes) else value


def raw(text):
    return bytes.fromhex(text)


ANSWERS = {
    "code_read": lambda q: code_read(q["typed"]),
    "panel_id": lambda q: panel_id(q["public"]),
    "exchange": lambda q: exchange(q["code"], q["panel_nonce"], server_text(q["service"], q["window"], q["account"]), q["panel_nonce"],
                                   q["server_nonce"], q["server_scalar"], q["panel_scalar"]),
    "tag": lambda q: tag(q["secret"], q["label"], q["text"].encode()),
    "check_digits": lambda q: check_digits(q["secret"]),
    "pairing_id": lambda q: pairing_id(q["secret"]),
    "offer_open": lambda q: offer_open(q["secret"], q["offer"]),
    "offer_judge": lambda q: offer_judge(q["secret"], q["panel"], q["offer"]),
    "bind": lambda q: verify(q["public"], bind_text(q["panel_nonce"], q["server_nonce"], q["public"], q["link"]), q["signature"]),
    "hello_make": lambda q: hello_make(raw(q["prologue"]), raw(q["link"]), raw(q["mcp_public"]), raw(q["once"]), raw(q["payload"]))[0],
    "hello_take": lambda q: hello_take(raw(q["prologue"]), raw(q["mcp"]), raw(q["link_public"]), raw(q["noise"]))[0],
    "welcome_make": lambda q: welcome_make(raw(q["prologue"]), raw(q["mcp"]), raw(q["link_public"]), raw(q["once"]), raw(q["hello"]), raw(q["payload"])),
    "welcome_take": lambda q: welcome_take(raw(q["prologue"]), raw(q["link"]), raw(q["mcp_public"]), raw(q["once"]), raw(q["hello_payload"]),
                                           raw(q["noise"])),
    "prologue": lambda q: prologue_text(q["service"], q["panel"], q["pairing"]),
    "hello_judge": lambda q: hello_judge(raw(q["prologue"]), raw(q["mcp"]), raw(q["link_public"]), q["now"], raw(q["message"])),
    "welcome_judge": lambda q: welcome_judge(raw(q["prologue"]), raw(q["link"]), raw(q["mcp_public"]), raw(q["once"]), raw(q["hello_payload"]),
                                             raw(q["message"])),
    "part_make": lambda q: part_make(raw(q["key"]), q["n"], q["flags"], raw(q["piece"])),
    "parts_take": lambda q: parts_take(raw(q["key"]), q["max"], [(now, raw(message)) for now, message in q["arrivals"]]),
    "release_make": lambda q: release_make(q["private"], q["panel"], q["pairing"], q["expiry"]),
    "release_take": lambda q: release_take(q["public"], q["panel"], q["pairing"], q["now"], raw(q["message"])),
}


def answer(question):
    from cryptography.exceptions import InvalidTag
    try:
        return hexed(ANSWERS[question["do"]](question))
    except (ValueError, KeyError, InvalidTag):
        return None


# --- the vectors: made-up keys, codes and names, none of them in use anywhere

def made_up(name):
    return hashlib.sha256(f"lumilang-interfaces made-up key: {name}".encode()).digest()


def scalar(name):
    return f"{int.from_bytes(hashlib.sha256(f'lumilang-interfaces made-up key: {name}'.encode()).digest(), 'big') % (P256_ORDER - 1) + 1:064x}"


NOW = 1798300000


def flip(frame, at):
    return frame[:at] + bytes([frame[at] ^ 1]) + frame[at + 1:]


def questions():
    """(what it shows, question) for every vector; the answers are this file's."""
    ask = []

    def add(shows, do, **inputs):
        ask.append((shows, {"do": do, **{name: hexed(value) for name, value in inputs.items()}}))
        return answer(ask[-1][1])

    panel_key, mcp_key, other_key = scalar("panel"), scalar("mcp"), scalar("another")
    panel_public, mcp_public = public_text(private_key(panel_key)), public_text(private_key(mcp_key))
    other_public = public_text(private_key(other_key))
    code = add("a code as shown", "code_read", typed="4821 730 265")
    add("without spaces, and with hyphens", "code_read", typed="4821-730265")
    add("a letter is in no code", "code_read", typed="4821 73O 265")
    add("digits of another script are none", "code_read", typed="4821 730 26\u0665")
    add("too short", "code_read", typed="4821 730 26")
    panel = add("the panel's id comes from its key", "panel_id", public=panel_public)
    add("the MCP service's key gives another", "panel_id", public=mcp_public)

    nonces = {"panel_nonce": "00112233445566778899aabbccddeeff", "server_nonce": "ffeeddccbbaa99887766554433221100"}
    run = {"code": code, "service": "mcp.example.org", "window": "4821", "account": "a1b2c3d4e5f60718", **nonces,
           "server_scalar": "11" * 32, "panel_scalar": "22" * 32}
    secret = add("a pairing exchange", "exchange", **run)["secret"]
    add("another code gives another secret", "exchange", **{**run, "code": "4821730266"})
    add("another account gives another secret", "exchange", **{**run, "account": "a1b2c3d4e5f60719"})
    add("another nonce of the panel gives another secret", "exchange", **{**run, "panel_nonce": "00" * 16})
    pairing = add("the pairing's id", "pairing_id", secret=secret)
    add("the digits both sides show", "check_digits", secret=secret)
    link, mcp_link, other_link = made_up("link"), made_up("mcp link"), made_up("another link")
    link_public, mcp_link_public = x25519_public(link), x25519_public(mcp_link)
    nonces["link"] = b64(link_public)
    signature = sign(panel_key, bind_text(**nonces, public=panel_public))
    add("the panel's key signed this exchange", "bind", public=panel_public, signature=signature, **nonces)
    add("not another exchange", "bind", public=panel_public, signature=signature, **{**nonces, "server_nonce": "00" * 16})
    add("not another link key", "bind", public=panel_public, signature=signature, **{**nonces, "link": b64(x25519_public(other_link))})
    add("not under another key", "bind", public=other_public, signature=signature, **nonces)
    offer = {"v": 3, "pairing": pairing, "panel": panel, "mcp": b64(mcp_link_public), "password": b64(hashlib.sha256(b"made-up password").digest()),
             "label": "Ada Example", "trust": 604800}
    sealed = offer_seal(secret, json.dumps(offer, separators=(",", ":")))
    add("the service's offer", "offer_open", secret=secret, offer=sealed)
    add("a changed offer", "offer_open", secret=secret, offer=sealed[:-1] + ("0" if sealed[-1] != "0" else "1"))
    add("the offer names this panel and this pairing", "offer_judge", secret=secret, panel=panel, offer=sealed)
    for shows, change in (("an offer of version 2", {"v": 2}), ("an offer for another panel", {"panel": panel_id(other_public)}),
                          ("an offer for another pairing", {"pairing": "00" * 16})):
        add(shows, "offer_judge", secret=secret, panel=panel, offer=offer_seal(secret, json.dumps({**offer, **change}, separators=(",", ":"))))
    add("the panel's answer: allowed", "tag", secret=secret, label="mcp-answer", text=f"allow.{NOW + 604800}.-.-")
    add("the panel's answer: allowed, and another account left", "tag", secret=secret, label="mcp-answer",
        text=f"allow.{NOW + 604800}.{panel_id(mcp_public)}.{hashlib.sha256(b'a release').hexdigest()}")
    add("the panel's answer: refused", "tag", secret=secret, label="mcp-answer", text="refuse.0.-.-")
    add("the service bound the key", "tag", secret=secret, label="mcp-bound", text="ok")
    add("the panel's key and signature, bound to the code", "tag", secret=secret, label="mcp-share", text=".".join((panel_public, b64(link_public), signature)))

    published(add)
    session_questions(add, panel, pairing, link, mcp_link, other_link)
    release = release_make(panel_key, panel, pairing, NOW + 2592000)
    leave = {"public": panel_public, "panel": panel, "pairing": pairing, "now": NOW, "message": release}
    add("a release, good for 30 days; any signature that verifies is right", "release_make", private=panel_key, panel=panel, pairing=pairing, expiry=NOW + 2592000)
    add("the release", "release_take", **leave)
    add("a release after its end", "release_take", **{**leave, "now": NOW + 2592031})
    add("a release valid for longer than one may be", "release_take", **{**leave, "now": NOW - 31})
    add("a release of another pairing", "release_take", **{**leave, "pairing": "00" * 16})
    add("a release of another panel", "release_take", **{**leave, "panel": panel_id(other_public)})
    add("a release under another key", "release_take", **{**leave, "public": other_public})
    add("a release with another end", "release_take", **{**leave, "message": release[:-1] + (b"1" if release[-1:] != b"1" else b"2")})
    return ask


def published(add):
    """The vectors other projects publish for this very exchange, both ends, and their first message each way after it."""
    for source, v in json.loads(KK_VECTORS.read_text())["vectors"].items():
        sent = v["messages"]
        ends = {"prologue": v["init_prologue"]}
        panel = {**ends, "link": v["init_static"], "mcp_public": v["init_remote_static"], "once": v["init_ephemeral"]}
        service = {**ends, "mcp": v["resp_static"], "link_public": v["resp_remote_static"]}
        first = add(f"{source}: the first message", "hello_make", **panel, payload=sent[0]["payload"])
        add(f"{source}: read", "hello_take", **service, noise=sent[0]["ciphertext"])
        keys = add(f"{source}: the second message and both keys", "welcome_make", **service, once=v["resp_ephemeral"], hello=sent[0]["ciphertext"],
                   payload=sent[1]["payload"])
        add(f"{source}: read, with the same keys", "welcome_take", **panel, hello_payload=sent[0]["payload"], noise=sent[1]["ciphertext"])
        given = [first, keys["noise"]]
        for at, message in enumerate(sent[2:]):
            cipher, nonce = aead(raw(keys["down" if at % 2 else "up"]), at // 2)
            given.append(cipher.encrypt(nonce, raw(message["payload"]), b"").hex())
        if given != [message["ciphertext"] for message in sent]:
            raise SystemExit(f"mcppanel: the exchange differs from {source}'s published vectors")


def zero_hello(prologue, link, mcp_public, payload):
    """What somebody without any key can seal when a program takes an all-zero key and goes on: only `ss` needs one, given here."""
    state = Handshake(prologue, x25519_public(link), mcp_public)
    state.mix_hash(bytes(32))
    state.ck, state.k = hkdf(state.ck, bytes(32))
    state.mix_key(link, mcp_public)
    return bytes(32) + state.seal(payload)


def zero_welcome(prologue, link, mcp_public, once, hello_payload):
    _, state = hello_make(prologue, link, mcp_public, once, hello_payload)
    state.mix_hash(bytes(32))
    for _ in ("ee", "se"):
        state.ck, state.k = hkdf(state.ck, bytes(32))
    state.n = 0
    return bytes(32) + state.seal(b"{}")


def empty_part(key, n):
    cipher, nonce = aead(key, n)
    return PART + n.to_bytes(8, "big") + cipher.encrypt(nonce, b"", b"")


def session_questions(add, panel, pairing, link, mcp, other):
    text = lambda value: json.dumps(value, separators=(",", ":")).encode()   # noqa: E731
    prologue = raw(add("what both ends know before a session", "prologue", service="mcp.example.org", panel=panel, pairing=pairing))
    link_public, mcp_public = x25519_public(link), x25519_public(mcp)
    once, mcp_once = made_up("link, one session"), made_up("mcp, one session")
    said = text({"at": NOW, "max": 32768})
    ours, theirs = {"prologue": prologue, "link": link, "mcp_public": mcp_public, "once": once}, {"prologue": prologue, "mcp": mcp, "link_public": link_public}
    hello = raw(add("the panel's hello", "hello_make", **ours, payload=said))
    judge = {**theirs, "now": NOW, "message": HELLO + hello}
    add("the hello, in time", "hello_judge", **judge)
    add("a hello 90 seconds old", "hello_judge", **{**judge, "now": NOW + 90})
    add("a hello 91 seconds old", "hello_judge", **{**judge, "now": NOW + 91})
    add("a hello 31 seconds ahead", "hello_judge", **{**judge, "now": NOW - 31})
    add("a hello of another version", "hello_judge", **{**judge, "message": b"\x02" + (HELLO + hello)[1:]})
    add("a hello changed by one bit", "hello_judge", **{**judge, "message": HELLO + flip(hello, 40)})
    add("a hello under another pairing", "hello_judge", **{**judge, "prologue": prologue_text("mcp.example.org", panel, "00" * 16)})
    add("a hello from another link key", "hello_judge", **{**judge, "link_public": x25519_public(other)})
    add("a hello 30 seconds ahead", "hello_judge", **{**judge, "now": NOW - 30})
    for shows, payload in (("a time that is text", {"at": "x", "max": 32768}), ("a time that is true", {"at": True, "max": 32768}),
                           ("no largest message", {"at": NOW}), ("a largest message of 0", {"at": NOW, "max": 0}), ("a list", [NOW, 32768])):
        add(f"a hello with {shows}", "hello_judge", **{**judge, "message": HELLO + hello_make(prologue, link, mcp_public, once, text(payload))[0]})
    for length in (0, 1, 2, 33, 34, 49):
        add(f"a hello cut to {length} bytes", "hello_judge", **{**judge, "message": (HELLO + hello)[:length]})
    add("a hello whose key is all zeros, sealed for what that gives", "hello_judge", **{**judge, "message": HELLO + zero_hello(prologue, link, mcp_public, said)})
    made = add("the service's welcome and both keys", "welcome_make", **theirs, once=mcp_once, hello=hello, payload=b"{}")
    take = {**ours, "hello_payload": said, "noise": raw(made["noise"])}
    add("the welcome, and the same keys on the panel", "welcome_take", **take)
    add("a welcome to another hello", "welcome_take", **{**take, "once": made_up("another once")})
    add("a welcome changed by one bit", "welcome_take", **{**take, "noise": flip(raw(made["noise"]), 40)})
    add("a welcome from another MCP key", "welcome_take", **{**take, "mcp_public": x25519_public(other)})
    add("a welcome that says no", "welcome_make", **theirs, once=mcp_once, hello=hello, payload=text({"no": "clock"}))

    answer_in = {**ours, "hello_payload": said}
    add("the panel takes the welcome", "welcome_judge", **answer_in, message=WELCOME + raw(made["noise"]))
    for shows, payload in (("says no", {"no": "clock"}), ("says no for a reason this version does not know", {"no": "newer"}), ("holds a list", [])):
        add(f"a welcome that {shows}, judged", "welcome_judge", **answer_in,
            message=WELCOME + raw(welcome_make(prologue, mcp, link_public, mcp_once, hello, text(payload))["noise"]))
    for length in (0, 1, 2, 33, 34, 49):
        add(f"a welcome cut to {length} bytes", "welcome_judge", **answer_in, message=(WELCOME + raw(made["noise"]))[:length])
    add("a welcome whose key is all zeros, sealed for what that gives", "welcome_judge", **answer_in,
        message=WELCOME + zero_welcome(prologue, link, mcp_public, once, said))

    down, up = raw(made["down"]), raw(made["up"])
    screen = '{"agent":"5f3c2b1a99887766554433221100aabb","ai":"Made-up AI","design":"Greeting"}\n{"type":"label","text":"Gr\u00fcezi. 21.5"}'

    def parts(n, kind, payload, piece=4096, expiry=NOW + 60, key=down):
        return message_parts(key, n, piece, expiry, kind, payload)

    def taken(shows, messages, key=down, most=32768):
        rows = [[message[0], message[1].hex()] if isinstance(message, tuple) else [NOW, message.hex()] for message in messages]
        add(shows, "parts_take", key=key, max=most, arrivals=rows)

    whole, three = parts(0, "screen", screen), parts(4, "screen", screen, 60)
    clear = f"{NOW + 60}.clear.{{}}".encode()
    add("the first part of a session", "part_make", key=down, n=0, flags=3, piece=f"{NOW + 60}.screen.{screen}".encode())
    taken("a screen in one part", whole)
    taken("a screen in three parts, its number the first part's", three)
    for length in (0, 1, 2, 9, 10, 25, 26):
        taken(f"a part cut to {length} bytes, and then a whole one", [whole[0][:length]] + parts(1, "clear", "{}"))
    taken("a part with nothing in it, not even its first byte", [empty_part(down, 0)] + parts(1, "clear", "{}"))
    taken("a payload that is no UTF-8, between two others", parts(0, "clear", "{}") + [part_make(down, 1, 3, f"{NOW + 60}.clear.".encode() + b"\xff\xfe")]
          + parts(2, "clear", "{}"))
    taken("a forged part between two good ones", [three[0], flip(three[1], 30), three[1], three[2]])
    taken("a number above the highest as the first one", [part_make(down, NUMBER_MAX + 6, 3, clear)] + parts(1, "clear", "{}"))
    size = sum(len(part) - 10 - 1 - 16 for part in three)
    taken("exactly as large as the panel takes", three, most=size)
    taken("one byte larger than the panel takes", three, most=size - 1)
    taken("valid for as long as a message may be", parts(0, "clear", "{}", expiry=NOW + 330))
    taken("the same part twice", whole + whole)
    taken("a part that was held back until a later one came", three[:1] + parts(9, "clear", "{}") + three[1:])
    taken("the middle part is missing", three[:1] + three[2:])
    taken("two parts in the wrong order", [three[1], three[0], three[2]])
    taken("a new message begins in the middle of another", three[:2] + parts(6, "clear", "{}") + parts(7, "clear", "{}"))
    taken("a part that is no first one", three[1:])
    taken("a flag no part may have", [part_make(down, 0, 7, clear)] + parts(1, "clear", "{}"))
    taken("the first part lacks the kind", parts(0, "screen", screen, 12))
    taken("larger than the panel takes, and then a small one", three + parts(8, "clear", "{}"), most=100)
    taken("the last part held back past the end", three[:2] + [(NOW + 91, three[2])])
    taken("the last part 30 seconds after the end, which clocks may differ", three[:2] + [(NOW + 90, three[2])])
    taken("valid for longer than a message may be", parts(0, "clear", "{}", expiry=NOW + 331))
    taken("changed by one bit, and then the right one", [flip(whole[0], 40), whole[0]])
    taken("another number on it", [whole[0][:9] + b"\x01" + whole[0][10:]])
    taken("sent back to its sender", whole, key=up)
    taken("the highest number, and one above it", [part_make(down, NUMBER_MAX, 3, clear), part_make(down, NUMBER_MAX + 1, 3, clear)])
    taken("a gap between two messages is fine", whole + parts(7, "heard", "{}"))
    taken("a kind this version does not know is a good message, answered unknown_kind", parts(0, "tool", '{"tool":"panel_net_ping"}'))
    taken("a tap", parts(0, "input", '{"agent":"5f3c2b1a99887766554433221100aabb","design":"' + "ab" * 32 + '","id":"ok","event":"tap"}', key=up), key=up)
    taken("a message of version 2, and a call", [b"e.1." + whole[0], CALL])


def cases():
    """The vectors as the file should hold them."""
    return [{"shows": shows, **question, "out": answer(question)} for shows, question in questions()]


def document(rows):
    about = ("mcp-panel/CONTRACT.md. One question a row, asked as tools/mcppanel.py's `check --with` asks it; out null: refused. "
             "Bytes are lowercase hex, keys and signatures base64url. Every key, code, name and address is made up and in use nowhere.")
    lines = ",\n".join("  " + json.dumps(row, ensure_ascii=False) for row in rows)
    return f'{{"about": {json.dumps(about)},\n "now": {NOW},\n "cases": [\n{lines}\n]}}\n'


def right(row, given):
    """release_make's signature may be any that verifies; every other answer has one value."""
    if row["do"] != "release_make" or not isinstance(given, str):
        return given == row["out"]
    return release_take(public_text(private_key(row["private"])), row["panel"], row["pairing"], row["expiry"] - 60, bytes.fromhex(given))


def check(command):
    faults = suite_faults()
    if faults:
        print("mcppanel: " + "\nmcppanel: ".join(faults))
        return 1
    rows = cases()
    if not VECTORS.is_file() or VECTORS.read_text() != document(rows):
        print("mcppanel: vectors/mcp-panel.json differs from what this reference computes")
        return 1
    lan = json.loads((ROOT / "vectors" / "lan-join-cpace.json").read_text())["draft"]
    point = generator(*(bytes.fromhex(lan[name]) for name in ("password", "context", "session")))
    if point.hex() != lan["generator"]:
        print("mcppanel: the map to the curve differs from the CPace draft")
        return 1
    if not command:
        print(f"mcppanel: {len(rows)} vectors hold")
        return 0
    asked = "".join(json.dumps({k: v for k, v in row.items() if k not in ("shows", "out")}) + "\n" for row in rows)
    ran = subprocess.run(shlex.split(command), input=asked, capture_output=True, text=True, timeout=600)
    given = ran.stdout.splitlines()
    wrong = 0
    for at, row in enumerate(rows):
        try:
            got = json.loads(given[at])["out"]
        except (IndexError, ValueError, KeyError, TypeError):
            got = "no answer"
        if not right(row, got):
            wrong += 1
            print(f"mcppanel: {row['do']}, {row['shows']}: expected {json.dumps(row['out'])[:200]}, got {json.dumps(got)[:200]}")
    if ran.returncode or len(given) != len(rows):
        print(f"mcppanel: the program ended with {ran.returncode} after {len(given)} of {len(rows)} answers\n{ran.stderr[-2000:]}")
        return 1
    print(f"mcppanel: {len(rows) - wrong} of {len(rows)} vectors hold for {command}")
    return 1 if wrong else 0


SUITE = ROOT / "mcp-panel" / "suite.json"


def suite_faults():
    """The list of tests names requirements that exist, and every shared session case belongs to one."""
    known = {path.stem for path in (ROOT / "requirements").glob("*.md")}
    items = json.loads(SUITE.read_text())["items"]
    named = [(item["id"], item["req"]) for item in items] + [(case["shows"], case["req"]) for case in json.loads(SESSIONS.read_text())["cases"]]
    faults = [f"{name}: no requirement {req}" for name, req in named if req not in known]
    ids = [item["id"] for item in items]
    return faults + [f"{one} is in the list twice" for one in sorted({one for one in ids if ids.count(one) > 1})]


def gaps():
    for item in json.loads(SUITE.read_text())["items"]:
        for side in ("service", "panel"):
            if side in item and item[side] is None:
                print(f"{item['id']:<11} {side:<8} {item['req']:<7} {item['what']}{' (' + item['note'] + ')' if 'note' in item else ''}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=["check", "write", "answer", "gaps"])
    parser.add_argument("--with", dest="command")
    given = parser.parse_args()
    if given.do == "write":
        VECTORS.write_text(document(cases()))
    elif given.do == "answer":
        for line in sys.stdin:
            print(json.dumps({"out": answer(json.loads(line))}), flush=True)
    elif given.do == "gaps":
        return gaps()
    else:
        return check(given.command)
    return 0


if __name__ == "__main__":
    sys.exit(main())
