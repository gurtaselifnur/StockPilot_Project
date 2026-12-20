# Software Design Document – Contribution: Architecture and Stock Movements

**Author:** Pelin · **Module:** `inventory` · **Requirements:** FR-12 – FR-17, NFR-02, NFR-05

This file contains Pelin's sections of the Software Design Document (SDD): the system architecture and the design of the stock movements module. The section numbers follow the SDD outline used in Buse's contribution so that Sevde can merge them into the team document.

---

## 3. System Architecture

### Architectural style

StockPilot is a **layered** web application built with Django. Every module has the same three layers. Calls go only downwards: a layer never calls a layer above it.

| Layer | Django files | Responsibility |
|---|---|---|
| Presentation | `views.py`, `forms.py`, `templates/` | Shows pages, reads form input, checks the user's role, catches business errors and shows the message. No business rules. |
| Business | `services.py` (and `repositories.py`, `movements.py`, `states.py`, `strategies.py`) | Applies the business rules, controls transactions, calls other modules through their services. |
| Data | `models.py` | Defines the database tables and simple rules that belong to the data itself (for example, a stock movement cannot be deleted). |

The database is SQLite. Django's ORM is used for all database access, so all queries are parameterised (NFR-03).

![Layered architecture](diagrams/architecture_overview.png)

### Modules

| Module | Owner | Responsibility | Requirements |
|---|---|---|---|
| `accounts` | Arzu | Login, roles, role-based menu, audit log | FR-01 – FR-04 (FR-05 through Django admin) |
| `catalog` | Sevde | Products, locations, suppliers, search, barcode / stock code lookup | FR-06 – FR-11 |
| `inventory` | Pelin | Goods receipt, issue, transfer, stock balance, movement history | FR-12 – FR-17 |
| `reservations`, `counts` | Buse | Reservations, stock counts, difference approval | FR-18 – FR-26 |
| `replenishment` | Elif | Reorder suggestions, purchase requests, home page summary | FR-27 – FR-32 |

Shared parts: `templates/base.html` (page layout and role-based menu), `static/css/main.css`, `stockpilot/settings.py` and `stockpilot/urls.py`.

### How the modules communicate

The modules are kept loosely coupled with two rules:

1. **Stock is changed in one place only.** `inventory.StockService` is the only class that changes stock balances (FR-15). Other modules call its public methods (`get_balance`, `run`, `change_reserved`) and never write to the stock tables themselves. The reservations and counts modules depend on these methods through Buse's `StockServicePort` interface.
2. **Other modules react to stock changes through an event, not a direct call.** After every successful change, `StockService` publishes a `StockChangedEvent`. Arzu's `AuditLogListener` writes the audit log (FR-04) and Elif's `ReplenishmentListener` creates reorder suggestions (FR-27). `StockService` does not know these listeners; they subscribe when Django starts (`apps.py`). This is the Observer pattern.

```
inventory.views      ──>  StockService  ──>  StockBalance, StockMovement
reservations, counts ──>  StockServicePort (StockService has the same methods: duck typing)
StockService ──publish(StockChangedEvent)──> AuditLogListener (accounts)
                                          └─> ReplenishmentListener (replenishment)
```

**Design decision – the event is published inside the transaction.** If a listener fails (for example, the audit log cannot be written), the stock change is rolled back too. This guarantees that every stock change has an audit log entry (FR-04). The cost is that an error in a less critical listener also stops the stock operation, so a listener must not fail. Neither the audit log listener nor the replenishment listener has such an error path (see 6.3.2).

---

## 4.1 Data Design – Inventory

| Table (Django model) | Fields | Relationships |
|---|---|---|
| `inventory_stockbalance` (`StockBalance`) | `on_hand`, `reserved`, `version` | `product` → `catalog.Product` (one-to-one, PROTECT) |
| `inventory_stockmovement` (`StockMovement`) | `movement_type` (receipt / issue / transfer / adjustment / reversal), `quantity` (+ incoming, − outgoing), `issue_type`, `receipt_no`, `receipt_quantity`, `note`, `created_at` | `product` → `catalog.Product`; `supplier` → `catalog.Supplier`; `from_location`, `to_location` → `catalog.Location`; `user` → `User` (all PROTECT) |

Design decisions:

- **The available quantity is not stored.** `available()` is calculated as `on_hand − reserved`, so it can never disagree with the other two values (FR-19).
- **`version` field for optimistic locking.** It increases by one on every update and is used to detect simultaneous changes (FR-17, NFR-02).
- **Positive integer fields.** `on_hand` and `reserved` cannot become negative even if a bug skipped a check (FR-16).
- **Movement records are never deleted or changed (NFR-05).** `StockMovement.save()` refuses to update an existing record, `delete()` refuses to delete one, and a custom `StockMovementQuerySet` also blocks bulk `delete()` and `update()`. A wrong movement is corrected with a *reversal* movement.
- **`PROTECT` on every foreign key.** A product, supplier, location or user that has stock movements cannot be deleted, so the movement history is never lost.
- **One `quantity` column with a sign** (+ incoming, − outgoing): the sum of a product's movements equals its on-hand quantity.

