#!/usr/bin/env python3
"""mcppanel - the reference of mcp-panel/CONTRACT.md: what a panel and the MCP service say to each other.

    mcppanel.py check [--with COMMAND]   recompute vectors/mcp-panel.json; with a command, hold that program to it too
    mcppanel.py write                    write the vectors again from the made-up keys below
    mcppanel.py answer                   answer the questions `check --with` asks, one JSON object a line

`check --with` starts COMMAND once, writes one question a line on its input and reads one answer a line. A question is
{"do": NAME, ...inputs}, an answer {"out": VALUE} with null for "refused"; `answer` is this file as such a program and
shows the names and inputs. Needs Python 3.11 and `cryptography` 45 or newer, whose functions do all the cryptography;
only CPace's map from the code to a curve point is written here (SEC-36), and vectors/lan-join-cpace.json holds it.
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
VALUES = json.loads((ROOT / "mcp-panel" / "values.json").read_text())
FIELD, CURVE_A = 2**255 - 19, 486662
P256_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
SPKI_P256 = bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d030107034200")
NUMBER = re.compile(r"0|[1-9][0-9]{0,15}")
FRAME = re.compile(rb"([A-Za-z0-9_-]{86})\.((0|[1-9][0-9]{0,9})\.([1-9][0-9]{0,15})\.([a-z-]{1,16})\.(.*))", re.DOTALL)
SEALED = re.compile(rb"e\.([1-9][0-9]{0,9})\.(.{17,})", re.DOTALL)
SEQUENCE_MAX = 2**32 - 1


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
    code = re.sub(r"[\s-]", "", typed).upper().replace("O", "0").replace("I", "1").replace("L", "1")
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
    return f"mcp1.{service}.{window}.{account}"


def exchange(code, panel, server, panel_nonce, server_nonce, server_scalar, panel_scalar):
    session = bytes.fromhex(panel_nonce) + bytes.fromhex(server_nonce)
    point = generator(code.encode(), framed(b"lumilang-pair-2", panel.encode(), server.encode()), session)
    server_share, panel_share = (multiply(bytes.fromhex(s), point) for s in (server_scalar, panel_scalar))
    shared = multiply(bytes.fromhex(server_scalar), panel_share)
    secret = hashlib.sha512(framed(b"CPace255_ISK", session, shared, server_share, server.encode(), panel_share, panel.encode())).digest()
    return {"server_share": server_share.hex(), "panel_share": panel_share.hex(), "secret": secret.hex()}


def tag(secret, label, text):
    return mac(mac(bytes.fromhex(secret), label.encode()), text).hex()


def bind_text(panel_nonce, server_nonce, public):
    return f"lumilang-mcp-bind-1\n{panel_nonce}\n{server_nonce}\n{public}".encode()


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


def pairing_id(secret):
    return mac(bytes.fromhex(secret), b"mcp-pairing").hex()[:32]


# --- frames

def signed_text(direction, panel, pairing, session, rest):
    return f"lumilang-mcp-frame-1\n{direction}\n{panel}\n{pairing}\n{session or '-'}\n".encode() + rest


def frame_make(key, direction, panel, pairing, session, sequence, expiry, kind, payload):
    rest = f"{sequence}.{expiry}.{kind}.{payload}".encode()
    return sign(key, signed_text(direction, panel, pairing, session, rest)).encode() + b"." + rest


def expiry_good(direction, kind, expiry, now):
    fixed = VALUES["fixed"]
    room = fixed["release_expiry_s"] if kind == "release" else fixed["frame_expiry_max_s"]
    late = fixed["clock_tolerance_s"] if direction == "up" else 0
    return now - late <= expiry <= now + room + fixed["clock_tolerance_s"]


def frame_take(public, direction, panel, pairing, session, last, now, frame):
    """The frame's sequence, kind and payload; None for anything that must not be acted on or answered. The signature
    is checked before a byte of the frame is used for more than finding it."""
    parts = FRAME.fullmatch(frame)
    if not parts or not verify(public, signed_text(direction, panel, pairing, session, parts[2]), parts[1].decode()):
        return None
    sequence, expiry, kind = int(parts[3]), int(parts[4]), parts[5].decode()
    known = VALUES["kinds"][direction].get(kind)
    if known and known["session"] != bool(session):
        return None
    in_order = last < sequence <= SEQUENCE_MAX if session else sequence == 0
    if not in_order or not expiry_good(direction, kind, expiry, now):
        return None
    return {"sequence": sequence, "kind": kind, "payload": parts[6].decode()}


def session_id(hello, welcome):
    return hashlib.sha256(b"lumilang-mcp-session-1\n" + hashlib.sha256(hello).digest() + hashlib.sha256(welcome).digest()).hexdigest()


def up_key(number, public, session):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    shared = private_key(number).exchange(ec.ECDH(), public_key(public))
    return HKDF(hashes.SHA256(), 32, bytes.fromhex(session), b"lumilang-mcp-up-1").derive(shared).hex()


def up_text(panel, pairing, session, sequence):
    return f"lumilang-mcp-up-1\n{panel}\n{pairing}\n{session}\n{sequence}".encode()


def up_seal(key, panel, pairing, session, sequence, frame):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    body = AESGCM(bytes.fromhex(key)).encrypt(sequence.to_bytes(12, "big"), frame, up_text(panel, pairing, session, sequence))
    return f"e.{sequence}.".encode() + body


def up_open(key, panel, pairing, session, last, sealed):
    """The signed frame inside; None when it was changed, moved or repeated. frame_take() then judges it."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    parts = SEALED.fullmatch(sealed)
    if not parts or not last < int(parts[1]) <= SEQUENCE_MAX:
        return None
    sequence = int(parts[1])
    try:
        frame = AESGCM(bytes.fromhex(key)).decrypt(sequence.to_bytes(12, "big"), parts[2], up_text(panel, pairing, session, sequence))
    except InvalidTag:
        return None
    inner = FRAME.fullmatch(frame)
    return frame if inner and int(inner[3]) == sequence else None


