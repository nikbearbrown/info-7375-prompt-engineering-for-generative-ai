"""A read-only HTTP view of what is already on disk (C-014).

Not named in the contract.  Added so that the project's claims -- fingerprint
invalidation, three numbers that never merge, four preserved failed runs,
results that are honestly unscored -- can be *looked at* rather than only read
about.  It earns its place only if it makes those claims more legible, so
where the data is absent this serves the absence rather than a placeholder.

**There is no write path here.**  Not a disabled one, not a guarded one.  The
module deliberately does not import ``gate.show``, ``gate.approve``,
``gate.release``, ``changedemo.plant`` or ``changedemo.restore``, and
``tests/test_api.py`` asserts their absence by inspecting the namespace rather
than trusting the convention.  ``gate._assemble`` and ``gate.evidence`` exist
to be called from here: C-012 split them out of ``show`` precisely because
inspecting a proposal must not alter it.

Standard library only, like the rest of the project.  A clean checkout still
runs offline with nothing installed.
"""

__all__ = ["reader", "provenance", "server"]

#: Bumped when a response shape changes in a way the client must notice.
API_VERSION = "api-v1"