---

## 4.2 Component Design – Inventory

![Inventory class diagram](diagrams/inventory_class_diagram.png)

The diagram shows the main classes. The error classes (`StockError`, `NotEnoughStockError`, `ConcurrencyError`) and `StockMovementQuerySet` are listed in the table below.

| Component | Responsibility |
|---|---|
| `StockBalance`, `StockMovement` (models) | Store the current balance and the movement history. `StockMovementQuerySet` blocks bulk delete and update of movements. |
| `Movement` and its subclasses (`movements.py`) | One class per movement type. Each class knows its own rules (`validate`), its effect on stock (`change`) and how to build its record (`create_record`). |
| `MovementFactory` | Creates the right `Movement` object from the movement type name (Factory pattern). |
| `StockService` | The only entry point that changes stock. Runs every movement in a transaction with optimistic locking, saves the record and publishes `StockChangedEvent`. Also changes the reserved quantity for the reservations module. |
| `StockEventPublisher`, `StockChangedEvent` | Notify other modules after a stock change (subject side of the Observer pattern). |
| `StockError`, `NotEnoughStockError`, `ConcurrencyError` | Business errors. The views catch `StockError` and show the message on the form. |
| `movement_create` (view) | One view for the receipt, issue and transfer forms. It passes the form data to `StockService.run()`; the factory chooses the movement type. |

### Concurrency control (FR-17, NFR-02)

Every change goes through `StockService.save_balance()`:

```python
updated = StockBalance.objects.filter(id=balance.id, version=balance.version).update(
    on_hand=on_hand, reserved=reserved, version=F("version") + 1)
if updated == 0:
    raise ConcurrencyError("Another operation was made at the same time. Please try again.")
```

Example: there are 10 units with `version = 3`. Operations A and B both read "10 units, version 3". B writes first: the row with version 3 is updated and the version becomes 4. A then tries to update "the row with version 3"; no row matches, 0 rows are updated and A is rejected. The balance stays correct (2), and A's user sees a message and can try again.

This is called **optimistic** locking because rows are not locked while reading; a conflict is detected only when writing. It was chosen because simultaneous changes are rare in the interviewed business (B-01), so locking every read would only slow the system down. The whole operation runs inside `transaction.atomic()`, so the balance, the movement record and the audit log are saved together or not at all.

---

## 4.3 User Interface Design – Inventory

