import json
import urllib.parse
import urllib.request
from dataclasses import asdict

from factories.records import create_macros_query
from models.enums import ActivityLevel

# The macros service's own activity vocabulary, translated from this app's
# lifestyle names. Only the adapter knows these words.
ACTIVITY_FOR_API = {
    ActivityLevel.NOT_ACTIVE: "sedentary",
    ActivityLevel.LITTLE_ACTIVITY: "lightly_active",
    ActivityLevel.MODERATE: "moderately_active",
    ActivityLevel.ACTIVE: "very_active",
    ActivityLevel.VERY_ACTIVE: "extra_active",
}

MACROS_URL = "https://calorieapiadmin.com/api/v1/public/calc/macros"


class MacrosUnavailable(Exception):
    """The macros service could not be reached or understood."""


class MacrosAdapter:
    """Speaks the public macros HTTP API so the app can ask for daily
    targets in its own words: a profile and a lifestyle name in,
    bmr, tdee and daily_targets out."""

    def api_activity(self, level):
        return ACTIVITY_FOR_API[level]

    def daily_targets(self, user, level):
        query = urllib.parse.urlencode(
            asdict(create_macros_query(user, self.api_activity(level)))
        )
        url = MACROS_URL + "?" + query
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
            raise MacrosUnavailable("could not load daily targets") from err
        return payload
