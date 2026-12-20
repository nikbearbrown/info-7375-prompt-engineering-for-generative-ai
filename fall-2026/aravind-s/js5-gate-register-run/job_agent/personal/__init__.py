"""Private mode (P1, PERSONAL.md): the same agent, run on the author's real profile from a private folder.

Nothing here runs unless the command line names the private folder (`python3 -m job_agent private ...
--private-dir DIR`). The folder must be outside this repo and outside any git work tree; every file private
mode writes goes there and carries a marker, so the privacy tests can prove a fresh clone holds none of it.

The modules, in the order a private run uses them:
- privacy.py: the private folder, its refusals and the marker
- profile.py: the private profile (Jane Doe's schema, real values, no contact fields)
- boards.py: the private board list, with the author's approval bound to a fingerprint of the list
- applications.py and xlsx.py: past applications imported read-only from the tracker spreadsheet
- assess.py and text.py: the author's real blockers (each with the posting's quoted words) and the soft catches
- digest.py: the morning digest, counts line first
- run.py: one private run, reusing the loop's fetch, error policy, evidence and board state
- cli.py: the `private` subcommand

It makes no Claude calls (the private gate's Claude budget is 0) and reaches the network only through
fetch.get_board, by way of the loop's own board visit.
"""

PERSONAL_VERSION = "1.0"
