"""
State pattern: the states of a count line (CountLine) (FR-23, FR-24, FR-25).

Each state knows which operations are allowed while the line is in that state.

    Counting --propose adjustment-->  Pending
    Pending  --approve-->             Approved   (the difference is applied to stock)
    Pending  --reject-->              Rejected   (stock does not change)
"""
from django.utils import timezone

from .exceptions import CountError


class CountLineState:
    """Base class of all states. Default behaviour: the operation is not allowed."""

    status = ""  # name stored in the database
    name = ""    # name shown on screen

    def enter_count(self, line, counted_quantity):
        self.not_allowed("entering a counted quantity")

    def request_recount(self, line):
        self.not_allowed("requesting a recount")

    def propose(self, line, reason, explanation, user):
        self.not_allowed("proposing an adjustment")

    def approve(self, line, user, stock_service):
        self.not_allowed("approval")

    def reject(self, line, user):
        self.not_allowed("rejection")

    def not_allowed(self, action):
        raise CountError(f"A line in '{self.name}' state does not allow {action}.")


class CountingState(CountLineState):
    """Counting: a quantity can be entered, recounted, or an adjustment proposed."""

    status = "counting"
    name = "Counting"

    def enter_count(self, line, counted_quantity):
        line.counted_quantity = counted_quantity
        line.difference = counted_quantity - line.recorded_quantity  # calculated automatically

    def request_recount(self, line):
        # FR-23: the entered quantity is cleared and the product is counted again
        line.counted_quantity = None
        line.difference = None

    def propose(self, line, reason, explanation, user):
        if line.counted_quantity is None:
            raise CountError("The counted quantity must be entered first.")
        if line.difference == 0:
            raise CountError("An adjustment cannot be proposed when there is no difference.")
        line.reason = reason
        line.explanation = explanation
        line.proposed_by = user
        line.change_state(PendingState())


class PendingState(CountLineState):
    """Pending: a Manager can approve or reject."""

    status = "pending"
    name = "Pending"

    def approve(self, line, user, stock_service):
        # FR-25: the adjustment reaches the stock only after approval
        stock_service.run(
            "adjustment",
            product=line.product,
            difference=line.difference,
            reason=line.get_reason_display(),
            user=user,
        )
        line.decided_by = user
        line.decided_at = timezone.now()
        line.change_state(ApprovedState())

    def reject(self, line, user):
        line.decided_by = user
        line.decided_at = timezone.now()
        line.change_state(RejectedState())


class ApprovedState(CountLineState):
    """Approved: final state, no operation is allowed."""

    status = "approved"
    name = "Approved"


class RejectedState(CountLineState):
    """Rejected: final state, no operation is allowed."""

    status = "rejected"
    name = "Rejected"


# Status name in the database -> state class
STATES = {
    "counting": CountingState,
    "pending": PendingState,
    "approved": ApprovedState,
    "rejected": RejectedState,
}
