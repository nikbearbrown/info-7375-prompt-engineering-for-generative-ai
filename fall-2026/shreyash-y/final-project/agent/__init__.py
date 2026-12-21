"""The agent: a loop that asks a model for the next step and acts only through the firewall."""

import sys

if sys.version_info < (3, 11):  # tomllib and newer typing; see README.md, "What you need"
    sys.exit(f"MCP Firewall needs Python 3.11 or newer; this is Python {sys.version.split()[0]} "
             f"({sys.executable}). See README.md, 'What you need'.")
