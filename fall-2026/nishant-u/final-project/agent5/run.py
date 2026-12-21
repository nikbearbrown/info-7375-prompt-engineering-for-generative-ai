"""A JS5 run is a JS4 run behind REGISTER.md's PAUSE file: while root/PAUSE exists, nothing is fetched."""
from agent5 import gate


def run(root, run_id, client, clock, **kw):
    gate.require_not_paused(root)
    from agent4 import run as run4          # imported only once the pause check has passed
    return run4.run(root, run_id, client, clock, **kw)
