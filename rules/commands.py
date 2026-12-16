from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from factories.records import create_log_row
from models.data import LogRow
from models.enums import Period


@dataclass
class LoggedSession:
    entry: LogRow
    calories: int
    weekly_calories: int
    logs: list
    notices: list


@dataclass
class UndoneLog:
    removed: LogRow
    logs: list


class LogSessionCommand:
    """Append this log row and build the notices.

    The command changes the lists it was given and returns them. It
    does not call the facade: the route writes the returned lists.
    """

    def __init__(self, service, activity_type, minutes, now=None):
        self._service = service
        self.activity_type = activity_type
        self.minutes = minutes
        self._now = now
        self.entry: Optional[LogRow] = None

    def execute(self, activities, logs, notices) -> Optional[LoggedSession]:
        calories = self._service.calculate_calories(
            activities, self.activity_type, self.minutes
        )
        if calories is None:
            return None

        now = datetime.now() if self._now is None else self._now
        self.entry = create_log_row(
            self.activity_type, self.minutes, now.strftime("%Y-%m-%dT%H:%M:%S")
        )
        logs.append(self.entry)

        window = self._service.resolve_period_window(Period.WEEK, now)
        week_total, _matched = self._service.sum_burned_calories(
            activities, logs, window.start, window.end, announce_unknown=False
        )
        notices.extend(self._service.build_notices(self.entry, calories, week_total))
        return LoggedSession(self.entry, calories, week_total, logs, notices)


class UndoLogCommand:
    """Remove the last log row. Notices are left where they are."""

    def __init__(self):
        self.removed: Optional[LogRow] = None

    def execute(self, logs) -> Optional[UndoneLog]:
        if len(logs) == 0:
            return None
        self.removed = logs.pop()
        return UndoneLog(self.removed, logs)
