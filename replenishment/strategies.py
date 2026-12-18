"""Methods for calculating the suggested quantity (Strategy pattern, FR-28).

Every method has the same calculate() method. The code that creates the
suggestion does not know which method is used; to change the method, it is
given a different strategy object.
"""
import math
from abc import ABC, abstractmethod


class ReplenishmentStrategy(ABC):
    """Common interface of all calculation methods."""

    @abstractmethod
    def calculate(self, min_level, available, avg_daily_issue, lead_time_days):
        """Returns the suggested order quantity."""


class LeadTimeStrategy(ReplenishmentStrategy):
    """Default method.

    suggested quantity = minimum level + (average daily issue × lead time) − available quantity
    """

    def calculate(self, min_level, available, avg_daily_issue, lead_time_days):
        quantity = min_level + avg_daily_issue * lead_time_days - available
        return max(0, math.ceil(quantity))


class FixedQuantityStrategy(ReplenishmentStrategy):
    """Suggests the same quantity every time."""

    def __init__(self, quantity):
        self.quantity = quantity

    def calculate(self, min_level, available, avg_daily_issue, lead_time_days):
        return self.quantity