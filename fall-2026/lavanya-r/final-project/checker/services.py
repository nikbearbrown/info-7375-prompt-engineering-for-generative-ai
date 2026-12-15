"""The local package index the fixtures install from, on an internal Docker network.

`docker network create --internal` gives a network with no route to the internet; only the
index container (name pypi.local) and the sandbox are on it. up=False creates the network
but no index: a simulated outage of an outside dependency, with nothing wrong in the README.
"""
import os
import subprocess
import uuid

from .sandbox import LABEL, SandboxError

INDEX_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fixtures", "_index", "simple")
HOST = "pypi.local"


def _docker(*args, check=True):
    p = subprocess.run(["docker", *args], capture_output=True, text=True)
    if check and p.returncode != 0:
        raise SandboxError(f"docker {' '.join(args[:2])} failed: {p.stderr.strip()}")
    return p.stdout.strip()


class LocalIndex:
    def __init__(self, image, up=True):
        self.image, self.up = image, up
        self.network = f"readme-checker-{uuid.uuid4().hex[:8]}"
        self.container = None
        self.pip_env = {"PIP_INDEX_URL": f"http://{HOST}:8080/simple/", "PIP_TRUSTED_HOST": HOST,
                        "PIP_TIMEOUT": "10", "PIP_NO_CACHE_DIR": "1"}

    def __enter__(self):
        _docker("network", "create", "--internal", "--label", LABEL, self.network)
        if self.up:
            self.container = _docker("run", "-d", "--pull", "never", "--label", LABEL,
                                     "--network", self.network, "--network-alias", HOST,
                                     "--workdir", "/index", "--entrypoint", "python",
                                     self.image, "-m", "http.server", "8080")
            _docker("cp", INDEX_DIR, f"{self.container}:/index/")
            # wait until it answers inside the network
            probe = ("import urllib.request,time\nfor i in range(50):\n try:\n  urllib.request.urlopen("
                     f"'http://{HOST}:8080/simple/', timeout=1); break\n except Exception: time.sleep(0.2)")
            _docker("run", "--rm", "--pull", "never", "--network", self.network, "--entrypoint", "python",
                    self.image, "-c", probe)
        return self

    def __exit__(self, *exc):
        if self.container:
            _docker("rm", "-f", self.container, check=False)
        _docker("network", "rm", self.network, check=False)
        return False