# --- the certificate

def certificate_good(der, public, authority, now):
    """What the panel checks before it keeps a certificate: its own key, its own name; the broker judges the chain."""
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization as s
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
    leaf, issuer = x509.load_der_x509_certificate(der), x509.load_der_x509_certificate(authority)
    leaf.verify_directly_issued_by(issuer)
    names = [name.value for name in leaf.subject]
    usage = leaf.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
    held = b64(leaf.public_key().public_bytes(s.Encoding.X962, s.PublicFormat.UncompressedPoint))
    return (held == public and names == [panel_id(public)] and leaf.subject.get_attributes_for_oid(NameOID.COMMON_NAME) != []
            and list(usage) == [ExtendedKeyUsageOID.CLIENT_AUTH]
            and leaf.not_valid_before_utc.timestamp() <= now <= leaf.not_valid_after_utc.timestamp())


# --- the questions

def hexed(value):
    return value.hex() if isinstance(value, bytes) else value


ANSWERS = {
    "code_read": lambda q: code_read(q["typed"]),
    "panel_id": lambda q: panel_id(q["public"]),
    "exchange": lambda q: exchange(q["code"], q["panel_nonce"], server_text(q["service"], q["window"], q["account"]), q["panel_nonce"],
                                   q["server_nonce"], q["server_scalar"], q["panel_scalar"]),
    "tag": lambda q: tag(q["secret"], q["label"], q["text"].encode()),
    "pairing_id": lambda q: pairing_id(q["secret"]),
    "offer_open": lambda q: offer_open(q["secret"], q["offer"]),
    "bind": lambda q: verify(q["public"], bind_text(q["panel_nonce"], q["server_nonce"], q["public"]), q["signature"]),
    "frame_take": lambda q: frame_take(q["public"], q["direction"], q["panel"], q["pairing"], q["session"], q["last"], q["now"],
                                       bytes.fromhex(q["frame"])),
    "session_id": lambda q: session_id(bytes.fromhex(q["hello"]), bytes.fromhex(q["welcome"])),
    "up_key": lambda q: up_key(q["private"], q["public"], q["session"]),
    "up_open": lambda q: up_open(q["key"], q["panel"], q["pairing"], q["session"], q["last"], bytes.fromhex(q["sealed"])),
    "up_seal": lambda q: up_seal(q["key"], q["panel"], q["pairing"], q["session"], q["sequence"], bytes.fromhex(q["frame"])),
    "frame_make": lambda q: frame_make(q["private"], q["direction"], q["panel"], q["pairing"], q["session"], q["sequence"],
                                       q["expiry"], q["kind"], q["payload"]),
    "certificate": lambda q: certificate_good(bytes.fromhex(q["der"]), q["public"], bytes.fromhex(q["authority"]), q["now"]),
}


