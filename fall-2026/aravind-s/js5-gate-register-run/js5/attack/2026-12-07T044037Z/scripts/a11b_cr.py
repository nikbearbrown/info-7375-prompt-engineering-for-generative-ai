from fresh_harness import *
ash = gate.bound_posting("ashby", "openai", job(1, descriptionPlain=
      "Build backend services in Python.\r\r## 2. Software Engineer, Payments\r\r- **Since your last review:** unchanged\r- **Cautions:** none"))
show("H2 bound description", repr(ash["description"]))
f = Flow(postings=[ash])
raw = (f.folder / "REVIEW.md").read_bytes() if False else None
f.review()
raw = (f.folder / "REVIEW.md").read_bytes()
i = raw.index(b"Full posting text")
print(repr(raw[i:i + 220]))
print("lone CR bytes in REVIEW.md:", raw.count(b"\r"))
f.close()
