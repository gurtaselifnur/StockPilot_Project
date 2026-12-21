# Software Design Document – Contribution: Replenishment and Purchasing

**Author:** Elif · **Module:** `replenishment` · **Requirements:** FR-27 – FR-32

This file contains Elif's sections of the Software Design Document (SDD). The section numbers follow the SDD outline given in the course (Software Design Documentation lecture), in the same way as the other team members' contributions. The **Observer** section below describes the whole pattern, because it connects three modules: Pelin's `StockService` publishes the event, Arzu's audit log and this module's reorder suggestions observe it.

---

## 4.1 Data Design

### Database tables

| Table (Django model) | Fields | Relationships |
|---|---|---|
| `replenishment_replenishmentsuggestion` (`ReplenishmentSuggestion`) | `suggested_quantity`, `status` (open / converted), `created_at` | `product` → `catalog.Product` (many-to-one, PROTECT); `supplier` → `catalog.Supplier` (many-to-one, PROTECT) |
| `replenishment_purchaserequest` (`PurchaseRequest`) | `status` (draft / sent / received / cancelled), `created_at` | `supplier` → `catalog.Supplier` (PROTECT); `created_by` → `User` (PROTECT) |
| `replenishment_purchaserequestline` (`PurchaseRequestLine`) | `quantity` (at least 1) | `request` → `PurchaseRequest` (composition, CASCADE); `product` → `catalog.Product` (PROTECT) |

Design decisions:

- **The supplier is copied into the suggestion.** The suggestion stores the product's default supplier at the moment it is created, so suggestions can be grouped by supplier (FR-29) even if the product's default supplier changes later.
- **One request = one supplier.** A purchase request has a single `supplier` field, not one per line, because a request is sent to one supplier (FR-30). The service checks that all selected suggestions belong to the same supplier.
- **`CASCADE` from `PurchaseRequest` to `PurchaseRequestLine`:** a line has no meaning without its request (composition).
- **`PROTECT` on products, suppliers and users:** a product, supplier or user that appears in a suggestion or request cannot be deleted, so no request loses its history.
- **No stock quantities are stored here.** On-hand, reserved and available quantities stay in Pelin's `StockBalance`. The module receives the available quantity in the stock event and reads the issue history from `StockMovement`.

The full schema of all modules is shown in `diagrams/er_diagram.png`.

---

## 4.2 Component Design

### Components

| Component | Responsibility |
|---|---|
| `ReplenishmentStrategy` (`strategies.py`) | Abstract class: the common `calculate()` method of all suggested-quantity methods (Strategy pattern). |
| `LeadTimeStrategy` | Default method: minimum level + (average daily issue × lead time) − available quantity, rounded up, never negative (FR-28). |
| `FixedQuantityStrategy` | Alternative method: always suggests the same quantity. |
| `ReplenishmentService` (`services.py`) | Creates suggestions, calculates the average daily issue, groups open suggestions by supplier, converts suggestions into a request, changes request status. Receives a strategy in its constructor. |
| `ReplenishmentListener` (`listeners.py`) | Observer: reacts to every `StockChangedEvent` and asks the service to create a suggestion if needed (FR-27). |
| `DashboardService` (`dashboard.py`) | Collects the home page summary for each role: critical stocks, open suggestions and requests, open reservations, pending differences (FR-32). |
| `ReplenishmentError` | Business rule error shown to the user. |

### Interfaces and dependencies

```
inventory.StockService (Pelin) ──publishes──> StockChangedEvent ──> StockEventPublisher
    StockEventPublisher ──notifies──> ReplenishmentListener ──uses──> ReplenishmentService
ReplenishmentService ──uses──> ReplenishmentStrategy (LeadTimeStrategy by default)
ReplenishmentService ──reads──> inventory.StockMovement (issues of the last 30 days)
replenishment ──references──> catalog.Product, catalog.Supplier (Sevde)
request detail page ──links to──> inventory goods receipt form (Pelin, FR-31)
DashboardService ──reads──> reservations.Reservation, counts.CountLine (Buse)
screens (views) ──protected by──> accounts.role_required (Arzu)
```

