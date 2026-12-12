"""
Sayım kayıtlarına erişim arayüzü (Repository deseni).

Django modelleri hazır olunca bu arayüzü uygulayan bir sınıf yazılacak.
"""
from abc import ABC, abstractmethod


class CountRepository(ABC):

    @abstractmethod
    def create_session(self, **fields):
        """Yeni sayım oturumu oluşturur ve döndürür."""

    @abstractmethod
    def create_line(self, **fields):
        """Sayım oturumuna yeni bir ürün satırı ekler ve döndürür."""

    @abstractmethod
    def get_line(self, line_id):
        """Sayım satırını id ile getirir. Bulunamazsa None döndürür."""

    @abstractmethod
    def save_line(self, line):
        """Değişen sayım satırını kaydeder."""

    @abstractmethod
    def list_adjustments(self):
        """Düzeltme önerilmiş tüm satırları (Bekliyor, Onaylandı, Reddedildi) döndürür (FR-26)."""