from dataclasses import asdict, dataclass, field
from typing import Any, List, Optional, Union

from models.enums import Period


@dataclass
class LogRequest:
    type: Optional[str] = None
    minutes: Any = None


@dataclass
class ActivityRequest:
    name: Optional[str] = None
    calories_per_60_min: Any = None


@dataclass
class PeriodRequest:
    period: Union[Period, str, None] = None


@dataclass
class UserRequest:
    age: Optional[str] = None
    gender: Optional[str] = None
    weight_kg: Optional[str] = None
    height_cm: Optional[str] = None
    goal: Optional[str] = None


@dataclass
class LogResponse:
    type: str
    minutes: float
    calories: int
    logged_at: str
    weekly_calories: int
    weekly_goal: int
    goal_reached: bool


@dataclass
class ActivityResponse:
    name: str
    calories_per_60_min: float


@dataclass
class CaloriesLog:
    type: str
    minutes: float
    logged_at: str
    calories: int


@dataclass
class CaloriesResponse:
    period: str = ""
    window_from: str = ""
    window_to: str = ""
    total_calories: int = 0
    count: int = 0
    logs: List[CaloriesLog] = field(default_factory=list)

    def to_dict(self):
        return {
            "period": self.period,
            "from": self.window_from,
            "to": self.window_to,
            "total_calories": self.total_calories,
            "count": self.count,
            "logs": [asdict(log) for log in self.logs],
        }


@dataclass
class UserProfileResponse:
    age: float
    gender: str
    weight_kg: float
    height_cm: float
    goal: str


@dataclass
class TargetsResponse:
    period: str
    calories_burned: int
    weekly_calories: int
    activity_level: str
    activity: str
    daily_targets: Any = None
    bmr: Any = None
    tdee: Any = None


@dataclass
class RequestStatsResponse:
    count: int
    last_path: Optional[str] = None
    last_seconds: Optional[float] = None


@dataclass
class ErrorResponse:
    error: str


@dataclass
class ActivityRecord:
    name: str
    calories_per_60_min: float


@dataclass
class LogRow:
    type: str
    minutes: float
    logged_at: str


@dataclass
class ActivityLogged:
    event: str
    type: str
    minutes: float
    calories: int
    at: str


@dataclass
class WeeklyGoalReached:
    event: str
    calories: int
    goal: int
    at: str


@dataclass
class UserRecord:
    age: float
    gender: str
    weight_kg: float
    height_cm: float
    goal: str


@dataclass
class MacrosQuery:
    age: float
    gender: str
    weight_kg: float
    height_cm: float
    activity: str
    goal: str


@dataclass
class MacrosResponse:
    activity: str
    daily_targets: Any
    bmr: Any
    tdee: Any
