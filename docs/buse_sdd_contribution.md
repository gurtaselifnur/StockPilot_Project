# Software Design Document – Contribution: Reservations and Stock Counts

**Author:** Buse · **Modules:** `reservations`, `counts` · **Requirements:** FR-18 – FR-26

This file contains Buse's sections of the Software Design Document (SDD). The section numbers follow the SDD outline given in the course (Software Design Documentation lecture) so that Sevde can merge them into the team document.

---

## 4.1 Data Design

### Database tables

| Table (Django model) | Fields | Relationships |
|---|---|---|
| `reservations_reservation` (`Reservation`) | `customer_name`, `quantity`, `delivery_date`, `deposit_received`, `note`, `status` (active / delivered / cancelled), `created_at` | `product` → `catalog.Product` (many-to-one, PROTECT); `created_by` → `User` |
| `counts_stockcount` (`StockCount`) | `started_at` | `started_by` → `User` |
| `counts_countline` (`CountLine`) | `recorded_quantity`, `counted_quantity`, `difference`, `reason` (sample / entry_error / loss / damage / other), `explanation`, `status` (counting / pending / approved / rejected), `decided_at` | `stock_count` → `StockCount` (composition, CASCADE); `product` → `catalog.Product` (PROTECT); `proposed_by`, `decided_by` → `User` |

Design decisions:

- **`PROTECT` on products:** a product that has reservations or count lines cannot be deleted, so no reservation or adjustment record loses its product.
- **`CASCADE` from `StockCount` to `CountLine`:** a count line has no meaning without its count session (composition).
- **The reserved quantity is not stored in the reservation tables.** It is stored once, in Pelin's `StockBalance` table, and changed only through `StockService`. This keeps one source of truth for on-hand, reserved and available quantities (FR-19).
- **`recorded_quantity` is saved when the count starts.** The difference is calculated against the quantity the system showed at that moment.

---

## 4.2 Component Design

### Components

| Component | Responsibility |
|---|---|
| `Reservation` (model) | Stores a reservation. Changes its own status only through `mark_delivered()` and `mark_cancelled()` (encapsulation). |
| `ReservationService` | Validates input; creates, delivers and cancels reservations; lists reservations that hold a product's stock (FR-21). |
| `StockCount`, `CountLine` (models) | Store a count session and its lines. `CountLine` is the Context of the State pattern. |
| `CountLineState` and its subclasses | Decide which operations are allowed in each state (State pattern). |
| `CountService` | Validates input, delegates to `CountLine`, saves the result, wraps approval in a transaction. |
| `StockServicePort` (`reservations/stock_port.py`) | Interface (abstract class) that describes what the two modules need from the stock module: `get_balance`, `change_reserved`, `run`. |
| `ReservationError`, `CountError` | Business rule errors shown to the user. |

### Interfaces and dependencies

```
reservations, counts ──uses──> StockServicePort
    inventory.StockService (Pelin, application) ──provides the same methods (duck typing)──> StockServicePort
    FakeStockService (tests) ──implements (inherits)──> StockServicePort
reservations ──template tag──> catalog product page, inventory issue form (holding reservations, FR-21)
reservations, counts ──reference──> catalog.Product (Sevde)
screens (views) ──protected by──> accounts.role_required (Arzu)
```

- `ReservationService` and `CountService` depend on the **`StockServicePort` interface**, not on a concrete class. The stock service is **passed into their constructor** (dependency injection): the application passes Pelin's `StockService`, the unit tests pass `FakeStockService`. `FakeStockService` inherits from `StockServicePort`; Pelin's `StockService` does not inherit from it but provides the same three methods (duck typing), so both can be passed in. This keeps coupling low: the modules know only three methods, not how stock is stored.
- **Showing holding reservations (FR-21):** the `{% holding_reservations product %}` template tag (`reservations/templatetags/reservation_tags.py`) calls `ReservationService.holding_reservations()` and renders the list. Sevde's product page and Pelin's issue form only load the tag, so they do not need to know how reservations are stored.
- **Delivering a reservation** uses two `StockService` calls inside one transaction: first the reserved quantity is released (`change_reserved(-quantity)`), then a wholesale issue is recorded (`run("issue")`). If either fails, both are rolled back.
- **Approving a difference** calls `run("adjustment", difference=...)`. The difference (+ or −) is applied instead of overwriting the balance, so sales made between the count and the approval are not lost.
- Every change made through `StockService` publishes a `StockChangedEvent`. Arzu's audit log and Elif's reorder suggestions observe this event (Observer pattern), so the reservations and counts modules do not need to know about them.

