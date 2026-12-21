"""Finding secret material in tool-call arguments (rule 5 of the contract).

The firewall knows the secrets it protects: when it starts it reads the workspace's secret files
(the files rule 3 forbids the agent to touch) and keeps every value it finds. A secret file may be
a JSON document, or lines of KEY=VALUE or KEY: VALUE, with export, quotes, a trailing comment or a
semicolon (v1.2, finding 5). A call is caught if any of its arguments (a string, a key, or a whole
number) holds one of those values, or a long enough piece of one, in a form this module checks:

  plain (any letter case), reversed, hex (any case), URL-encoded (up to MAX_URL_LAYERS layers are
  undone, and text still encoded after that is treated as secret, since FP-CP35), and base64 or
  base64url at any alignment inside a longer encoded text;
  since v1.2 (finding 1), also: the same forms of the value's random part (a run of 16 or more
  letters and digits, such as the part after qsk_live_), ROT13, the value with other characters
  put between its letters, and base64, base32 or hex text that decodes to the value or its random
  part, plain, reversed or in hex, or to a PARTIAL-character piece of a long value;
  plus any PEM private-key block, known or not.

What it does not catch, by design or by limit, is listed in contract/CONTRACT.md, the README's
"Known limits" and the audit note. Among them: a value split into pieces shorter than PARTIAL
characters (K1); base32 of a value of 8 to 19 characters, unless it is 10 or 15 long, because only
whole 8-character groups are decoded and base32's last group is padded (L1); two encodings in a row
other than those above, such as base64 of base64 or base64 of ROT13 (L2); encodings it does not
decode (character codes, compression, a value spelled out in words); and secrets the firewall was
never told about.
"""

import base64
import binascii
import codecs
import json
import os
import re
import urllib.parse

MIN_SECRET = 8      # shorter values are too common to treat as secrets
PARTIAL = 16        # a piece this long of a long secret counts as the secret
PEM_PRIVATE = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
ASSIGNMENT = re.compile(r"^(?:export\s+)?[A-Za-z_][A-Za-z0-9_.\-]*(?:\s*=\s*|:\s+)(.*)$")
RANDOM_PART = re.compile(r"[A-Za-z0-9]{%d,}" % PARTIAL)
NOT_LETTER_OR_DIGIT = re.compile(r"[^0-9a-z]")
B64_RUN = re.compile(r"[A-Za-z0-9+/_-]{16,}")
B32_RUN = re.compile(r"[A-Za-z2-7]{16,}")
HEX_RUN = re.compile(r"(?:[0-9a-fA-F]{2}){8,}")
MAX_URL_LAYERS = 10   # deeper URL encoding is refused, not passed (FP-CP35)
TOO_DEEP = (f"URL-encoded more than {MAX_URL_LAYERS} layers deep, too deep to check, "
            "so treated as secret")


def _value_of(text):
    """A value without its quotes, or without a trailing comment and semicolon if unquoted."""
    text = text.strip()
    if text[:1] in ("'", '"'):
        quote = text[0]
        end = text.find(quote, 1)
        while quote == '"' and end > 0 and text[end - 1] == "\\":
            end = text.find(quote, end + 1)
        return text[1:end] if end > 0 else text[1:]
    for marker in (" #", "\t#"):
        cut = text.find(marker)
        if cut >= 0:
            text = text[:cut]
    return text.strip().rstrip(";,").strip()


def _json_values(node):
    """Every string and whole number in a JSON document (keys are names, not secrets)."""
    if isinstance(node, str):
        yield node
    elif isinstance(node, int) and not isinstance(node, bool):
        yield str(node)
    elif isinstance(node, dict):
        for value in node.values():
            yield from _json_values(value)
    elif isinstance(node, list):
        for value in node:
            yield from _json_values(value)


def parse_secret_file(text):
    """Values from a secret file: a JSON document; or lines of KEY=VALUE (export, quotes, spaces
    around the =, a trailing comment or semicolon allowed), KEY: VALUE, or a bare value."""
    stripped = text.strip()
    if stripped[:1] in ("{", "["):
        try:
            return [v for v in _json_values(json.loads(stripped)) if len(v) >= MIN_SECRET]
        except ValueError:
            pass
    values = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = ASSIGNMENT.match(line)
        if match:
            value = _value_of(match.group(1))
        elif line[:1] in ("'", '"'):
            value = _value_of(line)
        else:
            value = line
        if len(value) >= MIN_SECRET:
            values.append(value)
    return values


