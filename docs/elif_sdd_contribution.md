# Software Design Document – Contribution: Replenishment and Purchasing

**Author:** Elif · **Module:** `replenishment` · **Requirements:** FR-27 – FR-32

This file contains Elif's sections of the Software Design Document (SDD). The section numbers follow the same SDD outline as the other contributions so that Sevde can merge them into the team document.

---

## 4.1 Data Design

### Database tables

| Table (Django model) | Fields | Relationships |
|---|---|---|
| `replenishment_replenishmentsuggestion` (`ReplenishmentSuggestion`) | `suggested_quantity`, `status` (open / converted), `created_at` | `product` → `catalog.Product` (PROTECT); `supplier` → `catalog.Supplier` (PROTECT) |
| `replenishment_purchaserequest` (`PurchaseRequest`) | `status` (draft / sent / received / cancelled), `created_at` | `supplier` → `catalog.Supplier` (PROTECT); `created_by` → `User` (PROTECT) |
| `replenishment_purchaserequestline` (`PurchaseRequestLine`) | `quantity` (≥ 1) | `request` → `PurchaseRequest` (composition, CASCADE); `product` → `catalog.Product` (PROTECT) |

Design decisions:

- **`PROTECT` on products and suppliers:** a product or supplier that has suggestions or purchase requests cannot be deleted, so no purchase history is lost.
- **`CASCADE` from `PurchaseRequest` to `PurchaseRequestLine`:** a line has no meaning without its request (composition).
- **The supplier is stored on the suggestion.** It is copied from the product's default supplier when the suggestion is created, so the suggestion list can be grouped by supplier (FR-29).
- **Stock quantities are not stored in this module.** The available quantity comes from Pelin's `StockBalance` and the average daily issue is calculated from Pelin's `StockMovement` table. There is one source of truth for stock.

---

## 4.2 Component Design

### Components

| Component | Responsibility |
|---|---|
| `ReplenishmentSuggestion`, `PurchaseRequest`, `PurchaseRequestLine` (models) | Store suggestions, purchase requests and their lines. |
| `ReplenishmentStrategy` and its subclasses | Calculate the suggested order quantity (Strategy pattern, FR-28). |
| `ReplenishmentService` | Business rules: creates suggestions, calculates the average daily issue, groups suggestions by supplier, converts suggestions into a request, changes the request status (FR-27 – FR-30). |
| `ReplenishmentListener` | Observer of stock changes. Calls `ReplenishmentService` when stock changes (FR-27). |
| `DashboardService` | Data for the home page summary: critical stock and open purchase requests (FR-32). |
| `ReplenishmentError` | Business rule error shown to the user. |

### Interfaces and dependencies

```
inventory.StockService (Pelin) ──publishes──> StockEventPublisher ──notifies──> ReplenishmentListener
                                                                  ──notifies──> AuditLogListener (Arzu)
ReplenishmentListener ──calls──> ReplenishmentService ──uses──> ReplenishmentStrategy
ReplenishmentService ──reads──> inventory.StockMovement (Pelin)
replenishment models ──reference──> catalog.Product, catalog.Supplier (Sevde)
screens (views) ──protected by──> accounts.role_required (Arzu)
```

- The stock module does **not** know this module. `StockService` only publishes a `StockChangedEvent`; `ReplenishmentListener` subscribes to it when the application starts (`replenishment/apps.py`).
- The calculation method is passed into `ReplenishmentService`'s constructor. The application uses `LeadTimeStrategy`; a test can pass `FixedQuantityStrategy`.
- `ALLOWED_TRANSITIONS` in `services.py` is the single place that defines which request status can follow which. Both the service and the request detail screen use it.

### Layers inside the module

| Layer | Files | Rule |
|---|---|---|
| Presentation | `views.py`, templates | Reads the form, calls the service, catches `ReplenishmentError` and shows the message. No business rules. |
| Business logic | `services.py`, `strategies.py`, `listeners.py`, `dashboard.py` | Validates input, applies rules, controls transactions. |
| Data | `models.py` | Stores data. |

---

## 4.3 User Interface Design

