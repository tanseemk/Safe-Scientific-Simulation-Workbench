"""Trace parser candidate values back to numbers stated in the request."""
from __future__ import annotations

import re

from . import contract as C
from .validation.engine import _issue


NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9_\u0400-\u04ff])[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
)

WORD_NUMBERS = {
    "zero": 0.0, "none": 0.0, "rest": 0.0, "stationary": 0.0,
    "undamped": 0.0, "unloaded": 0.0,
    "one": 1.0, "two": 2.0, "three": 3.0, "four": 4.0, "five": 5.0,
    "six": 6.0, "seven": 7.0, "eight": 8.0, "nine": 9.0, "ten": 10.0,
    "half": 0.5,
}


def prompt_numbers(prompt: str) -> list[float]:
    text = prompt.replace("\u2212", "-")
    numbers = []
    for match in NUMBER_RE.finditer(text):
        try:
            numbers.append(float(match.group(0)))
        except (TypeError, ValueError, OverflowError):
            continue
    for word in re.findall(r"[A-Za-z]+", text.lower()):
        if word in WORD_NUMBERS:
            numbers.append(WORD_NUMBERS[word])
    return numbers


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-12 + 1e-9 * abs(b)


def unconsumed_numbers(prompt: str, candidate: dict) -> list[float]:
    if not isinstance(candidate, dict):
        return prompt_numbers(prompt)
    numbers = prompt_numbers(prompt)
    consumed = set()
    specs = C.field_specs()
    aliases = C.ext()["unit_aliases"]
    from .validation.units import normalise_unit, to_si
    for name, spec in specs.items():
        raw = candidate.get(name)
        if not isinstance(raw, dict):
            continue
        value = raw.get("value")
        unit = raw.get("unit")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        try:
            value = float(value)
        except (TypeError, ValueError, OverflowError):
            continue
        for i, number in enumerate(numbers):
            if i in consumed:
                continue
            if _close(number, value):
                consumed.add(i)
                continue
            canon = normalise_unit(unit if isinstance(unit, str) else "", spec["units"], aliases)
            if canon is not None:
                si = to_si(value, canon, spec["units"])
                for allowed_unit, factor in spec["units"].items():
                    if _close(number * factor, si):
                        consumed.add(i)
                        break
    return [number for i, number in enumerate(numbers) if i not in consumed]


def check_grounding(prompt: str, candidate: dict) -> list:
    if not isinstance(candidate, dict):
        return []
    numbers = prompt_numbers(prompt)
    if not numbers:
        numbers = []
    issues = []
    specs = C.field_specs()
    aliases = C.ext()["unit_aliases"]
    for name, spec in specs.items():
        raw = candidate.get(name)
        if not isinstance(raw, dict):
            continue
        value = raw.get("value")
        unit = raw.get("unit")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        try:
            value = float(value)
        except (TypeError, ValueError, OverflowError):
            continue
        grounded = any(_close(n, value) for n in numbers)
        if not grounded:
            from .validation.units import normalise_unit, to_si
            for allowed_unit in spec["units"]:
                canon = normalise_unit(unit if isinstance(unit, str) else "", spec["units"], aliases)
                if canon is None:
                    continue
                si = to_si(value, canon, spec["units"])
                if any(_close(n * spec["units"].get(allowed_unit, 1.0), si) for n in numbers):
                    grounded = True
                    break
        if not grounded:
            shown = f"{value:g}" if value.is_integer() else f"{value:g}"
            unit_shown = unit if isinstance(unit, str) else spec["canonical_unit"]
            found = ", ".join(f"{n:g}" for n in numbers) if numbers else "none"
            issues.append(_issue(
                "UNGROUNDED_VALUE",
                f"settings.{name}",
                f"settings.{name}: {shown} {unit_shown} is not stated in the request; confirm it or give a value.",
                f"Numbers found in the request: {found}.",
            ))
    return issues
