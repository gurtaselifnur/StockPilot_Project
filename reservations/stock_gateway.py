"""
Rezervasyon modülünün stok modülünden beklediği işlemler.

Pelin'in StockService'i hazır olunca bu arayüzü uygulayan bir sınıf yazılacak.
O zamana kadar testlerde sahte (fake) bir uygulama kullanılır.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class StockBalance:
    """Bir ürünün stok durumu."""

    on_hand: int   # Eldeki stok: fiziksel olarak işletmede bulunan miktar
    reserved: int  # Ayrılmış stok: müşteriye ayrılmış, henüz teslim edilmemiş miktar

    @property
    def available(self) -> int:
        """Kullanılabilir stok = eldeki - ayrılmış (gereksinim dokümanı, Tanımlar)."""
        return self.on_hand - self.reserved


class InsufficientStockError(Exception):
    """Kullanılabilir miktar istenen işlem için yetmediğinde fırlatılır."""


class ReservationStockGateway(ABC):
    """Rezervasyon modülünün stok servisinden beklediği işlemler."""

    @abstractmethod
    def get_balance(self, product_id: int) -> StockBalance:
        """Ürünün eldeki ve ayrılmış miktarını döndürür."""

    @abstractmethod
    def reserve(self, product_id: int, quantity: int, user) -> None:
        """Ayrılmış miktarı artırır. Kullanılabilir miktar yetmezse InsufficientStockError fırlatır."""

    @abstractmethod
    def release(self, product_id: int, quantity: int, user) -> None:
        """Rezervasyon iptal edilince ayrılmış miktarı azaltır."""

    @abstractmethod
    def deliver(self, product_id: int, quantity: int, user) -> None:
        """Teslimde ayrılmış ve eldeki miktarı birlikte düşürür, toptan satış çıkışı kaydeder."""