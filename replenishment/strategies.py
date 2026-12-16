"""Öneri miktarını hesaplayan yöntemler (Strategy deseni, FR-28).

Her yöntem aynı calculate() metoduna sahiptir. Öneriyi oluşturan kod hangi
yöntemin kullanıldığını bilmez; yöntemi değiştirmek için sadece başka bir
strateji nesnesi verilir.
"""
import math
from abc import ABC, abstractmethod


class ReplenishmentStrategy(ABC):
    """Tüm hesaplama yöntemlerinin ortak arayüzü."""

    @abstractmethod
    def calculate(self, min_level, available, avg_daily_issue, lead_time_days):
        """Önerilen sipariş miktarını döndürür."""


class LeadTimeStrategy(ReplenishmentStrategy):
    """Varsayılan yöntem.

    önerilen miktar = minimum seviye + (günlük ortalama çıkış × termin süresi) − kullanılabilir miktar
    """

    def calculate(self, min_level, available, avg_daily_issue, lead_time_days):
        quantity = min_level + avg_daily_issue * lead_time_days - available
        return max(0, math.ceil(quantity))


class FixedQuantityStrategy(ReplenishmentStrategy):
    """Her seferinde aynı miktarı önerir."""

    def __init__(self, quantity):
        self.quantity = quantity

    def calculate(self, min_level, available, avg_daily_issue, lead_time_days):
        return self.quantity
    