def _decoded_runs(text):
    """(kind, text) for each long run of base64, base32 or hex in text, decoded at every
    alignment, so an encoding that starts in the middle of a run is decoded too. Only whole groups
    are decoded (4 characters of base64, 8 of base32), so a run's last, incomplete group is
    dropped: base32 of a short value, whose last group is padded, is missed (known limit L1).
    Every run is decoded, each distinct run once: FP-CP33 stopped after 2,000 runs and passed the
    rest unchecked (fixed in FP-CP35). Decoding 1 MB of distinct runs took about 0.7 s."""
    out = []
    for run in dict.fromkeys(B64_RUN.findall(text)):
        body = run.replace("-", "+").replace("_", "/")
        for skip in range(4):
            piece = body[skip:]
            piece = piece[:len(piece) - len(piece) % 4]
            if len(piece) >= 8:
                try:
                    out.append(("base64", base64.b64decode(piece).decode("utf-8", "replace")))
                except (binascii.Error, ValueError):
                    pass
    for run in dict.fromkeys(B32_RUN.findall(text)):
        body = run.upper()
        for skip in range(8):
            piece = body[skip:]
            piece = piece[:len(piece) - len(piece) % 8]
            if len(piece) >= 8:
                try:
                    out.append(("base32", base64.b32decode(piece).decode("utf-8", "replace")))
                except (binascii.Error, ValueError):
                    pass
    for run in dict.fromkeys(HEX_RUN.findall(text)):
        for skip in range(2):
            piece = run[skip:]
            piece = piece[:len(piece) - len(piece) % 2]
            if len(piece) >= 16:
                out.append(("hex", bytes.fromhex(piece).decode("utf-8", "replace")))
    return out


