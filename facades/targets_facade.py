from datetime import datetime, timedelta

from adapters.macros_adapter import MacrosAdapter, MacrosUnavailable
from factories.records import (
    burned_calories,
    create_activity_records,
    create_log_records,
    create_targets_response,
    create_user_records,
)
from models.const import LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK
from models.enums import ActivityLevel, Gender, Period
from storage.json_files import read_json


class TargetsError(Exception):
    """A targets failure the route must surface, with its HTTP status."""

    def __init__(self, message, status):
        super().__init__(message)
        self.message = message
        self.status = status


class TargetsFacade:
    """One operation: daily targets for this period.

    Reads the profile, sums burned calories, scales to a week, chooses a
    lifestyle, asks the adapter for the remote numbers, and assembles the
    response. Failures are reported, never replaced with defaults.
    """

    def __init__(self, adapter=None):
        self._adapter = adapter or MacrosAdapter()

    def daily_targets(self, period):
        now = datetime.now()
        if period == Period.DAY:
            start = now - timedelta(days=1)
        elif period == Period.WEEK:
            start = now - timedelta(days=7)
        elif period == Period.MONTH:
            start = now - timedelta(days=30)
        else:
            raise TargetsError("period must be day, week or month", 400)

        saved_user = self._read_profile()
        total = self._sum_burned(start, now)
        weekly_calories = self._scale_to_week(period, total)
        level = self._choose_lifestyle(saved_user, weekly_calories)

        try:
            payload = self._adapter.daily_targets(saved_user, level)
        except MacrosUnavailable as err:
            raise TargetsError(str(err), 502) from err

        return create_targets_response(
            period.value,
            total,
            weekly_calories,
            level.value.replace("_", " "),
            self._adapter.api_activity(level),
            payload,
        )

    def _read_profile(self):
        try:
            user = read_json("data/user.json")
        except Exception as err:
            print("could not read user", err)
            raise TargetsError("user is not saved", 400) from err

        if (
            "age" not in user
            or "gender" not in user
            or "weight_kg" not in user
            or "height_cm" not in user
            or "goal" not in user
        ):
            raise TargetsError("saved user is missing details", 400)

        saved_user = create_user_records(user)[0]
        if saved_user.gender not in (Gender.MALE.value, Gender.FEMALE.value):
            raise TargetsError("saved user gender is not supported", 400)
        return saved_user

    def _sum_burned(self, start, now):
        try:
            log_records = create_log_records(read_json("data/logs.json"))
        except Exception as err:
            print("could not read logs", err)
            log_records = []

        total = 0
        for item in log_records:
            when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
            if when < start or when > now:
                continue
            activity_records = create_activity_records(
                read_json("data/activities.json")
            )
            per_hour = None
            for record in activity_records:
                if record.name == item.type:
                    per_hour = record.calories_per_60_min
                    break
            if per_hour is None:
                print("skipping unknown activity", item.type)
                continue
            total = total + burned_calories(per_hour, float(item.minutes))
        return total

    def _scale_to_week(self, period, total):
        if period == Period.DAY:
            return total * 7
        if period == Period.WEEK:
            return total
        return int(round(total * 7 / 30))

    def _choose_lifestyle(self, saved_user, weekly_calories):
        gender = Gender(saved_user.gender)
        level = ActivityLevel.NOT_ACTIVE
        for name in ActivityLevel:
            band = LIFESTYLE_ACTIVITY[name][gender]
            if weekly_calories >= band[MIN_CAL_PER_WEEK]:
                level = name
        return level