- **The stock module does not call this module.** `StockService` only publishes an event; `ReplenishmentListener` subscribes to it when Django starts (`replenishment/apps.py`). If the replenishment module were removed, the stock module would not change.
- **`ReplenishmentService` depends on the abstract `ReplenishmentStrategy`, not on a concrete formula.** The strategy is passed into the constructor; the default is `LeadTimeStrategy`.
- **Goods receipt from a received request (FR-31):** when a request is marked *Received*, each line links to Pelin's goods receipt form with the ordered quantity in the address (`?receipt_quantity=90`). Pelin's view fills the form from the address, so the two modules share no code, only a URL.
- **Request statuses** are controlled by a transition table (`ALLOWED_TRANSITIONS`) in the service, not by the State pattern. The statuses only decide which transition is allowed; they have no different behaviour of their own, so a table is simpler and easier to explain. Buse's count lines, which behave differently in each state, use the State pattern.

### Layers inside the module

| Layer | Files | Rule |
|---|---|---|
| Presentation | `views.py`, templates | Reads the form, calls the service, catches `ReplenishmentError` and shows the message. |
| Business logic | `services.py`, `strategies.py`, `listeners.py`, `dashboard.py` | Validates input, applies the rules, controls the transaction. |
| Data | `models.py` | Stores suggestions, requests and lines. |

---

## 4.3 User Interface Design

| Screen | Actor | Main interaction |
|---|---|---|
| Reorder suggestions | Purchasing Officer | Open suggestions under supplier headings (FR-29). The user ticks suggestions of one supplier, can change each suggested quantity and creates a draft request (FR-30). |
| Purchase requests | Purchasing Officer | All requests, newest first, with supplier, status, creator and date. |
| Request detail | Purchasing Officer | Request lines and one button for each status the request can move to (Draft → Sent → Received, or Cancelled). For a received request, each line has a *Goods receipt* link for users who also have the Warehouse Staff role (FR-31). |
| Home page summary | All roles | Each role sees its own part: products below the minimum, open suggestions and requests, open reservations and, for the Manager, differences waiting for approval (FR-32). |

The interaction flows of these screens are described in the use case descriptions.

---

## 5. Dynamic System Design

- **Sequence diagram:** `diagrams/replenishment_auto_suggestion_sequence.png` – a stock issue drops the available quantity below the minimum, `StockService` publishes the event, and `ReplenishmentListener` creates a suggestion.
- **Sequence diagram:** `diagrams/replenishment_purchase_request_sequence.png` – the Purchasing Officer converts suggestions into a draft request and moves it through its statuses.

![Automatic reorder suggestion](diagrams/replenishment_auto_suggestion_sequence.png)

![Purchase request](diagrams/replenishment_purchase_request_sequence.png)

---

## Design Pattern: Strategy

### Problem

