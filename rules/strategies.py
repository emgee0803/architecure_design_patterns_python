from dataclasses import dataclass
from datetime import datetime, timedelta

from models.enums import Period


@dataclass
class PeriodWindow:
    period: Period
    start: datetime
    end: datetime


class DayPeriodStrategy:
    """Last 24 hours; the weekly figure is that total times 7."""

    def window(self, now):
        return PeriodWindow(Period.DAY, now - timedelta(days=1), now)

    def weekly(self, total):
        return total * 7


class WeekPeriodStrategy:
    """Last 7 days; the weekly figure is the total unchanged."""

    def window(self, now):
        return PeriodWindow(Period.WEEK, now - timedelta(days=7), now)

    def weekly(self, total):
        return total


class MonthPeriodStrategy:
    """Last 30 days; the weekly figure scales by 7/30."""

    def window(self, now):
        return PeriodWindow(Period.MONTH, now - timedelta(days=30), now)

    def weekly(self, total):
        return int(round(total * 7 / 30))
