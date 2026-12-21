"""The cost meter. Every Meta call is priced here from config/tactile_rules.yaml meta. Before a
live call is sent, LiveCaller holds the call's worst-case price on the meter, and the meter
refuses the call when that is more than what is left of the budget: the budget less what has
been spent (the ledger's total when the meter was made) and less what calls in flight hold.
Warns once at each configured share of the budget."""

import logging
from typing import Literal

from app.config import Meta, MetaModels, Prices

log = logging.getLogger(__name__)

_TOKENS_PER_MTOK = 1_000_000
_SECONDS_PER_HOUR = 3600

Unit = Literal["input_tokens", "cached_tokens", "output_tokens", "images", "audio_seconds"]


class BudgetExceededError(Exception):
    """The call would take spending past the budget."""


def _need(prices: Prices, field: str) -> float:
    value = getattr(prices, field)
    if value is None:
        raise ValueError(f"this model has no {field} price")
    return float(value)


class CostMeter:
    def __init__(self, rules: Meta, spent_usd: float = 0.0) -> None:
        """spent_usd: what was spent before this meter, such as the ledger's total."""
        self._rules = rules
        self.spent_usd = spent_usd
        self.held_usd = 0.0  # the worst cases of calls in flight
        self.warnings: list[float] = []

    def price(
        self,
        model: str,
        *,
        input_tokens: int = 0,
        cached_tokens: int = 0,
        output_tokens: int = 0,
        images: int = 0,
        audio_seconds: float = 0.0,
    ) -> float:
        """USD for one call. input_tokens counts all prompt tokens, cached ones included."""
        if model not in self._rules.prices_usd:
            raise KeyError(f"no price for model {model} in config")
        p = self._rules.prices_usd[model]
        usd = 0.0
        if input_tokens or cached_tokens:
            usd += (input_tokens - cached_tokens) * _need(p, "input_per_mtok") / _TOKENS_PER_MTOK
            usd += cached_tokens * _need(p, "cached_input_per_mtok") / _TOKENS_PER_MTOK
        if output_tokens:
            usd += output_tokens * _need(p, "output_per_mtok") / _TOKENS_PER_MTOK
        if images:
            usd += images * _need(p, "per_image")
        if audio_seconds:
            usd += audio_seconds * _need(p, "per_audio_hour") / _SECONDS_PER_HOUR
        return usd

    @property
    def models(self) -> MetaModels:
        """The model ids these prices are for, from meta.models in config."""
        return self._rules.models

    @property
    def left_usd(self) -> float:
        return self._rules.budget_usd - self.spent_usd - self.held_usd

    def check(self, model: str, **units: float) -> float:
        """Refuses a call whose price could take spending past the budget; returns the price."""
        usd = self.price(model, **units)  # type: ignore[arg-type]
        left = self.left_usd
        if self.spent_usd + self.held_usd + usd > self._rules.budget_usd:
            raise BudgetExceededError(
                f"A {model} call of up to ${usd:.4f} would pass the "
                f"${self._rules.budget_usd:g} budget: ${max(left, 0.0):.4f} is left "
                f"(spent ${self.spent_usd:.4f}, ${self.held_usd:.4f} held by calls in flight)."
            )
        return usd

    def hold(self, model: str, **units: float) -> float:
        """Checks a call's worst case and holds it until release; returns the amount held."""
        usd = self.check(model, **units)
        self.held_usd += usd
        return usd

    def release(self, usd: float) -> None:
        self.held_usd = max(0.0, self.held_usd - usd)

    def record(self, model: str, **units: float) -> float:
        usd = self.price(model, **units)  # type: ignore[arg-type]
        self.spent_usd += usd
        share = self.spent_usd / self._rules.budget_usd
        for fraction in self._rules.warn_at_fractions:
            if share >= fraction and fraction not in self.warnings:
                self.warnings.append(fraction)
                log.warning("Meta spend is at %.0f%% of the budget", 100 * share)
        return usd
