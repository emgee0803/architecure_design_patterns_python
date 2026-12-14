import json
import urllib.parse
import urllib.request
from dataclasses import asdict
from datetime import datetime, timedelta

from flask import Flask, jsonify, request

from decorators.request_log import request_log
from factories.records import (
    burned_calories,
    create_activity_logged,
    create_activity_record,
    create_activity_records,
    create_activity_request,
    create_activity_response,
    create_calories_log,
    create_error,
    create_log_records,
    create_log_request,
    create_log_response,
    create_log_row,
    create_macros_query,
    create_notice_records,
    create_period_request,
    create_request_stats_response,
    create_targets_response,
    create_user_profile_response,
    create_user_records,
    create_user_request,
    create_weekly_goal_reached,
)
from models.const import ACTIVITY_FOR_API, LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK
from models.enums import ActivityLevel, Gender, Period
from singleton.requests import Requests

app = Flask(__name__)


def _read_json(path):
    file = open(path, "r")
    rows = json.loads(file.read())
    file.close()
    return rows


def _write_json(path, rows):
    out = open(path, "w")
    out.write(json.dumps(rows, indent=2))
    out.close()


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

    activity_records = create_activity_records(_read_json("data/activities.json"))
    per_hour = _per_hour(activity_records, incoming.type)
    if per_hour is None:
        return jsonify(asdict(create_error("unknown activity"))), 400

    calories = burned_calories(per_hour, minutes)

    try:
        log_records = create_log_records(_read_json("data/logs.json"))
    except Exception as err:
        print("could not read logs", err)
        log_records = []

    entry = create_log_row(
        incoming.type, minutes, datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    )
    log_records.append(entry)
    _write_json("data/logs.json", [asdict(row) for row in log_records])
    print("saved", asdict(entry), "burned", calories)

    week_start = datetime.now() - timedelta(days=7)
    week_total = 0
    for item in log_records:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < week_start or when > datetime.now():
            continue
        catalog = create_activity_records(_read_json("data/activities.json"))
        item_per_hour = _per_hour(catalog, item.type)
        if item_per_hour is None:
            continue
        week_total = week_total + burned_calories(item_per_hour, float(item.minutes))

    try:
        notice_records = create_notice_records(_read_json("data/notices.json"))
    except Exception as err:
        print("could not read notices", err)
        notice_records = []

    notice_records.append(create_activity_logged(entry, calories))
    if week_total >= 500:
        notice_records.append(create_weekly_goal_reached(week_total, entry.logged_at))
        print("weekly goal reached", week_total)

    _write_json("data/notices.json", [asdict(row) for row in notice_records])

    return jsonify(asdict(create_log_response(entry, calories, week_total))), 201


@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    print("undo last log")
    try:
        log_records = create_log_records(_read_json("data/logs.json"))
    except Exception as err:
        print("could not read logs", err)
        log_records = []

    if len(log_records) == 0:
        return jsonify(asdict(create_error("nothing to undo"))), 400

    removed = log_records.pop()
    _write_json("data/logs.json", [asdict(row) for row in log_records])
    print("undid", asdict(removed))
    return jsonify(asdict(removed)), 200


@app.route("/notices", methods=["GET"])
@request_log
def list_notices():
    print("got a notices request")
    try:
        notice_records = create_notice_records(_read_json("data/notices.json"))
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
    activity_records = create_activity_records(_read_json("data/activities.json"))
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

    activity_records = create_activity_records(_read_json("data/activities.json"))
    for record in activity_records:
        if record.name == name:
            return jsonify(asdict(create_error("activity already exists"))), 400

    entry = create_activity_record(name, calories_per_60_min)
    activity_records.append(entry)
    _write_json("data/activities.json", [asdict(row) for row in activity_records])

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
        log_records = create_log_records(_read_json("data/logs.json"))
    except Exception as err:
        print("could not read logs", err)
        log_records = []

    total = 0
    matched = []
    for item in log_records:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue

        activity_records = create_activity_records(_read_json("data/activities.json"))
        per_hour = _per_hour(activity_records, item.type)
        if per_hour is None:
            print("skipping unknown activity", item.type)
            continue

        burned = burned_calories(per_hour, float(item.minutes))
        total = total + burned
        matched.append(create_calories_log(item, burned))

    return jsonify(
        {
            "period": incoming.period.value,
            "from": start.strftime("%Y-%m-%dT%H:%M:%S"),
            "to": now.strftime("%Y-%m-%dT%H:%M:%S"),
            "total_calories": total,
            "count": len(matched),
            "logs": [asdict(log) for log in matched],
        }
    )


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
    _write_json("data/user.json", asdict(saved))

    print("saved user", asdict(saved))
    return jsonify(asdict(saved)), 200


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    return _daily_targets()


def _daily_targets():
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

    try:
        user = _read_json("data/user.json")
    except Exception as err:
        print("could not read user", err)
        return jsonify(asdict(create_error("user is not saved"))), 400

    if (
        "age" not in user
        or "gender" not in user
        or "weight_kg" not in user
        or "height_cm" not in user
        or "goal" not in user
    ):
        return jsonify(asdict(create_error("saved user is missing details"))), 400

    user_records = create_user_records(user)
    saved_user = user_records[0]

    if saved_user.gender not in (Gender.MALE.value, Gender.FEMALE.value):
        return jsonify(asdict(create_error("saved user gender is not supported"))), 400
    gender = Gender(saved_user.gender)

    try:
        log_records = create_log_records(_read_json("data/logs.json"))
    except Exception as err:
        print("could not read logs", err)
        log_records = []

    total = 0
    for item in log_records:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue

        activity_records = create_activity_records(_read_json("data/activities.json"))
        per_hour = _per_hour(activity_records, item.type)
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

    api_activity = ACTIVITY_FOR_API[level]
    macros_query = create_macros_query(saved_user, api_activity)
    query = urllib.parse.urlencode(asdict(macros_query))
    url = "https://calorieapiadmin.com/api/v1/public/calc/macros?" + query
    print("calling", url)

    try:
        outgoing = urllib.request.Request(
            url, headers={"User-Agent": "calorie-lab/1.0"}
        )
        remote = urllib.request.urlopen(outgoing, timeout=10)
        payload = json.loads(remote.read().decode())
        remote.close()
    except Exception as err:
        print("macros api failed", err)
        return jsonify(asdict(create_error("could not load daily targets"))), 502

    response = create_targets_response(
        incoming.period.value,
        total,
        weekly_calories,
        level.value.replace("_", " "),
        api_activity,
        payload,
    )
    return jsonify(asdict(response))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
