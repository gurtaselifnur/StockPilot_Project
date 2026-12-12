"""
Rezervasyon kayıtlarına erişim arayüzü (Repository deseni).

Servis katmanı veritabanını doğrudan tanımaz; bu arayüz üzerinden çalışır.
Django modeli hazır olunca bu arayüzü uygulayan bir sınıf yazılacak.
"""
from abc import ABC, abstractmethod


class ReservationRepository(ABC):

    @abstractmethod
    def create(self, **fields):
        """Yeni rezervasyon kaydı oluşturur ve döndürür."""

    @abstractmethod
    def get(self, reservation_id):
        """Rezervasyonu id ile getirir. Bulunamazsa None döndürür."""

    @abstractmethod
    def save(self, reservation):
        """Değişen rezervasyonu kaydeder."""

    @abstractmethod
    def list_active_for_product(self, product_id):
        """Bir ürünün stoğunu tutan aktif rezervasyonları döndürür (FR-21)."""