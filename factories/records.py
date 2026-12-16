from models.const import CAL_PER_HOUR
from models.data import (
    ActivityLogged,
    ActivityRecord,
    ActivityRequest,
    ActivityResponse,
    CaloriesLog,
    ErrorResponse,
    LogRequest,
    LogResponse,
    LogRow,
    MacrosQuery,
    MacrosResponse,
    PeriodRequest,
    RequestStatsResponse,
    TargetsResponse,
    UserProfileResponse,
    UserRecord,
    UserRequest,
    WeeklyGoalReached,
)
from models.enums import Period


def burned_calories(calories_per_60_min, minutes):
    return int(round(calories_per_60_min * minutes / 60))


def create_log_request(body):
    return LogRequest(type=body.get("type"), minutes=body.get("minutes"))


def create_activity_request(body):
    return ActivityRequest(
        name=body.get("name"),
        calories_per_60_min=body.get(CAL_PER_HOUR),
    )


def create_period_request(args):
    period = args.get("period")
    try:
        period = Period(period)
    except ValueError:
        pass
    return PeriodRequest(period=period)


def create_user_request(args):
    return UserRequest(
        age=args.get("age"),
        gender=args.get("gender"),
        weight_kg=args.get("weight_kg"),
        height_cm=args.get("height_cm"),
        goal=args.get("goal"),
    )


def create_log_row(activity_type, minutes, logged_at):
    return LogRow(type=activity_type, minutes=minutes, logged_at=logged_at)


def create_log_records(rows):
    return [
        LogRow(type=row["type"], minutes=row["minutes"], logged_at=row["logged_at"])
        for row in rows
    ]


def create_activity_record(name, calories_per_60_min):
    return ActivityRecord(name=name, calories_per_60_min=calories_per_60_min)


def create_activity_records(rows):
    return [
        ActivityRecord(name=row["name"], calories_per_60_min=row[CAL_PER_HOUR])
        for row in rows
    ]


def create_notice_records(rows):
    records = []
    for row in rows:
        if row.get("event") == "weekly_goal_reached":
            records.append(
                WeeklyGoalReached(
                    event=row["event"],
                    calories=row["calories"],
                    goal=row["goal"],
                    at=row["at"],
                )
            )
        else:
            records.append(
                ActivityLogged(
                    event=row["event"],
                    type=row["type"],
                    minutes=row["minutes"],
                    calories=row["calories"],
                    at=row["at"],
                )
            )
    return records


def create_user_records(user):
    return [
        UserRecord(
            age=user["age"],
            gender=user["gender"],
            weight_kg=user["weight_kg"],
            height_cm=user["height_cm"],
            goal=user["goal"],
        )
    ]


def create_activity_logged(entry, calories):
    return ActivityLogged(
        event="activity_logged",
        type=entry.type,
        minutes=entry.minutes,
        calories=calories,
        at=entry.logged_at,
    )


def create_weekly_goal_reached(calories, at):
    return WeeklyGoalReached(
        event="weekly_goal_reached", calories=calories, goal=500, at=at
    )


def create_log_response(entry, calories, weekly_calories):
    return LogResponse(
        type=entry.type,
        minutes=entry.minutes,
        calories=calories,
        logged_at=entry.logged_at,
        weekly_calories=weekly_calories,
        weekly_goal=500,
        goal_reached=weekly_calories >= 500,
    )


def create_activity_response(record):
    return ActivityResponse(
        name=record.name, calories_per_60_min=record.calories_per_60_min
    )


def create_calories_log(row, calories):
    return CaloriesLog(
        type=row.type,
        minutes=row.minutes,
        logged_at=row.logged_at,
        calories=calories,
    )


def create_user_profile_response(age, gender, weight_kg, height_cm, goal):
    return UserProfileResponse(
        age=age, gender=gender, weight_kg=weight_kg, height_cm=height_cm, goal=goal
    )


def create_targets_response(
    period, calories_burned, weekly_calories, activity_level, activity, payload
):
    return TargetsResponse(
        period=period,
        calories_burned=calories_burned,
        weekly_calories=weekly_calories,
        activity_level=activity_level,
        activity=activity,
        daily_targets=payload.get("daily_targets"),
        bmr=payload.get("bmr"),
        tdee=payload.get("tdee"),
    )


def create_request_stats_response(requests):
    return RequestStatsResponse(
        count=requests.count,
        last_path=requests.last_path,
        last_seconds=requests.last_seconds,
    )


def create_error(message):
    return ErrorResponse(error=message)


def create_macros_query(user, activity):
    return MacrosQuery(
        age=user.age,
        gender=user.gender,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        activity=activity,
        goal=user.goal,
    )


def create_macros_response(activity, daily_targets, bmr, tdee):
    return MacrosResponse(
        activity=activity,
        daily_targets=daily_targets,
        bmr=bmr,
        tdee=tdee,
    )