### Layers inside the modules

| Layer | Files | Rule |
|---|---|---|
| Presentation | `views.py`, templates | Calls services only; catches `ReservationError` / `CountError` and shows the message. |
| Business logic | `services.py`, `states.py` | Validates input, applies rules, controls transactions. |
| Data | `models.py` | Stores data; state changes through model methods. |

---

## 4.3 User Interface Design

| Screen | Actor | Main interaction |
|---|---|---|
| Reservation list | Warehouse Staff | Lists active reservations by delivery date; buttons to deliver or cancel. |
| New reservation form | Warehouse Staff | Customer, product, quantity, delivery date, deposit, note. The product list shows each product's available quantity. |
| Product detail (Sevde's page) | Warehouse Staff, Purchasing Officer | On hand, reserved and available quantities (in Pelin's stock panel, FR-19) and the active reservations holding the stock (FR-21). |
| Issue form (Pelin's page) | Warehouse Staff | Below the form, the active reservations holding the stock; when an issue is rejected for not enough available stock, the user sees which reservations hold it (FR-21, B-10). |
| Stock count | Warehouse Staff | Start a count, enter counted quantities, see differences, request a recount, propose an adjustment with a reason. |
| Pending differences | Manager only | Approve or reject each proposed adjustment. |
| Adjustment history | Manager | Date, product, recorded and counted quantity, difference, reason, proposer, approver (FR-26). |

The interaction flows of these screens are described in the use case descriptions (UC-06 – UC-11).

---

## 5. Dynamic System Design

- **State diagram:** `diagrams/count_line_state_diagram.png` – the states of a count line and the allowed transitions.
- **Sequence diagram:** `diagrams/count_approval_sequence.png` – count → difference → approval → adjustment, including the calls to `StockService` and the audit log.

![Count line states](diagrams/count_line_state_diagram.png)

---

## Design Pattern: State

### Problem

Each count line goes through four states: **Counting, Pending, Approved, Rejected.** Different operations are allowed in each state:

- Entering a counted quantity, requesting a recount and proposing an adjustment are allowed only in *Counting*.
- Approving and rejecting are allowed only in *Pending*.
- *Approved* and *Rejected* are final states; no operation is allowed.

Without a pattern, every method would need conditional chains such as `if status == "pending": ... elif status == "approved": ...`. The rules would be spread over many methods, adding a new state would mean changing all of them, and one missing check could apply an approved difference to stock twice.

### Why the State pattern?

The State pattern is used when an object's behaviour depends on its **internal state**. The rules of each state are placed in their own class, and the object delegates each request to its current state object.

As discussed in the lecture comparing State and Strategy, the two patterns have a similar structure but a different intent. Strategy encapsulates interchangeable algorithms, and the algorithm is chosen from outside. State encapsulates behaviour that depends on an object's internal state. In our problem the user does not choose an algorithm; the count line's own state decides what is allowed, and the line moves from one state to another. Therefore State was chosen.

### Where is it used?

| Role in the pattern | Class | Responsibility |
|---|---|---|
| Context | `CountLine` (`counts/models.py`) | Delegates every request (`approve`, `reject`, …) to its current state object. |
| State | `CountLineState` (`counts/states.py`) | Base class of all states. By default every operation raises `CountError`. |
| ConcreteState | `CountingState` | *Counting*: enter quantity, request recount, propose adjustment. |
| ConcreteState | `PendingState` | *Pending*: approve (applies the difference through the stock service) and reject. |
| ConcreteState | `ApprovedState`, `RejectedState` | Final states. They override no methods, so every operation is refused. |

`CountLine` keeps its current state in the `status` field so that it can be stored in the database. `get_state()` creates the state object from that field, and `change_state()` is called by the state objects to move the line to the next state.

```python
# counts/models.py – the Context delegates the request to its current state
def approve(self, user, stock_service):
    self.get_state().approve(self, user, stock_service)
```

### What did it bring?

- **No conditional chains.** "An approved difference cannot be approved again" and "a rejected difference does not change stock" needed no `if` anywhere. `ApprovedState` and `RejectedState` do not override `approve`, so the operation is refused automatically.
- **Easy to extend.** A new state needs a new class and one line in the `STATES` dictionary; `CountLine` and `CountService` do not change.
- **Testable.** The state rules are tested through `CountService` (TC-BUS-06, TC-BUS-08 – TC-BUS-10).
- **Code and diagram match.** Each box in the state diagram is a class and each arrow is a method.

---

## SOLID Principles

### Dependency Inversion Principle

**Principle:** High-level modules should not depend on low-level modules; both should depend on abstractions.

**Application:** `ReservationService` and `CountService` (high-level business rules) do not depend on Pelin's `StockService` (low-level stock storage). Both depend on the `StockServicePort` interface, which the reservations module defines:

```python
# reservations/stock_port.py
class StockServicePort(ABC):
    @abstractmethod
    def get_balance(self, product): ...
    @abstractmethod
    def change_reserved(self, product, amount, user=None): ...
    @abstractmethod
    def run(self, movement_type, **data): ...

# reservations/services.py
class ReservationService:
    def __init__(self, stock_service: StockServicePort):
        self.stock = stock_service
```

**Benefits:** the modules were developed and tested before the stock module was finished; the tests run with `FakeStockService` and need no real stock data; a change inside `StockService` does not affect the reservation or count rules. This is the "program to an interface, not an implementation" principle from the lecture.

### Open/Closed Principle

**Principle:** A module should be open for extension and closed for modification. A new feature should be added by writing new code, not by changing existing code.

**Application:** The count line states are separate classes derived from `CountLineState`. `CountLine` calls only the methods of this base class and does not know which concrete state it works with. This is the same structure as the discount example in the lecture, where `DiscountManager` depends on the `BookDiscount` interface instead of concrete discount classes.

For example, if the business later wants a separate "Recount requested" state:

```python
class RecountRequestedState(CountLineState):
    status = "recount_requested"
    name = "Recount requested"

    def enter_count(self, line, counted_quantity):
        ...
```

is written and one line is added to `STATES`. `CountLine`, `CountService` and the existing state classes are not changed.

**Also (Single Responsibility):** each class has one job. `CountService` validates and saves, the state classes apply the transition rules, and only Pelin's `StockService` changes stock. On the reservation side, the status changes only through the `Reservation` model's own methods (`mark_delivered`, `mark_cancelled`), which follows the encapsulation principle from the lecture.

---

## 7. Error Handling and Recovery

| Error | Raised when | Example message |
|---|---|---|
| `ReservationError` | Empty customer name, quantity ≤ 0, missing delivery date, delivering or cancelling a non-active reservation | "Customer name cannot be empty." |
| `CountError` | No product selected, negative counted quantity, missing reason, "Other" without explanation, an operation not allowed in the current state | "An adjustment reason must be selected." |
| Stock errors (raised by Pelin's `StockService`) | Not enough available stock for a reservation or delivery; an adjustment would make on-hand stock lower than reserved stock | Message defined in `inventory/exceptions.py` |

- **Where errors are handled:** services check the preconditions and raise these errors only when a rule is broken. The screens catch them in one place and show the message to the user, so callers do not need `try/except` everywhere.
- **Recovery:** creating a reservation, delivering, cancelling and approving a difference run inside `transaction.atomic()`. If any step fails, all database changes of that operation are rolled back, and the reservation or count line keeps its previous state.
- **No silent data loss:** count lines and reservations are never deleted by these modules; a mistake is corrected by a new count or a new reservation.

---

## 8. Security Design

- **Authorization levels:** approving or rejecting a difference is allowed only for the **Manager** role (FR-25). The screens use Arzu's `role_required` check; other users cannot open the approval page.
- **Traceability:** every reservation stores `created_by`; every count line stores `proposed_by`, `decided_by` and `decided_at`. Stock changes are also written to the audit log by Arzu's observer (FR-04).
- **Data validation:** all inputs are validated on the server in the services (NFR-03), independent of the browser form.

---

## 10. Quality Attributes

- **Testability:** the services receive the stock service through the `StockServicePort` interface, so the unit tests use `FakeStockService` instead of the real one. 11 unit tests (TC-BUS-01 – TC-BUS-11) and 7 integration tests with the real `StockService` (TC-BUS-12 – TC-BUS-18) cover normal and error scenarios.
- **Maintainability:** new states can be added without changing existing code (Open/Closed); each class has a single responsibility.
- **Reliability:** transactions keep stock and reservation/count records consistent; a line in the Approved state cannot be approved again, so an approved difference is not applied twice.