| Screen | Actor | Main interaction |
|---|---|---|
| Reorder suggestions | Purchasing Officer | Open suggestions grouped by supplier. The officer edits the quantities, selects suggestions and converts them into a draft purchase request (FR-29, FR-30). |
| Purchase requests | Purchasing Officer | List of all requests with supplier, status, creator and date. |
| Request detail | Purchasing Officer | Request lines and buttons only for the statuses the request can move to (FR-30). |
| Home page | Warehouse Staff, Purchasing Officer | Critical stock table; the Purchasing Officer also sees the number of open suggestions and the open requests (FR-32). |

All screens are protected by `role_required(PURCHASING)`; the Manager can open them too. Warehouse Staff receive 403 (FR-03).

---

## 5. Dynamic System Design

- **Sequence diagram:** `diagrams/replenishment_auto_suggestion_sequence.png` – a stock issue drops the stock below the minimum and a suggestion is created automatically (Observer + Strategy).
- **Sequence diagram:** `diagrams/replenishment_purchase_request_sequence.png` – the Purchasing Officer converts suggestions into a purchase request.
- **Class diagram:** `diagrams/elif_class_diagram.png` – the classes of this module and the classes it uses from other modules.

![Automatic reorder suggestion](diagrams/replenishment_auto_suggestion_sequence.png)

---

## Design Pattern: Strategy

### Problem

The suggested order quantity can be calculated in more than one way, and FR-28 requires that **the calculation method can be changed**. The default method is

> suggested quantity = minimum level + (average daily issue × lead time) − available quantity

but a business may also want to order a fixed quantity every time. If the formulas were written with `if method == "lead_time": ... elif method == "fixed": ...` inside the service, every new method would mean changing the service.

### Why the Strategy pattern?