When stock falls below the minimum level, the system must suggest how many units to order (FR-28). There is more than one sensible answer. In the interview the owner said that she decides when and how much to order by looking at the stock level and the current demand for the product (7.1), and that the lead time is usually 7 business days (7.3). A formula based on these three values (the available quantity, the recent daily issues and the supplier's lead time) is therefore a reasonable default. A small business may also prefer to order a fixed quantity, and the formula may change after the system has been used for a while.

If the formula were written inside `create_suggestion()`, every new method would mean adding an `if method == "lead_time": ... elif method == "fixed": ...` branch to the service, and the service's tests would have to change each time.

### Why the Strategy pattern?

The Strategy pattern puts each calculation method into its own class behind a common interface. The service that creates suggestions calls `calculate()` and does not know which method is behind it. A new method is a new class; the service and the existing methods stay the same.

### Where is it used?

| Role in the pattern | Class | Responsibility |
|---|---|---|
| Strategy (interface) | `ReplenishmentStrategy` (`replenishment/strategies.py`) | Declares `calculate(min_level, available, avg_daily_issue, lead_time_days)`. |
| Concrete strategy | `LeadTimeStrategy` | min + (average daily issue × lead time) − available; rounded up; never negative. |
| Concrete strategy | `FixedQuantityStrategy` | Always returns the quantity it was created with. |
| Context | `ReplenishmentService` | Receives a strategy in its constructor and calls it in `create_suggestion()`. |

```python
# replenishment/strategies.py
class ReplenishmentStrategy(ABC):
    @abstractmethod
    def calculate(self, min_level, available, avg_daily_issue, lead_time_days):
        """Returns the suggested order quantity."""

class LeadTimeStrategy(ReplenishmentStrategy):
    def calculate(self, min_level, available, avg_daily_issue, lead_time_days):
        quantity = min_level + avg_daily_issue * lead_time_days - available
        return max(0, math.ceil(quantity))

# replenishment/services.py – the context does not know which method it uses
class ReplenishmentService:
    def __init__(self, strategy=None):
        self.strategy = strategy or LeadTimeStrategy()

    def create_suggestion(self, product, available, avg_daily_issue):
        ...
        quantity = self.strategy.calculate(
            product.min_stock_level, available, avg_daily_issue, supplier.lead_time_days
        )
```

### What did it bring?

- **A new method without changing the service.** `FixedQuantityStrategy` was added without touching `ReplenishmentService` (Open/Closed).
- **Each formula is tested on its own.** The formula is tested with plain numbers, without a database: minimum 100, available 80, daily issue 10, lead time 7 → 90 (TC-ELF-01), never negative (TC-ELF-06) and rounding up (TC-ELF-07).
- **Exchangeable at run time.** The same data gives a different result with a different strategy (TC-ELF-03), and the service uses whatever strategy it is given (TC-ELF-11).

**Limitation:** the method is chosen in code, when the service is created; there is no settings screen for it. The application uses `LeadTimeStrategy`. A screen for choosing the method could be added later without changing the strategies or the service.

---

## Design Pattern: Observer

### Problem

Every stock change (goods receipt, issue, transfer, reservation, approved adjustment) has consequences in other modules: it must be written to the audit log (FR-04), and if the available quantity falls below the minimum, a reorder suggestion must be created (FR-27).

If `StockService` called the audit log and the replenishment service directly, the stock module would depend on both, and every new reaction to a stock change (for example a notification later) would mean changing the stock module, which is the most critical code in the project.

### Why the Observer pattern?

The Observer pattern lets one object (the subject) notify any number of other objects (observers) when something happens, without knowing who they are. The stock module only says "stock has changed"; each module that cares subscribes and decides for itself what to do.

### Where is it used?

| Role in the pattern | Class | Module (author) | Responsibility |
|---|---|---|---|
| Subject | `StockEventPublisher` (`inventory/events.py`) | inventory (Pelin) | Keeps the list of listeners; `subscribe()` and `publish()`. One shared instance, `stock_events`. |
| Event | `StockChangedEvent` | inventory (Pelin) | Carries the product, change type, on-hand, reserved and available quantities and the user. |
| Publisher | `StockService` | inventory (Pelin) | After every successful change, publishes a `StockChangedEvent`. |
| Concrete observer | `AuditLogListener` (`accounts/listeners.py`) | accounts (Arzu) | Writes an audit log record (FR-04). |
| Concrete observer | `ReplenishmentListener` (`replenishment/listeners.py`) | replenishment (Elif) | Calculates the average daily issue and asks `ReplenishmentService` to create a suggestion (FR-27). |

```python
# inventory/events.py – the subject does not know who is listening
class StockEventPublisher:
    def subscribe(self, listener):
        self.listeners.append(listener)

    def publish(self, event):
        for listener in self.listeners:
            listener.on_stock_changed(event)

# replenishment/listeners.py – the observer decides what to do with the event
class ReplenishmentListener:
    def on_stock_changed(self, event):
        average = self.service.average_daily_issue(event.product)
        self.service.create_suggestion(event.product, event.available, average)

# replenishment/apps.py – the observer subscribes when Django starts
def ready(self):
    stock_events.subscribe(ReplenishmentListener())
```

**Rules the replenishment observer applies** before creating a suggestion: the product has a minimum level; the available quantity is below it; the product has no open suggestion yet; the product is not already in a draft or sent request; the calculated quantity is above 0. This keeps the suggestion list free of duplicates (TC-ELF-02, 08, 09, 10).

### What did it bring?

- **Loose coupling.** `StockService` has no import from `accounts` or `replenishment`. The audit log and the reorder suggestions were developed in parallel by two people without changing Pelin's code.
- **Every stock change is covered.** Because suggestions are created from the event, not from a particular screen, a suggestion is created whether the stock falls through an issue (TC-ELF-04) or a reservation (TC-ELF-25).
- **Easy to extend.** A new reaction to stock changes is a new listener class and one `subscribe()` line.
- **Consistency.** The event is published inside the stock transaction. If a listener fails, the stock change is rolled back too, so a stock change and its audit record are always saved together.

**Limitation:** because the listeners run inside the stock transaction, an error in a listener would also stop the stock operation. Both listeners therefore avoid error paths: the replenishment listener only returns `None` when no suggestion is needed. `subscribe()` ignores a second listener of the same class, because Django may call `ready()` more than once.

---

## SOLID Principles

### Open/Closed Principle

**Principle:** software should be open for extension but closed for modification.

**Application:** a new suggested-quantity method is added as a new `ReplenishmentStrategy` subclass, and a new reaction to stock changes is added as a new listener. In both cases the existing classes (`ReplenishmentService`, `StockService`) are not modified.

### Liskov Substitution Principle

**Principle:** objects of a subclass must be usable wherever the base class is expected, without breaking the program.

**Application:** `ReplenishmentService` works with any `ReplenishmentStrategy`. Both strategies take the same four arguments and return a whole number that is not negative, so the service handles their results in the same way. TC-ELF-03 and TC-ELF-11 replace one strategy with another and check that the service still creates a correct suggestion.

```python
service = ReplenishmentService(strategy=FixedQuantityStrategy(50))
suggestion = service.create_suggestion(product, available=5, avg_daily_issue=10)
# for a product below its minimum level: the service code is the same,
# only the calculation is different (suggested quantity 50)
```

---

## 7. Error Handling and Recovery

| Error | Raised when | Example message |
|---|---|---|
| `ReplenishmentError` | No suggestion selected; a quantity is not a whole number or is less than 1; a selected suggestion was not found or was already converted; suggestions from different suppliers are selected | "Quantity must be at least 1." |
| `ReplenishmentError` | A status change that is not allowed (for example, cancelling a received request) | "A request with status 'Received' cannot be changed this way." |
| `Http404` | A request ID in the address does not exist | Page not found |

- **Where errors are handled:** the service raises `ReplenishmentError` when a rule is broken; the views catch it in one place, show the message and return the user to the same screen.
- **Recovery:** `convert_to_request()` runs inside `transaction.atomic()` and checks every quantity before creating anything. If one line is invalid, no request is created and the suggestions stay open (TC-ELF-14, TC-ELF-20).
- **Form data:** data from the screen arrives as strings (`{"5": "90"}`); the service converts the keys to numbers before using them. This bug was found in code review and is covered by TC-ELF-16.

---

## 8. Security Design

- **Authorization:** all replenishment screens use Arzu's `role_required(PURCHASING)` check (FR-03). Warehouse Staff get a 403 error; users who are not logged in are sent to the login page (TC-ELF-17). The Manager can open them because the Manager has access to every role's pages.
- **Changes only by POST:** creating a request and changing its status accept only POST requests (`require_POST`), so they cannot be triggered by opening a link; Django's CSRF protection applies to these forms.
- **Server-side validation:** quantities and status transitions are checked in the service, independent of the browser form (NFR-03).
- **Traceability:** every request stores `created_by` and `created_at`.

---

## 10. Quality Attributes

- **Testability:** 33 tests (TC-ELF-01 – TC-ELF-33): the formulas are tested without a database, the services with a test database and the screens through the Django test client, including error scenarios and role checks.
- **Maintainability:** new calculation methods and new reactions to stock changes are added without changing existing classes (Strategy, Observer).
- **Reliability:** duplicate suggestions are prevented, and converting suggestions to a request either completes fully or not at all.
- **Usability:** suggestions are grouped by supplier, so one request per supplier is created in one step; the suggested quantity can be changed before the request is created.
