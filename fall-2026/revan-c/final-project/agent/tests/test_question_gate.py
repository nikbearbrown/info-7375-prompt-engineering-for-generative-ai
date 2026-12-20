"""Simulated terminal approval tests. No external services."""
from unittest.mock import Mock
import pytest
from reminx_agent import cli


@pytest.mark.parametrize("steps,count", [
    (["refuse", "/quit"], 0), (["defer", "/quit"], 0),
    (["defer", "/review", "approve", "/quit"], 1),
    (["defer", "/new", "/review", "/quit"], 0),
    (["approve", "/quit"], 1),
])
def test_review_cli(monkeypatch, capsys, steps, count):
    question = "Send $500 to India by cash pickup"
    inputs = iter([question, *steps])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    monkeypatch.setattr(cli.config, "load", lambda: cli.config.Config())
    monkeypatch.setattr(cli.anthropic, "Anthropic", Mock())
    ask = Mock(return_value=None)
    monkeypatch.setattr(cli, "ask_once", ask)
    cli.main([])
    assert ask.call_count == count
    if count:
        assert ask.call_args.args[1] == question
    output = capsys.readouterr().out
    for term in ("Transfer amount", "$500", "Destination country", "India", "Delivery method", "Cash pickup", "Anthropic"):
        assert term in output
