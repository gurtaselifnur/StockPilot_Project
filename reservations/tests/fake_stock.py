from reservations.stock_port import StockServicePort


class FakeStockError(Exception):
    pass


class FakeBalance:
    def __init__(self):
        self.on_hand = 0
        self.reserved = 0

    def available(self):
        return self.on_hand - self.reserved


class FakeStockService(StockServicePort):
    """Used in tests instead of Pelin's StockService.

    It has the same method names as the real service (get_balance, change_reserved, run)
    but does not write to the database; balances are kept in a dictionary.
    """

    def __init__(self):
        self.balances = {}   # product id -> FakeBalance
        self.movements = []  # movements made; checked in the tests

    def set_stock(self, product, on_hand):
        self.get_balance(product).on_hand = on_hand

    def get_balance(self, product):
        if product.id not in self.balances:
            self.balances[product.id] = FakeBalance()
        return self.balances[product.id]

    def change_reserved(self, product, amount, user=None):
        balance = self.get_balance(product)
        new_reserved = balance.reserved + amount
        if new_reserved < 0 or new_reserved > balance.on_hand:
            raise FakeStockError("Not enough available stock.")
        balance.reserved = new_reserved

    def run(self, movement_type, **data):
        balance = self.get_balance(data["product"])
        if movement_type == "issue":
            if data["quantity"] > balance.available():
                raise FakeStockError("Not enough available stock.")
            balance.on_hand -= data["quantity"]
        elif movement_type == "adjustment":
            if balance.on_hand + data["difference"] < balance.reserved:
                raise FakeStockError("Not enough stock.")
            balance.on_hand += data["difference"]
        self.movements.append(movement_type)
