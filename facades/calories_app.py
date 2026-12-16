from typing import Dict, List, Optional, Union

from adapters.database import DatabaseAdapter, NoticeRecord
from adapters.macros import MacrosAdapter
from models.data import ActivityRecord, LogRow, MacrosResponse, UserRecord
from models.enums import ActivityLevel


class CaloriesAppFacade:
    """One door to the subsystem: the JSON database adapter and the
    macros adapter behind a single simple interface.

    The facade only delegates. It makes no decisions: summing burned
    calories, scaling to a week and choosing a lifestyle are business
    logic and stay in the handlers for now.
    """

    _instance = None

    def __new__(cls) -> "CaloriesAppFacade":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._macros_adapter = MacrosAdapter.get_instance()
            cls._instance._database_adapter = DatabaseAdapter.get_instance()
        return cls._instance

    @classmethod
    def get_instance(cls) -> "CaloriesAppFacade":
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
        return self._macros_adapter.get_targets(
            age=age,
            gender=gender,
            weight_kg=weight_kg,
            height_cm=height_cm,
            level=level,
            goal=goal,
        )

    def get_activities(self) -> List[ActivityRecord]:
        return self._database_adapter.get_activities()

    def update_activities(
        self, activities: List[Union[Dict[str, object], ActivityRecord]]
    ) -> None:
        self._database_adapter.save_activities(activities)

    def get_logs(self) -> List[LogRow]:
        return self._database_adapter.get_logs()

    def update_logs(self, logs: List[Union[Dict[str, object], LogRow]]) -> None:
        self._database_adapter.save_logs(logs)

    def get_notices(self) -> List[NoticeRecord]:
        return self._database_adapter.get_notices()

    def update_notices(
        self, notices: List[Union[Dict[str, object], NoticeRecord]]
    ) -> None:
        self._database_adapter.save_notices(notices)

    def get_user(self) -> Optional[UserRecord]:
        return self._database_adapter.get_user()

    def update_user(self, user: Union[UserRecord, Dict[str, object]]) -> None:
        self._database_adapter.save_user(user)