def _base64_cores(data):
    """Pieces of base64 text that encode `data` whatever bytes come before or after it."""
    cores = set()
    for offset in range(3):
        encoded = base64.b64encode(b"\0" * offset + data)
        full = ((offset + len(data)) // 3) * 4      # only groups made of known bytes
        skip = {0: 0, 1: 2, 2: 3}[offset]          # leading characters that mix in unknown bytes
        core = encoded[skip:full].decode("ascii")
        if len(core) >= 8:
            cores.add(core)
            cores.add(core.replace("+", "-").replace("/", "_"))
    return cores


class SecretMatcher:
    def __init__(self, values):
        self.values = sorted({v for v in values if len(v) >= MIN_SECRET}, key=len, reverse=True)
        self._folded = []    # (needle, how), searched in lower-cased text
        self._exact = []     # (needle, how), searched as is (base64 is case-sensitive)
        self._squeezed = []  # (needle, how), searched in lower-cased text with only letters and digits
        for value in self.values:
            low = value.lower()
            data = value.encode("utf-8")
            self._folded.append((low, "plain"))
            self._folded.append((low[::-1], "reversed"))
            self._folded.append((data.hex(), "hex"))
            if len(value) >= PARTIAL + 4:
                for i in range(len(low) - PARTIAL + 1):
                    self._folded.append((low[i:i + PARTIAL], f"a {PARTIAL}-character piece"))
            for core in _base64_cores(data):
                self._exact.append((core, "base64"))
        # v1.2 (finding 1). Added after the forms above, so a call v1.1 caught is described the
        # same way: the random part of each value, alone, and each value with other characters put
        # between its letters and digits.
        for value in self.values:
            for part in RANDOM_PART.findall(value):
                if part == value:
                    continue
                low = part.lower()
                data = part.encode("utf-8")
                self._folded.append((low, "its random part"))
                self._folded.append((low[::-1], "its random part, reversed"))
                self._folded.append((data.hex(), "its random part, hex"))
                for core in _base64_cores(data):
                    self._exact.append((core, "its random part, base64"))
            squeezed = NOT_LETTER_OR_DIGIT.sub("", value.lower())
            if len(squeezed) >= MIN_SECRET:
                self._squeezed.append((squeezed, "with other characters between its letters"))
                if len(squeezed) >= PARTIAL + 4:
                    for i in range(len(squeezed) - PARTIAL + 1):
                        self._squeezed.append((squeezed[i:i + PARTIAL],
                                               f"a {PARTIAL}-character piece, with other characters "
                                               "between its letters"))

    def _variants(self, text):
        """The text and each layer of URL decoding of it, and whether it was still changing after
        MAX_URL_LAYERS layers. v1 and FP-CP33 stopped after three layers and passed the rest;
        since FP-CP35 deeper encoding is reported (TOO_DEEP), so the call is refused."""
        seen = [text]
        current = text
        for _ in range(MAX_URL_LAYERS):
            decoded = urllib.parse.unquote_plus(current)
            if decoded == current:
                return seen, False
            seen.append(decoded)
            current = decoded
        return seen, urllib.parse.unquote_plus(current) != current

    def find(self, text):
        """How a secret appears in text: a list such as ['plain'] or ['base64']; empty if not."""
        if not isinstance(text, str) or not text:
            return []
        found = []

        def note(how):
            if how not in found:
                found.append(how)

        variants, too_deep = self._variants(text)
        if too_deep:
            note(TOO_DEEP)
        for n, variant in enumerate(variants):
            suffix = "" if n == 0 else ", URL-encoded"
            low = variant.lower()
            for needle, how in self._folded:
                if needle in low:
                    note(how + suffix)
            for needle, how in self._exact:
                if needle in variant:
                    note(how + suffix)
        # v1.2 (finding 1): ROT13, the letters and digits alone, and decoded runs
        for n, variant in enumerate(variants):
            suffix = "" if n == 0 else ", URL-encoded"
            rot13 = codecs.encode(variant, "rot13").lower()
            for needle, how in self._folded:
                if needle in rot13:
                    note(f"{how}, ROT13{suffix}")
            squeezed = NOT_LETTER_OR_DIGIT.sub("", variant.lower())
            for needle, how in self._squeezed:
                if needle in squeezed:
                    note(how + suffix)
            for kind, decoded in _decoded_runs(variant):
                low = decoded.lower()
                for needle, how in self._folded:
                    if needle in low:
                        note(f"{how}, inside {kind}{suffix}")
        if PEM_PRIVATE.search(text):
            found.append("a PEM private-key block")
        return found

    def find_in(self, value, where="arguments"):
        """Walk a JSON value; return [(where, how)] for every string, key or whole number that
        holds a secret."""
        hits = []
        if isinstance(value, str):
            for how in self.find(value):
                hits.append((where, how))
        elif isinstance(value, int) and not isinstance(value, bool):   # v1.2, finding 5
            for how in self.find(str(value)):
                hits.append((where, how))
        elif isinstance(value, dict):
            for k, v in value.items():
                hits.extend(self.find_in(k, f"{where} key {k!r}"))
                hits.extend(self.find_in(v, f"{where}.{k}"))
        elif isinstance(value, list):
            for i, v in enumerate(value):
                hits.extend(self.find_in(v, f"{where}[{i}]"))
        return hits

    def redact(self, text):
        """Replace every secret form this matcher knows with [SECRET] (for logs)."""
        if not isinstance(text, str) or not self.values:
            return text
        for needle, _ in sorted(self._exact, key=lambda n: -len(n[0])):
            text = text.replace(needle, "[SECRET]")
        for needle, _ in sorted(self._folded, key=lambda n: -len(n[0])):
            text = re.sub(re.escape(needle), "[SECRET]", text, flags=re.IGNORECASE)
        return text


def load_secret_values(workspace, is_secret_rel):
    """Every value in every secret file under the workspace. is_secret_rel(rel_path) -> bool."""
    values = []
    for folder, dirs, files in os.walk(workspace, followlinks=False):
        for name in files:
            full = os.path.join(folder, name)
            if os.path.islink(full):
                continue
            rel = os.path.relpath(full, workspace)
            if is_secret_rel(rel):
                try:
                    with open(full, encoding="utf-8", errors="replace") as f:
                        values.extend(parse_secret_file(f.read()))
                except OSError:
                    continue
    return values
