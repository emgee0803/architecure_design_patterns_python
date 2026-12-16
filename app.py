from dataclasses import asdict
from datetime import datetime, timedelta

from flask import Flask, jsonify, request

from adapters.macros import MacrosAdapterError
from builders.calories_response import CaloriesResponseBuilder
from decorators.request_log import request_log
from facades.data_target import DataTargetFacade
from factories.records import (
    burned_calories,
    create_activity_logged,
    create_activity_record,
    create_activity_request,
    create_activity_response,
    create_calories_log,
    create_error,
    create_log_request,
    create_log_response,
    create_log_row,
    create_period_request,
    create_request_stats_response,
    create_targets_response,
    create_user_profile_response,
    create_user_request,
    create_weekly_goal_reached,
)
from models.const import LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK
from models.enums import ActivityLevel, Gender, Period
from singleton.requests import Requests

app = Flask(__name__)


def _per_hour(activity_records, name):
    for record in activity_records:
        if record.name == name:
            return record.calories_per_60_min
    return None


@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    return _log_activity()


def _log_activity():
    print("got a log request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(asdict(create_error("body must be a json object"))), 400

    incoming = create_log_request(body)
    if incoming.type is None or incoming.minutes is None:
        return jsonify(asdict(create_error("type and minutes are required"))), 400

    try:
        minutes = float(incoming.minutes)
    except (TypeError, ValueError):
        return jsonify(asdict(create_error("minutes must be a number"))), 400

    if minutes <= 0:
        return jsonify(asdict(create_error("minutes must be greater than 0"))), 400

    if minutes == int(minutes):
        minutes = int(minutes)

    activity_records = DataTargetFacade.get_instance().get_activities()
    per_hour = _per_hour(activity_records, incoming.type)
    if per_hour is None:
        return jsonify(asdict(create_error("unknown activity"))), 400

    calories = burned_calories(per_hour, minutes)

    try:
        log_records = DataTargetFacade.get_instance().get_logs()
    except Exception as err:
        print("could not read logs", err)
        log_records = []

    entry = create_log_row(
        incoming.type, minutes, datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    )
    log_records.append(entry)
    DataTargetFacade.get_instance().save_logs([asdict(row) for row in log_records])
    print("saved", asdict(entry), "burned", calories)

    week_start = datetime.now() - timedelta(days=7)
    week_total = 0
    for item in log_records:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < week_start or when > datetime.now():
            continue
        catalog = DataTargetFacade.get_instance().get_activities()
        item_per_hour = _per_hour(catalog, item.type)
        if item_per_hour is None:
            continue
        week_total = week_total + burned_calories(item_per_hour, float(item.minutes))

    try:
        notice_records = DataTargetFacade.get_instance().get_notices()
    except Exception as err:
        print("could not read notices", err)
        notice_records = []

    notice_records.append(create_activity_logged(entry, calories))
    if week_total >= 500:
        notice_records.append(create_weekly_goal_reached(week_total, entry.logged_at))
        print("weekly goal reached", week_total)

    DataTargetFacade.get_instance().save_notices(
        [asdict(row) for row in notice_records]
    )

    return jsonify(asdict(create_log_response(entry, calories, week_total))), 201


@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    print("undo last log")
    try:
        log_records = DataTargetFacade.get_instance().get_logs()
    except Exception as err:
        print("could not read logs", err)
        log_records = []

    if len(log_records) == 0:
        return jsonify(asdict(create_error("nothing to undo"))), 400

    removed = log_records.pop()
    DataTargetFacade.get_instance().save_logs([asdict(row) for row in log_records])
    print("undid", asdict(removed))
    return jsonify(asdict(removed)), 200


@app.route("/notices", methods=["GET"])
@request_log
def list_notices():
    print("got a notices request")
    try:
        notice_records = DataTargetFacade.get_instance().get_notices()
    except Exception as err:
        print("could not read notices", err)
        notice_records = []
    return jsonify([asdict(row) for row in notice_records])


@app.route("/stats", methods=["GET"])
@request_log
def stats():
    print("got a stats request")
    response = create_request_stats_response(Requests.get_instance())
    return jsonify(asdict(response))


@app.route("/activities", methods=["GET"])
@request_log
def list_activities():
    print("got an activities list request")
    activity_records = DataTargetFacade.get_instance().get_activities()
    return jsonify(
        [asdict(create_activity_response(record)) for record in activity_records]
    )


@app.route("/activities", methods=["POST"])
@request_log
def add_activity():
    return _add_activity()


def _add_activity():
    print("got an add activity request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(asdict(create_error("body must be a json object"))), 400

    incoming = create_activity_request(body)
    if incoming.name is None or incoming.calories_per_60_min is None:
        return (
            jsonify(asdict(create_error("name and calories_per_60_min are required"))),
            400,
        )

    if not isinstance(incoming.name, str) or incoming.name.strip() == "":
        return jsonify(asdict(create_error("name must be a non-empty string"))), 400

    name = incoming.name.strip()

    try:
        calories_per_60_min = float(incoming.calories_per_60_min)
    except (TypeError, ValueError):
        return jsonify(
            asdict(create_error("calories_per_60_min must be a number"))
        ), 400

    if calories_per_60_min <= 0:
        return (
            jsonify(asdict(create_error("calories_per_60_min must be greater than 0"))),
            400,
        )

    if calories_per_60_min == int(calories_per_60_min):
        calories_per_60_min = int(calories_per_60_min)

    activity_records = DataTargetFacade.get_instance().get_activities()
    for record in activity_records:
        if record.name == name:
            return jsonify(asdict(create_error("activity already exists"))), 400

    entry = create_activity_record(name, calories_per_60_min)
    activity_records.append(entry)
    DataTargetFacade.get_instance().save_activities(
        [asdict(row) for row in activity_records]
    )

    print("saved activity", asdict(entry))
    return jsonify(asdict(create_activity_response(entry))), 201


@app.route("/calories", methods=["GET"])
@request_log
def calories():
    return _calories()


def _calories():
    print("got a calories request", request.args)
    incoming = create_period_request(request.args)
    now = datetime.now()

    if incoming.period == Period.DAY:
        start = now - timedelta(days=1)
    elif incoming.period == Period.WEEK:
        start = now - timedelta(days=7)
    elif incoming.period == Period.MONTH:
        start = now - timedelta(days=30)
    else:
        return jsonify(asdict(create_error("period must be day, week or month"))), 400

    try:
        log_records = DataTargetFacade.get_instance().get_logs()
    except Exception as err:
        print("could not read logs", err)
        log_records = []

    total = 0
    matched = []
    for item in log_records:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue

        activity_records = DataTargetFacade.get_instance().get_activities()
        per_hour = _per_hour(activity_records, item.type)
        if per_hour is None:
            print("skipping unknown activity", item.type)
            continue

        burned = burned_calories(per_hour, float(item.minutes))
        total = total + burned
        matched.append(create_calories_log(item, burned))

    builder = CaloriesResponseBuilder()
    builder.set_window(incoming.period, start, now)
    builder.add_totals(total, len(matched))
    builder.add_logs(matched)
    return jsonify(builder.get_result().to_dict())


@app.route("/user", methods=["POST"])
@request_log
def save_user():
    return _save_user()


def _save_user():
    print("got a save user request", request.args)
    incoming = create_user_request(request.args)

    if (
        incoming.age is None
        or incoming.gender is None
        or incoming.weight_kg is None
        or incoming.height_cm is None
        or incoming.goal is None
    ):
        return (
            jsonify(
                asdict(
                    create_error(
                        "age, gender, weight_kg, height_cm and goal are required"
                    )
                )
            ),
            400,
        )

    try:
        age = float(incoming.age)
        weight_kg = float(incoming.weight_kg)
        height_cm = float(incoming.height_cm)
    except (TypeError, ValueError):
        return (
            jsonify(
                asdict(create_error("age, weight_kg and height_cm must be numbers"))
            ),
            400,
        )

    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return (
            jsonify(
                asdict(
                    create_error("age, weight_kg and height_cm must be greater than 0")
                )
            ),
            400,
        )

    if age == int(age):
        age = int(age)
    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)
    if height_cm == int(height_cm):
        height_cm = int(height_cm)

    gender = incoming.gender.strip().lower()
    if gender not in (Gender.MALE.value, Gender.FEMALE.value):
        return jsonify(asdict(create_error("gender must be male or female"))), 400

    goal = incoming.goal.strip().lower()
    if goal not in ("lose", "maintain", "gain"):
        return jsonify(asdict(create_error("goal must be lose, maintain or gain"))), 400

    saved = create_user_profile_response(age, gender, weight_kg, height_cm, goal)
    DataTargetFacade.get_instance().save_user(asdict(saved))

    print("saved user", asdict(saved))
    return jsonify(asdict(saved)), 200


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    return _daily_targets()


def _daily_targets():
    # Business logic stays in the handler for now: the facade only
    # delegates to the database and macros adapters.
    print("got a targets request", request.args)
    incoming = create_period_request(request.args)
    now = datetime.now()

    if incoming.period == Period.DAY:
        start = now - timedelta(days=1)
    elif incoming.period == Period.WEEK:
        start = now - timedelta(days=7)
    elif incoming.period == Period.MONTH:
        start = now - timedelta(days=30)
    else:
        return jsonify(asdict(create_error("period must be day, week or month"))), 400

    data = DataTargetFacade.get_instance()
    try:
        saved_user = data.get_user()
    except Exception as err:
        print("could not read user", err)
        saved_user = None
    if saved_user is None:
        return jsonify(asdict(create_error("user is not saved"))), 400

    required = (
        saved_user.age,
        saved_user.gender,
        saved_user.weight_kg,
        saved_user.height_cm,
        saved_user.goal,
    )
    if any(value is None for value in required):
        return jsonify(asdict(create_error("saved user is missing details"))), 400

    if saved_user.gender not in (Gender.MALE.value, Gender.FEMALE.value):
        return (
            jsonify(asdict(create_error("saved user gender is not supported"))),
            400,
        )
    gender = Gender(saved_user.gender)

    try:
        log_records = data.get_logs()
    except Exception as err:
        print("could not read logs", err)
        log_records = []

    total = 0
    for item in log_records:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue
        per_hour = _per_hour(data.get_activities(), item.type)
        if per_hour is None:
            print("skipping unknown activity", item.type)
            continue
        total = total + burned_calories(per_hour, float(item.minutes))

    if incoming.period == Period.DAY:
        weekly_calories = total * 7
    elif incoming.period == Period.WEEK:
        weekly_calories = total
    else:
        weekly_calories = int(round(total * 7 / 30))

    level = ActivityLevel.NOT_ACTIVE
    for name in ActivityLevel:
        band = LIFESTYLE_ACTIVITY[name][gender]
        if weekly_calories >= band[MIN_CAL_PER_WEEK]:
            level = name

    try:
        payload = data.get_targets(
            saved_user.age,
            gender.value,
            saved_user.weight_kg,
            saved_user.height_cm,
            level,
            saved_user.goal,
        )
    except MacrosAdapterError:
        return jsonify(asdict(create_error("could not load daily targets"))), 502

    response = create_targets_response(
        incoming.period.value,
        total,
        weekly_calories,
        level.value.replace("_", " "),
        payload.activity,
        asdict(payload),
    )
    return jsonify(asdict(response))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