The Strategy pattern puts each algorithm in its own class behind a common interface, and the algorithm is chosen **from outside**. This is exactly our case: the business chooses how to calculate, and the service only needs "a quantity". (Buse uses State for count lines; there the object's own state decides the behaviour, here the caller chooses the algorithm.)

### Where is it used?

| Role in the pattern | Class | Responsibility |
|---|---|---|
| Strategy | `ReplenishmentStrategy` (`replenishment/strategies.py`) | Abstract class with one method: `calculate(min_level, available, avg_daily_issue, lead_time_days)`. |
| ConcreteStrategy | `LeadTimeStrategy` | Default formula; rounds up and never returns a negative number. |
| ConcreteStrategy | `FixedQuantityStrategy` | Returns the same quantity every time. |
| Context | `ReplenishmentService` | Receives a strategy in its constructor and calls `calculate()` without knowing which one it is. |

```python
# replenishment/services.py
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

- **The method can be changed without changing the service** (FR-28). A new method is a new class.
- **Each formula is tested alone**, without a database (TC-ELF-01, 03, 06, 07).
- **The service stays short and readable:** it contains the rules ("below minimum?", "already an open suggestion?"), not the arithmetic.

---

## Design Pattern: Observer

### Problem

A suggestion must be created **automatically** when the available quantity of a product falls below its minimum level (FR-27). Stock changes in Pelin's `StockService` (receipt, issue, reservation). If `StockService` called the replenishment code directly, the stock module would depend on the replenishment module, and every new reaction to a stock change (audit log, suggestions, …) would mean changing `StockService`.

### Why the Observer pattern?

In the Observer pattern a **subject** notifies its **observers** when something happens, without knowing what they do. The team decided on this on the first day: Pelin's `StockService` publishes a `StockChangedEvent`, and other modules subscribe to it. Arzu's audit log uses the same mechanism, so the replenishment module only had to add one more observer.

### Where is it used?

| Role in the pattern | Class | Owner |
|---|---|---|
| Subject | `StockEventPublisher` (`inventory/events.py`) – `subscribe()`, `publish()` | Pelin |
| Event | `StockChangedEvent` – product, change type, on hand, reserved, available, user | Pelin |
| Observer | `ReplenishmentListener` (`replenishment/listeners.py`) – `on_stock_changed(event)` | Elif |
| Observer | `AuditLogListener` (`accounts/listeners.py`) | Arzu |

```python
# replenishment/listeners.py
class ReplenishmentListener:
    def on_stock_changed(self, event):
        average = self.service.average_daily_issue(event.product)
        self.service.create_suggestion(event.product, event.available, average)

# replenishment/apps.py – subscribe when the application starts
stock_events.subscribe(ReplenishmentListener())
```

### What did it bring?

- **Loose coupling:** `StockService` does not import anything from `replenishment`. The modules were developed and reviewed separately.
- **Easy to extend:** a new reaction to stock changes (for example, an e-mail notification) is a new observer; `StockService` does not change.
- **Reservations work too:** because Pelin also publishes an event when the reserved quantity changes, a reservation that lowers the available quantity also creates a suggestion (TC-ELF-25).

### Design decision: the listener runs inside the stock transaction

The observers are called inside `StockService`'s database transaction. If the stock change is rolled back, the suggestion is rolled back too, so stock and suggestions always stay consistent. The cost is that an error while creating a suggestion would also cancel the stock operation. The code has no such error path, and none was seen in the tests. The alternative, `transaction.on_commit`, would create the suggestion after the stock transaction, but the audit log listener would then behave differently, so the same approach as Arzu's listener was chosen. (This was raised by Buse in the code review of PR #15.)

---

## SOLID Principles

### Open/Closed Principle

**Principle:** A module should be open for extension and closed for modification.

**Application:** `ReplenishmentService` depends only on the abstract `ReplenishmentStrategy`. To add a new calculation method, for example "order enough for 60 days", a new class is written:

```python
class SixtyDaysStrategy(ReplenishmentStrategy):
    def calculate(self, min_level, available, avg_daily_issue, lead_time_days):
        return max(0, math.ceil(avg_daily_issue * 60 - available))
```

`ReplenishmentService`, the listener, the screens and the existing strategies are not changed. The same holds for the Observer side: a new observer is added without changing `StockService`.

### Single Responsibility Principle

Each class has one job:

- `views.py` only reads the form and shows the result; it contains no business rules.
- `ReplenishmentService` contains the business rules.
- The strategy classes only calculate a number.
- `ReplenishmentListener` only connects stock events to the service.
- `DashboardService` only collects data for the home page.

Because the rules are in the service and not in the views, the same rules are used by the screens, by the listener and by the tests.

---

## 7. Error Handling and Recovery

| Error | Raised when | Example message |
|---|---|---|
| `ReplenishmentError` | No suggestion selected; quantity is not a whole number or is less than 1; a selected suggestion is missing or already converted; suggestions from different suppliers in one request; a status change that is not allowed | "Quantity must be at least 1." · "A request can only contain products from one supplier." · "A request with status 'Received' cannot be changed this way." |

- **Where errors are handled:** the service checks the rules and raises `ReplenishmentError`; the views catch it in one place and show the message on the page.
- **Recovery:** `convert_to_request` runs inside `transaction.atomic()` and checks all quantities before creating anything. If any step fails, no request or line is saved and the suggestions stay open (TC-ELF-14, TC-ELF-15).
- **Form data:** quantities and suggestion IDs from the screen arrive as text; the service converts and validates them (found in code review, TC-ELF-16).

---

## 8. Security Design

- **Authorization:** all replenishment screens use Arzu's `role_required(PURCHASING)`. Warehouse Staff get 403; users who are not logged in are redirected to the login page (TC-ELF-17).
- **Changing data only with POST:** creating a request and changing its status are allowed only with `POST` and a CSRF token (`require_POST`).
- **Server-side validation:** quantities and status values are validated in the service, independent of the browser form (NFR-03).
- **Traceability:** every purchase request stores `created_by` and `created_at`.

---

## 10. Quality Attributes

- **Testability:** 28 tests (TC-ELF-01 – TC-ELF-28): unit tests for the strategies and the service, integration tests for the screens, the Observer (through Pelin's real `StockService`) and the home page. Normal and error scenarios are both covered.
- **Maintainability:** new calculation methods and new observers can be added without changing existing code (Open/Closed).
- **Reliability:** request creation is atomic; a product cannot have two open suggestions, and no new suggestion is created while the product is already in an open request, so the same goods are not ordered twice.
