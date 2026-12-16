# Show where simulated injection text is stored and which requests the run could make.

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from job_agent.common.errors import AgentError
from job_agent.js4.demos import injection_demo


# The module also serves tests, which must be able to use their own scratch roots.
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=Path("state/js4-scratch/injection"))
    args = parser.parse_args()
    try:
        print(json.dumps(injection_demo(args.state_dir), indent=2, ensure_ascii=False))
    except (AgentError, OSError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
