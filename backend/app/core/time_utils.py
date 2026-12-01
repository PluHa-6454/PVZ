from __future__ import annotations

from datetime import date, datetime, time, timedelta, UTC
from zoneinfo import ZoneInfo

from app.core.config import settings


def local_tz() -> ZoneInfo:
    return ZoneInfo(settings.timezone)


def ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def client_ts_to_utc(value: datetime) -> datetime:
    """Наивное время от клиента трактуется как локальное время ПВЗ."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=local_tz())
    return value.astimezone(UTC)


def to_local(value: datetime) -> datetime:
    return ensure_aware_utc(value).astimezone(local_tz())


def local_day_start(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=local_tz()).astimezone(UTC)


def local_day_end_exclusive(day: date) -> datetime:
    return local_day_start(day + timedelta(days=1))


def date_range(start: date, end: date) -> list[date]:
    days: list[date] = []
    current = start
    while current <= end:
        days.append(current)
        current += timedelta(days=1)
    return days
