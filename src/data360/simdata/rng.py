"""Seeded RNG helpers for deterministic generation."""

from __future__ import annotations

import hashlib
import random
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal


def make_rng(seed: int, *parts: str | int) -> random.Random:
    material = f"{seed}:" + ":".join(str(p) for p in parts)
    digest = hashlib.sha256(material.encode()).hexdigest()
    return random.Random(int(digest[:16], 16))


def pick[T](rng: random.Random, items: list[T] | tuple[T, ...]) -> T:
    return items[rng.randrange(len(items))]


def money(rng: random.Random, low: float, high: float, places: int = 2) -> Decimal:
    value = rng.uniform(low, high)
    quant = Decimal("1").scaleb(-places)
    return Decimal(str(round(value, places))).quantize(quant)


def maybe_null[T](rng: random.Random, value: T, rate: float = 0.04) -> T | None:
    if rng.random() < rate:
        return None
    return value


def drift_date_str(rng: random.Random, dt: datetime) -> str:
    """Inject timezone / date-format drift."""
    style = rng.randrange(4)
    if style == 0:
        return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    if style == 1:
        # Asia/Dubai = UTC+4
        local = dt + timedelta(hours=4)
        return local.strftime("%Y-%m-%dT%H:%M:%S+04:00")
    if style == 2:
        return dt.strftime("%d/%m/%Y %H:%M")
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def drift_currency(rng: random.Random, ccy: str) -> str:
    if ccy == "USD":
        return pick(rng, ("USD", "US$", "usd"))
    if ccy == "AED":
        return pick(rng, ("AED", "DH", "aed"))
    return ccy


def as_of_date() -> date:
    return date(2026, 12, 14)


def history_dates(days: int) -> list[date]:
    end = as_of_date()
    return [end - timedelta(days=i) for i in range(days - 1, -1, -1)]


def day_datetime(d: date, rng: random.Random) -> datetime:
    hour = rng.randint(6, 18)
    minute = rng.randint(0, 59)
    return datetime(d.year, d.month, d.day, hour, minute, tzinfo=UTC)