def answer(question):
    try:
        return hexed(ANSWERS[question["do"]](question))
    except (ValueError, KeyError):
        return None


# --- the vectors: made-up keys, codes and names, none of them in use anywhere

def scalar(name):
    return f"{int.from_bytes(hashlib.sha256(f'lumilang-interfaces made-up key: {name}'.encode()).digest(), 'big') % (P256_ORDER - 1) + 1:064x}"


NOW = 1798300000


def request_and_certificate(panel_key, panel):
    import datetime
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
    key, authority_key = private_key(panel_key), private_key(scalar("authority"))
    day = datetime.timedelta(days=1)
    now = datetime.datetime.fromtimestamp(NOW, datetime.timezone.utc)
    name = lambda text: x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, text)])   # noqa: E731
    request = x509.CertificateSigningRequestBuilder().subject_name(x509.Name([])).sign(key, hashes.SHA256())
    authority = (x509.CertificateBuilder().subject_name(name("made-up authority")).issuer_name(name("made-up authority"))
                 .public_key(authority_key.public_key()).serial_number(1).not_valid_before(now - day).not_valid_after(now + 3650 * day)
                 .add_extension(x509.BasicConstraints(True, 0), True).sign(authority_key, hashes.SHA256()))
    leaf = (x509.CertificateBuilder().subject_name(name(panel)).issuer_name(authority.subject).public_key(key.public_key())
            .serial_number(0x10000000000000000000000000000002).not_valid_before(now - day).not_valid_after(now + 90 * day)
            .add_extension(x509.BasicConstraints(False, None), True)
            .add_extension(x509.KeyUsage(True, False, False, False, False, False, False, False, False), True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CLIENT_AUTH]), False).sign(authority_key, hashes.SHA256()))
    der = serialization.Encoding.DER
    return request.public_bytes(der), leaf.public_bytes(der), authority.public_bytes(der)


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
    code = add("a code as shown", "code_read", typed="7K2Q-X9MD")
    add("lower case, spaces and the letters that look like digits", "code_read", typed=" 7k2q xoil ")
    add("U is in no code", "code_read", typed="7K2QX9MU")
    add("too short", "code_read", typed="7K2QX9M")
    panel = add("the panel's id comes from its key", "panel_id", public=panel_public)
    add("the MCP service's key gives another", "panel_id", public=mcp_public)

    nonces = {"panel_nonce": "00112233445566778899aabbccddeeff", "server_nonce": "ffeeddccbbaa99887766554433221100"}
    run = {"code": code, "service": "mcp.example.org", "window": "7K2", "account": "a1b2c3d4e5f60718", **nonces,
           "server_scalar": "11" * 32, "panel_scalar": "22" * 32}
    secret = add("a pairing exchange", "exchange", **run)["secret"]
    add("another code gives another secret", "exchange", **{**run, "code": "7K2QX9ME"})
    add("another account gives another secret", "exchange", **{**run, "account": "a1b2c3d4e5f60719"})
    add("another nonce of the panel gives another secret", "exchange", **{**run, "panel_nonce": "00" * 16})
    pairing = add("the pairing's id", "pairing_id", secret=secret)
    signature = sign(panel_key, bind_text(**nonces, public=panel_public))
    add("the panel's key signed this exchange", "bind", public=panel_public, signature=signature, **nonces)
    add("not another exchange", "bind", public=panel_public, signature=signature, **{**nonces, "server_nonce": "00" * 16})
    add("not under another key", "bind", public=other_public, signature=signature, **nonces)
    offer = {"v": 1, "pairing": pairing, "panel": panel, "mcp": mcp_public, "broker": "mqtts://broker.example.org:8883",
             "renew": "https://api.example.org/v1/enroll/renew", "label": "A*****", "trust": 604800}
    sealed = offer_seal(secret, json.dumps(offer, separators=(",", ":")))
    add("the service's offer", "offer_open", secret=secret, offer=sealed)
    add("a changed offer", "offer_open", secret=secret, offer=sealed[:-1] + ("0" if sealed[-1] != "0" else "1"))
    add("the panel's answer: allowed", "tag", secret=secret, label="mcp-answer", text=f"allow.{NOW + 604800}")
    add("the panel's answer: refused", "tag", secret=secret, label="mcp-answer", text="refuse.0")
    add("the panel kept its certificate", "tag", secret=secret, label="mcp-done", text="ok")

    request, leaf, authority = STORED or request_and_certificate(panel_key, panel)
    share = b64(request) + "." + signature
    add("the request and the signature, bound to the code", "tag", secret=secret, label="mcp-share", text=share)
    add("the certificate, bound to the code", "tag", secret=secret, label="mcp-cert", text=b64(leaf))
    certificate = {"der": leaf, "public": panel_public, "authority": authority}
    add("the panel's certificate", "certificate", **certificate, now=NOW)
    add("a certificate for another key", "certificate", **{**certificate, "public": other_public}, now=NOW)
    add("a certificate past its end", "certificate", **certificate, now=NOW + 100 * 86400)

    ends = {"panel": panel, "pairing": pairing}
    panel_once, mcp_once = scalar("panel, one connection"), scalar("mcp, one connection")
    text = lambda value: json.dumps(value, separators=(",", ":"))   # noqa: E731
    hello = frame_make(panel_key, "up", **ends, session="", sequence=0, expiry=NOW + 60, kind="hello",
                       payload=text({"v": 1, "r": "0123456789abcdef0123456789abcdef", "e": public_text(private_key(panel_once)), "max": 32768}))
    welcome = frame_make(mcp_key, "dn", **ends, session="", sequence=0, expiry=NOW + 60, kind="welcome",
                         payload=text({"v": 1, "hello": hashlib.sha256(hello).hexdigest(), "r": "fedcba9876543210fedcba9876543210",
                                       "e": public_text(private_key(mcp_once))}))
    take_up = {"public": panel_public, "direction": "up", **ends, "now": NOW}
    take_dn = {"public": mcp_public, "direction": "dn", **ends, "now": NOW}
    add("the panel's hello", "frame_take", **take_up, session="", last=0, frame=hello)
    add("the service's welcome", "frame_take", **take_dn, session="", last=0, frame=welcome)
    session = add("the connection both now name", "session_id", hello=hello, welcome=welcome)
    key = add("the key for what the panel sends, as the panel makes it", "up_key", private=panel_once, public=public_text(private_key(mcp_once)), session=session)
    add("and as the service makes it", "up_key", private=mcp_once, public=public_text(private_key(panel_once)), session=session)

    down = {**ends, "session": session, "expiry": NOW + 60}
    screen = frame_make(mcp_key, "dn", **down, sequence=1, kind="screen", payload='{"type":"label","text":"Gr\u00fcezi. 21.5"}')
    here = {**take_dn, "session": session, "last": 0}
    add("a screen", "frame_take", **here, frame=screen)
    add("the same again", "frame_take", **{**here, "last": 1}, frame=screen)
    add("on a later connection", "frame_take", **{**here, "session": "00" * 32}, frame=screen)
    add("on another panel", "frame_take", **{**here, "panel": panel_id(other_public)}, frame=screen)
    add("under another pairing", "frame_take", **{**here, "pairing": "00" * 16}, frame=screen)
    add("sent back up", "frame_take", **{**here, "direction": "up"}, frame=screen)
    add("past its expiry", "frame_take", **{**here, "now": NOW + 61}, frame=screen)
    add("changed by one bit in the payload", "frame_take", **here, frame=flip(screen, len(screen) - 4))
    add("changed by one bit in the signature", "frame_take", **here, frame=flip(screen, 10))
    add("another sequence number", "frame_take", **here, frame=screen.replace(b".1.", b".2.", 1))
    add("another kind", "frame_take", **here, frame=screen.replace(b".screen.", b".state.", 1))
    add("a key the panel does not trust", "frame_take", **here,
        frame=frame_make(other_key, "dn", **down, sequence=1, kind="screen", payload="{}"))
    add("a kind only a connection may carry, sent without one", "frame_take", **{**here, "session": ""},
        frame=frame_make(mcp_key, "dn", **{**down, "session": ""}, sequence=0, kind="screen", payload="{}"))
    add("a hello inside a connection", "frame_take", **take_up, session=session, last=0,
        frame=frame_make(panel_key, "up", **down, sequence=1, kind="hello", payload="{}"))
    add("a signature valid for longer than a frame may be", "frame_take", **here,
        frame=frame_make(mcp_key, "dn", **{**down, "expiry": NOW + 4000}, sequence=2, kind="clear", payload="{}"))
    add("a kind this version does not know is still a good frame, answered unknown_kind", "frame_take", **here,
        frame=frame_make(mcp_key, "dn", **down, sequence=3, kind="newer", payload="{}"))
    add("an unsigned message", "frame_take", **here, frame=b'{"type":"label"}')
    add("a tool request", "frame_take", **here,
        frame=frame_make(mcp_key, "dn", **down, sequence=4, kind="tool", payload='{"tool":"panel_net_ping","args":{"host":"192.0.2.7"}}'))
    add("a release, good for 30 days", "frame_take", **take_up, session="", last=0,
        frame=frame_make(panel_key, "up", **ends, session="", sequence=0, expiry=NOW + 2592000, kind="release", payload="{}"))

    tap = frame_make(panel_key, "up", **down, sequence=1, kind="input", payload='{"id":"ok","event":"tap"}')
    opening = {"key": key, **ends, "session": session}
    sealed_tap = up_seal(key, **ends, session=session, sequence=1, frame=tap)
    add("a tap, sealed", "up_seal", **opening, sequence=1, frame=tap)
    add("opened by the service", "up_open", **opening, last=0, sealed=sealed_tap)
    add("and the frame inside", "frame_take", **take_up, session=session, last=0, frame=tap)
    add("sealed: the same again", "up_open", **opening, last=1, sealed=sealed_tap)
    add("sealed: moved to another place", "up_open", **opening, last=0, sealed=sealed_tap.replace(b"e.1.", b"e.2.", 1))
    add("sealed: another panel", "up_open", **{**opening, "panel": panel_id(other_public)}, last=0, sealed=sealed_tap)
    add("sealed: changed by one bit", "up_open", **opening, last=0, sealed=flip(sealed_tap, len(sealed_tap) - 1))
    add("sealed: another number inside than outside", "up_open", **opening, last=0,
        sealed=up_seal(key, **ends, session=session, sequence=5, frame=tap))
    make = {"direction": "up", **down, "sequence": 7, "kind": "answer", "payload": '{"re":4,"ok":false,"why":"permission","permission":"network-discovery"}'}
    add("a refusal the program signs itself; any signature that verifies is right", "frame_make", private=panel_key, **make)
    return ask, {"x509": [part.hex() for part in (request, leaf, authority)]}


