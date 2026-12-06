"""Plan notifications from observed transitions without calling an LLM."""

from collections.abc import Iterable
from dataclasses import dataclass

SOURCE_UNAVAILABLE = "source-unavailable"

@dataclass(frozen=True)
class Plan:
    events: tuple[str, ...]
    active: tuple[str, ...]

def _signals(values: Iterable[str]) -> set[str]:
    if isinstance(values, str):
        raise ValueError("expected a collection of stable non-empty signal IDs")
    result = set()
    for value in values:
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            raise ValueError("invalid signal ID")
        result.add(value)
    return result

def plan(previous: Iterable[str], observed: Iterable[str] | None) -> Plan:
    """An authoritative list resolves absent signals; None means unknown.

    This function does not persist state or send notifications.
    Persist Plan.active in the caller only after reliable event delivery.
    """
    old = _signals(previous)
    if observed is None:
        new = old | {SOURCE_UNAVAILABLE}
    else:
        new = _signals(observed)
        if SOURCE_UNAVAILABLE in new:
            raise ValueError("reserved signal ID")
    return Plan(tuple(sorted(new - old)), tuple(sorted(new)))