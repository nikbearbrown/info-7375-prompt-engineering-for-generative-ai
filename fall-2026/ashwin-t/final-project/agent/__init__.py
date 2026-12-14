"""TraceCase agent package.

Scope of this package (CONTRACT.md 3.1, 3.2, 3.5):
  policy.py   the tool allow-list as DATA, the refusal as CODE
  model.py    the model seam: `replay` (offline default) and `anthropic`
  loop.py     observe -> decide -> act -> record -> stop, with budgets
  tools/      one module per allowed tool, each read-only

Standard library only. Nothing here opens a network socket except the
`anthropic` adapter, and that adapter is never reached without an API key.
"""

__all__ = ["policy", "model", "loop", "tools"]
