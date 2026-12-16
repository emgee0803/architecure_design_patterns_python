from datetime import datetime

from factories.records import (
    burned_calories,
    create_activity_logged,
    create_calories_log,
    create_weekly_goal_reached,
)
from models.const import LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK
from models.enums import ActivityLevel, Gender, Period
from rules.commands import LogSessionCommand, UndoLogCommand
from rules.strategies import (
    DayPeriodStrategy,
    MonthPeriodStrategy,
    WeekPeriodStrategy,
)


class BusinessRulesService:
    """The business rules, in one shared service.

    It selects a period strategy, sums the lists it is given, scales a
    total to a week and chooses a lifestyle. It does not open files,
    call the facade, or choose an HTTP status: routes load and save
    through the facade and build the response.
    """

    def __init__(self):
        self._period_strategies = {
            Period.DAY: DayPeriodStrategy(),
            Period.WEEK: WeekPeriodStrategy(),
            Period.MONTH: MonthPeriodStrategy(),
        }

    def resolve_period_window(self, period, now=None):
        # Period is a str enum, so the string "week" also matches.
        strategy = self._period_strategies.get(period)
        if strategy is None:
            return None
        moment = datetime.now() if now is None else now
        return strategy.window(moment)

    def scale_weekly_calories(self, period, total):
        return self._period_strategies[period].weekly(total)

    def sum_burned_calories(self, activities, logs, start, end, announce_unknown=False):
        total = 0
        matched = []
        for item in logs:
            when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
            if when < start or when > end:
                continue
            per_hour = self._per_hour(activities, item.type)
            if per_hour is None:
                if announce_unknown:
                    print("skipping unknown activity", item.type)
                continue
            burned = burned_calories(per_hour, float(item.minutes))
            total = total + burned
            matched.append(create_calories_log(item, burned))
        return total, matched

    def choose_lifestyle(self, weekly_calories, gender):
        gender = Gender(gender)
        level = ActivityLevel.NOT_ACTIVE
        for name in ActivityLevel:
            band = LIFESTYLE_ACTIVITY[name][gender]
            if weekly_calories >= band[MIN_CAL_PER_WEEK]:
                level = name
        return level

    def _per_hour(self, activities, name):
        for record in activities:
            if record.name == name:
                return record.calories_per_60_min
        return None

    def calculate_calories(self, activities, activity_type, minutes):
        per_hour = self._per_hour(activities, activity_type)
        if per_hour is None:
            return None
        return burned_calories(per_hour, minutes)

    def build_notices(self, entry, calories, week_total):
        # A threshold checked once per log, not the State pattern:
        # nothing keeps a state between requests, and undo does not
        # reverse the notices.
        notices = [create_activity_logged(entry, calories)]
        if week_total >= 500:
            print("weekly goal reached", week_total)
            notices.append(create_weekly_goal_reached(week_total, entry.logged_at))
        return notices

    def log_session(self, activities, logs, notices, activity_type, minutes):
        command = LogSessionCommand(self, activity_type, minutes)
        return command.execute(activities, logs, notices)

    def undo_last(self, logs):
        return UndoLogCommand().execute(logs)
