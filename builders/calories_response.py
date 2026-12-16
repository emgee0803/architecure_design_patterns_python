from models.data import CaloriesResponse


class CaloriesResponseBuilder:
    def __init__(self):
        self._response = CaloriesResponse()

    def set_window(self, period, start, end):
        self._response.period = period.value
        self._response.window_from = start.strftime("%Y-%m-%dT%H:%M:%S")
        self._response.window_to = end.strftime("%Y-%m-%dT%H:%M:%S")
        return self

    def add_totals(self, total_calories, count):
        self._response.total_calories = total_calories
        self._response.count = count
        return self

    def add_logs(self, logs):
        self._response.logs = list(logs)
        return self

    def get_result(self):
        return self._response
