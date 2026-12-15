"""Build the local package index the fixtures install from (no internet needed).

It holds one tiny made-up package, greetlib 1.0.0, as a wheel, in the "simple" layout pip
reads (PEP 503). The A/B outage test stops the service that serves this folder.
Run from this folder: python3 build_index.py
"""
import base64
import hashlib
import os
import zipfile

NAME, VER = "greetlib", "1.0.0"
WHEEL = f"{NAME}-{VER}-py3-none-any.whl"
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = {
    f"{NAME}/__init__.py": 'def greet(name):\n    return f"Hello, {name}!"\n',
    f"{NAME}-{VER}.dist-info/METADATA": f"Metadata-Version: 2.1\nName: {NAME}\nVersion: {VER}\nSummary: Made-up package for README Checker fixtures\n",
    f"{NAME}-{VER}.dist-info/WHEEL": "Wheel-Version: 1.0\nGenerator: build_index.py\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
}


def digest(data):
    return "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()


def main():
    d = os.path.join(HERE, "simple", NAME)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, WHEEL)
    record = f"{NAME}-{VER}.dist-info/RECORD"
    rows = []
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in FILES.items():
            data = text.encode()
            zi = zipfile.ZipInfo(name, date_time=(2026, 12, 15, 0, 0, 0))
            z.writestr(zi, data)
            rows.append(f"{name},{digest(data)},{len(data)}")
        rows.append(f"{record},,")
        z.writestr(zipfile.ZipInfo(record, date_time=(2026, 12, 15, 0, 0, 0)), "\n".join(rows) + "\n")
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    with open(os.path.join(d, "index.html"), "w") as f:
        f.write(f'<!DOCTYPE html><html><body><a href="{WHEEL}#sha256={sha}">{WHEEL}</a></body></html>\n')
    with open(os.path.join(HERE, "simple", "index.html"), "w") as f:
        f.write(f'<!DOCTYPE html><html><body><a href="{NAME}/">{NAME}</a></body></html>\n')
    print(path, sha)


if __name__ == "__main__":
    main()
