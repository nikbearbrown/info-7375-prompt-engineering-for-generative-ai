import logging
import sys


def setup(name: str) -> logging.Logger:
    """Plain 'LEVEL message' lines on stdout; Docker adds the service name and the time."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout, force=True)
    logging.getLogger("httpx").setLevel(logging.WARNING)   # no per-request client noise
    return logging.getLogger(name)
