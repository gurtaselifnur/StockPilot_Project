from .exceptions import NotEnoughStockError, StockError
from .models import StockMovement

class Movement:
    """Base class for all movement types."""

    movement_type = ""  # each subclass sets its own type ("receipt", "issue"...)

    def __init__(self, product, quantity, user=None, note=""):
        self.product = product
        self.quantity = quantity
        self.user = user
        self.note = note

    def validate(self, balance):
        # Common check: quantity must be positive
        if self.quantity <= 0:
            raise StockError("Quantity must be greater than zero.")

    def change(self):
        """Effect on the on-hand quantity: incoming +, outgoing -"""
        return 0

    def create_record(self):
        # Prepares the record to be written to the database (does not save it yet)
        return StockMovement(
            movement_type=self.movement_type,
            product=self.product,
            quantity=self.change(),
            user=self.user,
            note=self.note,
        )

    def after_save(self):
        # Subclasses fill this in if extra work is needed after saving (e.g. transfer)
        pass


class ReceiptMovement(Movement):
    """Goods receipt (FR-12)"""

    movement_type = "receipt"

    def __init__(self, product, quantity, receipt_no, receipt_quantity, user=None, note=""):
        super().__init__(product, quantity, user, note)  # the base class stores the common fields
        self.receipt_no = receipt_no
        self.receipt_quantity = receipt_quantity

    def validate(self, balance):
        super().validate(balance)  # run the base class check first
        if not self.receipt_no:
            raise StockError("Receipt number is required.")
        # If the delivery note and the counted quantity differ, a note is required
        if self.receipt_quantity != self.quantity and not self.note:
            raise StockError("Delivery note quantity and counted quantity differ. Please add a note.")

    def change(self):
        return self.quantity  # the counted quantity is added to stock

    def create_record(self):
        record = super().create_record()  # common fields are already filled
        record.receipt_no = self.receipt_no
        record.receipt_quantity = self.receipt_quantity
        record.supplier = self.product.default_supplier
        return record


class IssueMovement(Movement):
    """Issue (FR-13, FR-16)"""

    movement_type = "issue"

    def __init__(self, product, quantity, issue_type, user=None, note=""):
        super().__init__(product, quantity, user, note)
        self.issue_type = issue_type

    def validate(self, balance):
        super().validate(balance)
        if self.issue_type not in ["wholesale", "retail", "sample", "damage", "return"]:
            raise StockError("Please select a valid issue type.")
        # Reserved stock cannot be sold; issues come only from the available quantity
        if self.quantity > balance.available():
            raise NotEnoughStockError("Not enough available stock.")

    def change(self):
        return -self.quantity  # removed from stock

    def create_record(self):
        record = super().create_record()
        record.issue_type = self.issue_type
        return record


class TransferMovement(Movement):
    """Transfer (FR-14): moves the product to another location; quantity does not change."""

    movement_type = "transfer"

    def __init__(self, product, to_location, user=None, note=""):
        super().__init__(product, 0, user, note)  # quantity is 0 because stock does not change
        self.from_location = product.location
        self.to_location = to_location

    def validate(self, balance):
        # super() is not called: quantity is 0, so the "positive quantity" check does not apply
        if self.to_location == self.from_location:
            raise StockError("The product is already in this location.")

    def create_record(self):
        record = super().create_record()
        record.from_location = self.from_location
        record.to_location = self.to_location
        return record

    def after_save(self):
        # After the record is written, update the product's location
        self.product.location = self.to_location
        self.product.save()


class AdjustmentMovement(Movement):
    """Stock count adjustment. quantity = difference (+ or -)"""

    movement_type = "adjustment"

    def __init__(self, product, difference, reason, user=None):
        super().__init__(product, difference, user, "Reason: " + reason)  # the reason is stored in the note
        self.reason = reason

    def validate(self, balance):
        # super() is not called: the difference can be negative
        if self.quantity == 0:
            raise StockError("Difference cannot be zero.")
        if not self.reason:
            raise StockError("Adjustment reason is required.")

    def change(self):
        return self.quantity


class ReversalMovement(Movement):
    """Reversal (NFR-05): writes the opposite of a wrong movement instead of deleting it."""

    movement_type = "reversal"

    def __init__(self, original, user=None, note=""):
        # Product and quantity come from the original (wrong) record
        super().__init__(original.product, original.quantity, user, note)

    def validate(self, balance):
        if not self.note:
            raise StockError("A note is required for a reversal.")

    def change(self):
        return -self.quantity  # opposite of the original: +5 becomes -5, -5 becomes +5


class MovementFactory:
    """Factory pattern: creates an object of the right class from the movement type name."""

    # Type name → class. To add a new type, adding one line here is enough.
    types = {
        "receipt": ReceiptMovement,
        "issue": IssueMovement,
        "transfer": TransferMovement,
        "adjustment": AdjustmentMovement,
        "reversal": ReversalMovement,
    }

    @staticmethod
    def create(movement_type, **data):
        if movement_type not in MovementFactory.types:
            raise StockError("Unknown movement type.")
        # Find the class in the dictionary and create an object with the given data
        return MovementFactory.types[movement_type](**data)

    