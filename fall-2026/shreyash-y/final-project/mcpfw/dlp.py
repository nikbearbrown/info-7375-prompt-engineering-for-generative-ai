"""Finding secret material in tool-call arguments (rule 5 of the contract).

The firewall knows the secrets it protects: when it starts it reads the workspace's secret files
(the files rule 3 forbids the agent to touch) and keeps every value it finds. A call is caught if any
of its arguments holds one of those values, or a long enough piece of one, in a form this module
checks:

  plain (any letter case), reversed, hex (any case), URL-encoded (decoded up to three times), and
  base64 or base64url at any alignment inside a longer encoded text;
  plus any PEM private-key block, known or not.

What it does not catch, by design or by limit, is listed in contract/CONTRACT.md and the audit note:
a value split into pieces shorter than PARTIAL characters, other encodings (rot13, character codes,
a value spelled out in words), and secrets the firewall was never told about.
"""

import base64
import os
import re
import urllib.parse

MIN_SECRET = 8      # shorter values are too common to treat as secrets
PARTIAL = 16        # a piece this long of a long secret counts as the secret
PEM_PRIVATE = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")


def parse_secret_file(text):
    """Values from a secret file: KEY=VALUE lines (export and quotes allowed), or bare lines."""
    values = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" in line:
            line = line.split("=", 1)[1].strip()
        if len(line) >= 2 and line[0] == line[-1] and line[0] in "'\"":
            line = line[1:-1]
        if len(line) >= MIN_SECRET:
            values.append(line)
    return values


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
        self._folded = []   # (needle, how), searched in lower-cased text
        self._exact = []    # (needle, how), searched as is (base64 is case-sensitive)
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

    def _variants(self, text):
        seen = [text]
        current = text
        for _ in range(3):
            decoded = urllib.parse.unquote_plus(current)
            if decoded == current:
                break
            seen.append(decoded)
            current = decoded
        return seen

    def find(self, text):
        """How a secret appears in text: a list such as ['plain'] or ['base64']; empty if not."""
        if not isinstance(text, str) or not text:
            return []
        found = []
        for n, variant in enumerate(self._variants(text)):
            suffix = "" if n == 0 else ", URL-encoded"
            low = variant.lower()
            for needle, how in self._folded:
                if needle in low and how + suffix not in found:
                    found.append(how + suffix)
            for needle, how in self._exact:
                if needle in variant and how + suffix not in found:
                    found.append(how + suffix)
        if PEM_PRIVATE.search(text):
            found.append("a PEM private-key block")
        return found

    def find_in(self, value, where="arguments"):
        """Walk a JSON value; return [(where, how)] for every string (or key) that holds a secret."""
        hits = []
        if isinstance(value, str):
            for how in self.find(value):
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
