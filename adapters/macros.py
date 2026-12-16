import json
import urllib.parse
import urllib.request
from dataclasses import asdict

from factories.records import create_macros_query, create_macros_response
from models.data import MacrosResponse, UserRecord
from models.enums import ActivityLevel

# The macros service's own activity vocabulary, translated from this
# app's lifestyle names. Only the adapter knows these words.
ACTIVITY_FOR_API = {
    ActivityLevel.NOT_ACTIVE: "sedentary",
    ActivityLevel.LITTLE_ACTIVITY: "lightly_active",
    ActivityLevel.MODERATE: "moderately_active",
    ActivityLevel.ACTIVE: "very_active",
    ActivityLevel.VERY_ACTIVE: "extra_active",
}

MACROS_URL = "https://calorieapiadmin.com/api/v1/public/calc/macros"


class MacrosAdapterError(Exception):
    """The macros service could not be reached or understood."""


class MacrosAdapter:
    """Adapter for the public macros HTTP API: the app asks for daily
    targets in its own words and gets a MacrosResponse back. The URL,
    the User-Agent and the API's activity names stay in here."""

    _instance = None

    def __new__(cls) -> "MacrosAdapter":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls) -> "MacrosAdapter":
        return cls()

    def get_targets(
        self,
        age: float,
        gender: str,
        weight_kg: float,
        height_cm: float,
        level: ActivityLevel,
        goal: str,
    ) -> MacrosResponse:
        user = UserRecord(
            age=age,
            gender=gender,
            weight_kg=weight_kg,
            height_cm=height_cm,
            goal=goal,
        )
        query = create_macros_query(user, ACTIVITY_FOR_API[level])
        url = MACROS_URL + "?" + urllib.parse.urlencode(asdict(query))
        print("calling", url)
        try:
            outgoing = urllib.request.Request(
                url, headers={"User-Agent": "calorie-lab/1.0"}
            )
            remote = urllib.request.urlopen(outgoing, timeout=10)
            payload = json.loads(remote.read().decode())
            remote.close()
            return create_macros_response(
                activity=ACTIVITY_FOR_API[level],
                daily_targets=payload["daily_targets"],
                bmr=payload["bmr"],
                tdee=payload["tdee"],
            )
        except Exception as err:
            print("macros api failed", err)
            raise MacrosAdapterError("could not load daily targets") from err
