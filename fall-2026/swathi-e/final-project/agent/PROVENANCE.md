# Provenance of copied files

Copied unchanged on 2026-12-16 from branch `js5-gate-register-run-swathi-e`,
commit `651b1c2ae45f2140c5d866249339ce9db27e760b`, folder
`fall-2026/swathi-e/js5-gate-register-run/`. Each copy was checked
byte-identical to the source with `cmp`.

| File here | Source path | SHA-256 before (source) | SHA-256 after (copy) |
|---|---|---|---|
| `agent/gate.py` | `agent/gate.py` | `c5196032690c7e0bea4ef0a4d2d3e667221f9180ac1ca103daf7675aef95ebcc` | `c5196032690c7e0bea4ef0a4d2d3e667221f9180ac1ca103daf7675aef95ebcc` |
| `agent/js3/__init__.py` | `agent/js3/__init__.py` | `5c141604c3bbc6fc5a7bef80967c3bce1d5fb91c7f635549fbf03e89e4c1f604` | `5c141604c3bbc6fc5a7bef80967c3bce1d5fb91c7f635549fbf03e89e4c1f604` |
| `agent/js3/descriptions.py` | `agent/js3/descriptions.py` | `f36c9a488884f330889bc01d3cfc5cd66530ff837a7788f6e73d6b740fc2f380` | `f36c9a488884f330889bc01d3cfc5cd66530ff837a7788f6e73d6b740fc2f380` |

`agent/js3/descriptions.py` is copied only because `gate.py` imports it; in JS5 it
was itself copied from JS3 (JS5 commit `fb0143ad`). `agent/__init__.py` is new,
not copied. The docstrings inside the copied files still describe JS5 and JS3;
they are left unchanged here. Adaptation to packet/GATES.md happens in later commits.
