# Reproduce the predicted lost update with the same offline capture in both gate modes.

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from job_agent.common.errors import AgentError
from job_agent.js4.demos import premortem


# Print the keys and log rows so the result is inspectable without opening the state files.
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--gate", choices=("on", "off"), required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(premortem(args.state_dir, args.gate == "on"), indent=2))
    except (AgentError, OSError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
