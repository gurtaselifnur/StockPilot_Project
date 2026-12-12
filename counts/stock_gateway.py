"""
Sayım modülünün stok modülünden beklediği işlemler.

Rezervasyon modülünün arayüzünden ayrı tutulmuştur: her modül yalnızca
kendi ihtiyaç duyduğu metotları görür (Interface Segregation prensibi).
"""
from abc import ABC, abstractmethod


class AdjustmentStockGateway(ABC):

    @abstractmethod
    def get_on_hand(self, product_id: int) -> int:
        """Ürünün sistemde kayıtlı eldeki miktarını döndürür."""

    @abstractmethod
    def apply_adjustment(self, product_id: int, delta: int, reason: str, user) -> None:
        """Onaylanan düzeltmeyi stoğa uygular.

        delta: eklenecek (+) veya düşülecek (-) miktar. Bakiye sabit bir sayıya
        eşitlenmez; böylece sayım ile onay arasında yapılan satışlar kaybolmaz.
        """