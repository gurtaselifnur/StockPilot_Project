"""
Sayım testlerinde gerçek sınıfların yerine kullanılan sahte (fake) sınıflar.
"""
from types import SimpleNamespace

from counts.repositories import CountRepository
from counts.states import CountLineStatus
from counts.stock_gateway import AdjustmentStockGateway


class FakeAdjustmentStockGateway(AdjustmentStockGateway):

    def __init__(self):
        self._on_hand = {}      # ürün id -> eldeki miktar
        self.adjustments = []   # uygulanan düzeltmeler; testlerde kontrol için

    def set_on_hand(self, product_id, quantity):
        self._on_hand[product_id] = quantity

    def get_on_hand(self, product_id):
        return self._on_hand[product_id]

    def apply_adjustment(self, product_id, delta, reason, user):
        self._on_hand[product_id] += delta
        self.adjustments.append((product_id, delta, reason))


class FakeCountRepository(CountRepository):

    def __init__(self):
        self._sessions = {}
        self._lines = {}
        self._next_id = 1

    def _new_id(self):
        new_id = self._next_id
        self._next_id += 1
        return new_id

    def create_session(self, **fields):
        session = SimpleNamespace(id=self._new_id(), **fields)
        self._sessions[session.id] = session
        return session

    def create_line(self, **fields):
        line = SimpleNamespace(id=self._new_id(), **fields)
        self._lines[line.id] = line
        return line

    def get_line(self, line_id):
        return self._lines.get(line_id)

    def save_line(self, line):
        self._lines[line.id] = line

    def lines_of(self, session_id):
        """Yalnızca testler için: bir oturumun satırlarını döndürür."""
        return [line for line in self._lines.values() if line.session_id == session_id]

    def list_adjustments(self):
        return [
            line for line in self._lines.values()
            if line.status != CountLineStatus.COUNTING
        ]