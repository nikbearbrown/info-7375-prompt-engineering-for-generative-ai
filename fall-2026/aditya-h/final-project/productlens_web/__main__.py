"""Start the ProductLens web interface.

  python3 -m productlens_web                 local, mock only, http://127.0.0.1:8765
  python3 -m productlens_web --allow-live    local, mock and live (live asks for the same typed confirmation as the CLI)
  python3 -m productlens_web --public        mock only, binds 0.0.0.0 (for a hosted demo); live is impossible
"""

import argparse
import os
import sys

from .server import serve


def main(argv=None):
    p = argparse.ArgumentParser(prog="productlens_web", description="Web interface for ProductLens AI.")
    p.add_argument("--host", default=None, help="default 127.0.0.1 (0.0.0.0 with --public)")
    p.add_argument("--port", type=int, default=None, help="default 8765; with --public, $PORT or 10000 (Render's default)")
    p.add_argument("--allow-live", action="store_true", help="allow live runs (local only; never with --public)")
    p.add_argument("--public", action="store_true", help="mock-only public demo mode")
    p.add_argument("--allowed-host", action="append", default=[], help="extra Host header to accept locally")
    a = p.parse_args(argv)
    if a.public and a.allow_live:
        print("refused: --public is mock-only; live execution is not exposed publicly", file=sys.stderr)
        return 2
    host = a.host or ("0.0.0.0" if a.public else "127.0.0.1")
    if a.port is None:
        a.port = int(os.environ.get("PORT", "10000")) if a.public else 8765
    if a.allow_live and host not in ("127.0.0.1", "localhost", "::1"):
        print("refused: --allow-live only binds to this machine (127.0.0.1)", file=sys.stderr)
        return 2
    httpd, backend = serve(host, a.port, allow_live=a.allow_live, public=a.public, allowed_hosts=a.allowed_host)
    mode = "PUBLIC DEMO (mock only)" if a.public else ("mock + LIVE" if backend.allow_live else "mock only")
    shown = "127.0.0.1" if host in ("0.0.0.0", "127.0.0.1") else host
    print(f"ProductLens web · {mode} · http://{shown}:{a.port}/   (Ctrl+C to stop)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
