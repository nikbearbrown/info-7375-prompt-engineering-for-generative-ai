"""The independent post-apply check (PLAN.md A3).

It walks two folders with its own loop and its own hashing (BLAKE2b), and imports nothing from the
manifest or diff modules, so a bug there cannot hide the same change here. Folder times are ignored.
"""
import hashlib
import os
import stat


def _digest(path):
    h = hashlib.blake2b(digest_size=32)
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 16)
            if not chunk:
                return h.hexdigest()
            h.update(chunk)


def _tree(top):
    found = {}
    stack = [("", top)]
    while stack:
        rel_dir, abs_dir = stack.pop()
        for name in os.listdir(abs_dir):
            rel = rel_dir + "/" + name if rel_dir else name
            full = os.path.join(abs_dir, name)
            st = os.lstat(full)
            if stat.S_ISLNK(st.st_mode):
                found[rel] = ("link", os.readlink(full))
            elif stat.S_ISDIR(st.st_mode):
                found[rel] = ("dir", oct(st.st_mode & 0o7777))
                stack.append((rel, full))
            elif stat.S_ISREG(st.st_mode):
                found[rel] = ("file", oct(st.st_mode & 0o7777), _digest(full))
            else:
                found[rel] = ("other", oct(st.st_mode))
    return found


def tree_hash(top):
    """One BLAKE2b hash over this module's own walk of a folder (PLAN.md A33). The gate binds the sandbox
    after-copy with it, so the binding does not depend on the manifest code either."""
    h = hashlib.blake2b(digest_size=32)
    for rel, entry in sorted(_tree(str(top)).items()):
        h.update(repr((rel, entry)).encode("utf-8"))
    return h.hexdigest()


def compare_trees(a, b):
    """Return the differences between two folders; an empty list means they are the same."""
    ta, tb = _tree(str(a)), _tree(str(b))
    out = []
    for rel in sorted(set(ta) | set(tb)):
        if rel not in tb:
            out.append(f"only in the first: {rel!r}")
        elif rel not in ta:
            out.append(f"only in the second: {rel!r}")
        elif ta[rel] != tb[rel]:
            out.append(f"differs: {rel!r} {ta[rel][:2]} vs {tb[rel][:2]}")
    return out