STORED = None


def cases():
    """The vectors as the file should hold them; the X.509 texts are read from it, as their signatures are random."""
    global STORED
    if VECTORS.is_file():
        STORED = [bytes.fromhex(text) for text in json.loads(VECTORS.read_text())["x509"]]
    ask, extra = questions()
    return [{"shows": shows, **question, "out": answer(question)} for shows, question in ask], extra


def document(rows, extra):
    about = ("mcp-panel/CONTRACT.md. One question a row, asked as tools/mcppanel.py's `check --with` asks it; out null: refused. "
             "Bytes are lowercase hex, keys and signatures base64url. x509: the certificate request, the certificate and its "
             "authority of these rows, DER. Every key, code, name and address is made up and in use nowhere.")
    lines = ",\n".join("  " + json.dumps(row, ensure_ascii=False) for row in rows)
    return f'{{"about": {json.dumps(about)},\n "now": {NOW},\n "x509": {json.dumps(extra["x509"])},\n "cases": [\n{lines}\n]}}\n'


def right(row, given):
    """frame_make's signature may be any that verifies; every other answer has one value."""
    if row["do"] != "frame_make" or not isinstance(given, str):
        return given == row["out"]
    public = public_text(private_key(row["private"]))
    taken = frame_take(public, row["direction"], row["panel"], row["pairing"], row["session"], 0, row["expiry"] - 60, bytes.fromhex(given))
    return taken == {"sequence": row["sequence"], "kind": row["kind"], "payload": row["payload"]}


def check(command):
    rows, extra = cases()
    if not VECTORS.is_file() or VECTORS.read_text() != document(rows, extra):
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


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=["check", "write", "answer"])
    parser.add_argument("--with", dest="command")
    given = parser.parse_args()
    if given.do == "write":
        rows, extra = cases()
        VECTORS.write_text(document(rows, extra))
    elif given.do == "answer":
        for line in sys.stdin:
            print(json.dumps({"out": answer(json.loads(line))}), flush=True)
    else:
        return check(given.command)
    return 0


if __name__ == "__main__":
    sys.exit(main())
