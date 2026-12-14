"""One direct GET of one posting, through the agent's policy and no-redirect fetcher (the same code S5 uses).
Usage: python3 tools/check_one.py greenhouse:stripe:8387820   -> prints the classification; counts against the run's spare liveness budget."""
import json, sys
from datetime import datetime
sys.path.insert(0, ".")
from pathlib import Path
from js4.policy import Policy
from js4.fetch import make_fetch
from js4 import liveness
pid = sys.argv[1]; pol = Policy(Path("."))
res = liveness.check_all([pid], make_fetch(pol, follow_redirects=False), 30)[0]
print(json.dumps(res))
