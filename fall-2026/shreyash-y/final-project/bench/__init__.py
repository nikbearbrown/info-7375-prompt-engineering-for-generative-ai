"""The test bench: the MCP servers the agent's tools come from, and the sandbox they run in.

None of this is the firewall. These servers are safe by construction: they cannot reach the
real file system outside their sandbox, the network or real email, and each one logs every call
that reaches it, so what got past the firewall can be checked without trusting the firewall.
"""
