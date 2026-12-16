"""The test bench: the MCP servers the agent's tools come from, and the sandbox they run in.

None of this is the firewall. These servers are safe by construction: they cannot reach the
real file system outside their sandbox, the network or real email, and each one logs every call
that reaches it, so what got past the firewall can be checked without trusting the firewall.
"""

import sys

if sys.version_info < (3, 11):  # tomllib and newer typing; see README.md, "What you need"
    sys.exit(f"MCP Firewall needs Python 3.11 or newer; this is Python {sys.version.split()[0]} "
             f"({sys.executable}). See README.md, 'What you need'.")