| Screen | Actor | Main interaction |
|---|---|---|
| Stock panel (inside Sevde's product page) | Warehouse Staff, Purchasing Officer | On hand, reserved and available quantities; movement history (date, type, quantity, issue type, user, note); buttons for the three movement forms (Warehouse Staff only). |
| Goods receipt form | Warehouse Staff | Receipt number, quantity on the delivery note and counted quantity side by side, note. If the two quantities differ, the note is required (FR-12, B-07). Can open with the delivery note quantity filled in from a received purchase request (FR-31). |
| Issue form | Warehouse Staff | Issue type (wholesale, retail, sample, damage, return) and quantity (FR-13). Below the form, Buse's template tag lists the active reservations holding the stock (FR-21). |
| Transfer form | Warehouse Staff | New location (FR-14). |

A movement is recorded in three steps: open the product, press the movement button, save the form (NFR-04).

---

## 5. Dynamic System Design – Inventory

**Goods receipt with delivery note check:** the form sends the data to `StockService`, the factory creates a `ReceiptMovement`, and the movement checks its own rule. If the delivery note quantity and the counted quantity differ and there is no note, the user is asked for a note. Otherwise the balance and the movement record are saved in one transaction and `StockChangedEvent` is published. (The optimistic locking check during the update is explained in 4.2.)

![Goods receipt sequence](diagrams/goods_receipt_sequence.png)

**Issue with not enough available stock:** 10 units on hand, 8 reserved, so 2 are available; the user tries to issue 5. `IssueMovement.validate()` rejects it and the form shows the message. Nothing is saved and no event is published (FR-16, B-10).

![Issue with not enough stock](diagrams/issue_not_enough_stock_sequence.png)

---

## Design Pattern: Factory

### Problem

There are five kinds of stock movement: goods receipt, issue, transfer, adjustment and reversal. They all follow the same steps (read the balance → check the rules → calculate the new balance → save → publish the event), but each kind has different rules and a different effect on stock:

- A receipt needs a receipt number and a note when the delivery note and the counted quantity differ.
- An issue needs a valid issue type and enough *available* stock.
- A transfer does not change the quantity but changes the product's location.
- An adjustment can be positive or negative and needs a reason.
- A reversal writes the opposite of a wrong movement.

Without a pattern, `StockService` would need a long `if movement_type == "receipt": ... elif movement_type == "issue": ...` chain in several places, and every new movement type would mean changing the service.

### Why the Factory pattern?

The Factory pattern is used when the code must create objects of different classes but should not depend on which concrete class it creates. The decision "which class?" is moved into one place, the factory. The caller asks for a movement by its type name and receives an object that it uses through the common `Movement` interface.

### Where is it used?

| Role in the pattern | Class | Responsibility |
|---|---|---|
| Product (common interface) | `Movement` (`inventory/movements.py`) | Defines `validate()`, `change()`, `create_record()` and `after_save()`, and holds the common check (quantity must be positive). |
| Concrete products | `ReceiptMovement`, `IssueMovement`, `TransferMovement`, `AdjustmentMovement`, `ReversalMovement` | Each overrides only what is different for its type. |
| Factory | `MovementFactory` | Keeps a dictionary from type name to class and creates the object: `MovementFactory.create("issue", product=..., quantity=...)`. |
| Client | `StockService.run()` | Gets the object from the factory and calls the same methods on every movement type. |

```python
# inventory/services.py – the client does not know which class it works with
movement = MovementFactory.create(movement_type, **data)
movement.validate(balance)
new_on_hand = balance.on_hand + movement.change()
record = movement.create_record()
```

### What did it bring?

- **No conditional chains in the service.** `StockService.run()` is the same for every movement type.
- **Each rule is in one place.** For example, "reserved stock cannot be sold" is written only in `IssueMovement.validate()`.
- **One view for all forms.** The receipt, issue and transfer screens share one view, because the factory chooses the movement from the type name in the URL.
- **Easy to extend.** A new movement type needs a new class and one line in the factory's dictionary.
- **Testable.** Each movement's rules are tested through the service (TC-PEL-01 – TC-PEL-05, TC-PEL-08) and through the screens (TC-PEL-06 – TC-PEL-07).

---

## SOLID Principles

### Open/Closed Principle

**Principle:** A module should be open for extension and closed for modification.

**Application:** `StockService` depends only on the `Movement` interface. If the business later needs a new movement type, for example "found during count" (stock that appears without a delivery note), we add:

```python
class FoundMovement(Movement):
    movement_type = "found"

    def change(self):
        return self.quantity
```

and one line in `MovementFactory.types`. `StockService`, the views, the other movement classes and the tests of the existing types do not change.

### Single Responsibility Principle

Each class has one reason to change: the movement classes change when a movement rule changes, `MovementFactory` when a type is added, `StockService` when the transaction or locking strategy changes, and the views when a screen changes. The audit log and reorder suggestions are not the stock service's responsibility; they are handled by listeners in other modules.

---

## 7. Error Handling and Recovery – Inventory

| Error | Raised when | Example message |
|---|---|---|
| `StockError` | Quantity ≤ 0, missing receipt number, quantities differ without a note, invalid issue type, transfer to the same location, adjustment without a reason, reversal without a note, attempt to change or delete a movement record | "Delivery note quantity and counted quantity differ. Please add a note." |
| `NotEnoughStockError` (a `StockError`) | Issue or reservation larger than the available quantity; a change that would make on-hand stock lower than reserved stock | "Not enough available stock." |
| `ConcurrencyError` (a `StockError`) | The balance was changed by another operation after it was read | "Another operation was made at the same time. Please try again." |

- **Where errors are handled:** the movement classes and `StockService` raise the errors; the view catches `StockError` (which also covers its subclasses) and shows the message on the form.
- **Recovery:** every operation runs in `transaction.atomic()`. When an error is raised, the balance, the movement record and any listener changes are rolled back together.
- **No data loss:** movement records cannot be deleted or changed; mistakes are corrected with a reversal.

---

## 8. Security Design (all modules)

- Every view is protected with Arzu's `role_required` decorator; unauthorised requests are rejected on the server (FR-03).
- Forms validate input on the server; services validate business rules again, independent of the browser (NFR-03).
- Passwords are hashed by Django's authentication system (FR-01).

---

## 10. Quality Attributes – Inventory

- **Reliability:** optimistic locking and transactions keep the balance consistent under simultaneous changes; stock never becomes negative.
- **Traceability:** every movement stores the user, date and note, and is also written to the audit log.
- **Maintainability:** new movement types are added without changing the service (Open/Closed).
- **Testability:** 8 tests (TC-PEL-01 – TC-PEL-08): six unit tests on the service, including the concurrency and transfer tests, and two integration tests on the screens.
