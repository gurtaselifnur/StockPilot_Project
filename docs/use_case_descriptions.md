# Use Case Descriptions

This section belongs to the Requirements Document. The use cases follow the same order as `diagrams/use_case_diagram.png`.
Each use case lists its title, actor, related requirements, precondition, main flow (scenario) and alternative flows (extensions).

**Actors:** Warehouse Staff, Purchasing Officer, Manager. The Manager can also perform all use cases of the other two actors (FR-02).
In the business we interviewed, one person holds all roles (B-01); the system allows a user to have more than one role.

**Common precondition for all use cases:** the user is logged in (UC-01) and has a role that is allowed to perform the use case (FR-03).
If an unauthorized user tries to open the related screen, the system denies access.

| No | Use case | Actor | Requirements |
|---|---|---|---|
| UC-01 | Log in | All actors | FR-01, FR-02, FR-03 |
| UC-02 | Search products and locations (find product by barcode) | Warehouse Staff | FR-07, FR-08, NFR-01 |
| UC-03 | Record goods receipt | Warehouse Staff | FR-12, FR-15, FR-17 |
| UC-04 | Record stock issue (show reservations holding the stock) | Warehouse Staff | FR-13, FR-16, FR-21 |
| UC-05 | Transfer stock | Warehouse Staff | FR-14 |
| UC-06 | Create reservation | Warehouse Staff | FR-18, FR-19 |
| UC-07 | Deliver / cancel reservation | Warehouse Staff | FR-20 |
| UC-08 | Count stock | Warehouse Staff | FR-22, FR-23 |
| UC-09 | Propose adjustment | Warehouse Staff | FR-24 |
| UC-10 | Approve / reject difference | Manager | FR-25, FR-04 |
| UC-11 | View adjustment history and reports | Manager | FR-26, FR-04 |
| UC-12 | Manage users and roles | Manager | FR-05 |
| UC-13 | Define products, locations and suppliers | Purchasing Officer (products, suppliers), Warehouse Staff (locations) | FR-06, FR-09, FR-10 |
| UC-14 | Set minimum level and lead time | Purchasing Officer | FR-10, FR-11 |
| UC-15 | Review reorder suggestions | Purchasing Officer | FR-27, FR-28, FR-29 |
| UC-16 | Convert to purchase request | Purchasing Officer | FR-30 |
| UC-17 | Update request status | Purchasing Officer | FR-30, FR-31 |

---

## UC-01 Log in

- **Actor:** Warehouse Staff, Purchasing Officer, Manager
- **Requirements:** FR-01, FR-02, FR-03
- **Precondition:** The user has an account and at least one role.

**Main flow**
1. The user opens the login page.
2. The user enters a username and password.
3. The system checks the credentials.
4. The system opens the home page and shows only the menu items allowed for the user's role.

**Alternative flows**
- 3a. The username or password is wrong: the system shows an error and stays on the login page.
- 4a. The user tries to open a page they are not authorized for by typing its address: the system denies access.

---

## UC-02 Search products and locations

- **Actor:** Warehouse Staff
- **Requirements:** FR-07, FR-08, NFR-01
- **Precondition:** Common precondition.

**Main flow**
1. The user opens the product list.
2. The user searches by stock code, model name, colour or category.
3. The system lists the matching products with their locations (cabinet / drawer).
4. The user selects a product; the system shows the product detail.

**Alternative flows**
- 2a. **Find product by barcode («extend»):** the user scans the stock code with a barcode reader or types it; the system opens that product's detail page directly.
- 2a1. No product has the scanned stock code: the system shows a "product not found" message.
- 3a. No product matches the search: the system shows an empty list.

---

## UC-03 Record goods receipt

- **Actor:** Warehouse Staff
- **Requirements:** FR-12, FR-15, FR-17
- **Precondition:** Common precondition; the product and its supplier are defined.

**Main flow**
1. The user opens the goods receipt screen and selects (or scans) the product.
2. The user enters the delivery note number, the quantity on the note and the quantity actually counted.
3. The system validates the input.
4. The system adds the counted quantity to stock and records the movement with the user and date.

**Alternative flows**
- 3a. The delivery note number is empty or a quantity is zero/negative: the system shows an error and nothing is saved.
- 3b. The quantity on the note differs from the counted quantity and no explanation is given: the system asks for an explanation.
- 4a. Another user changed the same product's stock at the same time: the system rolls back the operation and asks the user to try again.

---

## UC-04 Record stock issue

- **Actor:** Warehouse Staff
- **Requirements:** FR-13, FR-16, FR-21
- **Precondition:** Common precondition; the product is defined.

**Main flow**
1. The user opens the stock issue screen and selects (or scans) the product.
2. The user enters the quantity and selects the issue type: wholesale, retail, sample, waste/damage or return to manufacturer.
3. The system checks that the quantity does not exceed the available quantity.
4. The system reduces the stock and records the movement.

**Alternative flows**
- 3a. **Show reservations holding the stock («extend»):** the requested quantity is more than the available quantity and part of the stock is reserved. The system rejects the issue and shows the active reservations that hold the stock (customer, quantity, delivery date).
- 3b. The quantity is zero/negative or no issue type is selected: the system shows an error.

---

## UC-05 Transfer stock

- **Actor:** Warehouse Staff
- **Requirements:** FR-14
- **Precondition:** Common precondition; the target location is defined.

**Main flow**
1. The user selects the product.
2. The user selects the target location (cabinet / drawer).
3. The system updates the product's location and records the transfer. The stock quantity does not change.

**Alternative flows**
- 2a. The target location is the same as the current location: the system shows an error.

---

## UC-06 Create reservation

- **Actor:** Warehouse Staff
- **Requirements:** FR-18, FR-19
- **Precondition:** Common precondition; the product is defined.

**Main flow**
1. The user selects "New reservation" on the reservation screen.
2. The user enters the customer (company) name, product, quantity and delivery date; optionally marks that a deposit was received and adds a note.
3. The system validates the input and checks that the available quantity is enough.
4. The system saves the reservation with status "Active" and increases the product's reserved quantity.
5. On the product detail page, the on-hand quantity stays the same; the reserved quantity increases and the available quantity decreases.

**Alternative flows**
- 3a. The customer name is empty, the quantity is zero/negative or the delivery date is missing: the system shows an error and no reservation is created.
- 3b. The available quantity is not enough: the system shows "not enough available stock" and no reservation is created (B-10).

---

## UC-07 Deliver / cancel reservation

- **Actor:** Warehouse Staff
- **Requirements:** FR-20
- **Precondition:** Common precondition; the reservation is "Active".

**Main flow (deliver)**
1. The user selects a reservation from the list and chooses "Deliver".
2. In one transaction, the system releases the reserved quantity and records a wholesale issue for the same quantity.
3. The system sets the reservation's status to "Delivered".

**Alternative flows**
- 1a. **Cancel:** the user chooses "Cancel". The system releases the reserved quantity and sets the status to "Cancelled". The on-hand quantity does not change.
- 1b. The reservation is already delivered or cancelled: the system rejects the operation.
- 2a. A stock operation fails: the system rolls back all steps; the reservation stays "Active".

---

## UC-08 Count stock

- **Actor:** Warehouse Staff
- **Requirements:** FR-22, FR-23
- **Precondition:** Common precondition.

**Main flow**
1. On the stock count screen, the user starts a count for all products, selected products or a location.
2. The system opens a count line for each product and saves the current recorded quantity. The lines are in "Counting" state.
3. The user enters the quantity actually counted for each product.
4. The system calculates and shows the difference (counted − recorded).

**Alternative flows**
- 1a. No product is selected: the system shows an error.
- 3a. The entered quantity is negative: the system shows an error.
- 4a. **Recount:** for a product with a difference, the user requests a recount. The system clears the entered quantity; the product is counted again and the flow returns to step 3.
- 4b. The difference is zero: no adjustment is needed and the use case ends.

---

## UC-09 Propose adjustment

- **Actor:** Warehouse Staff
- **Requirements:** FR-24
- **Precondition:** The count line is in "Counting" state and has a non-zero difference.

**Main flow**
1. The user selects "Propose adjustment" for a line with a difference.
2. The user selects a reason: sample, entry error, loss, damage or other. An explanation can be added.
3. The system checks that a reason is selected.
4. The system moves the line to "Pending" state. Stock does not change yet.

**Alternative flows**
- 3a. No reason is selected: the system shows an error and the proposal is not saved (B-13).
- 3b. "Other" is selected but no explanation is written: the system asks for an explanation.
- 1a. The line is already "Pending", "Approved" or "Rejected": the system rejects the operation.

---

## UC-10 Approve / reject difference

- **Actor:** Manager
- **Requirements:** FR-25, FR-04
- **Precondition:** The user has the Manager role; at least one line is "Pending".

**Main flow (approve)**
1. The Manager opens the pending differences screen.
2. For each line, the system shows the product, recorded and counted quantity, difference, reason and the person who proposed it.
3. The Manager approves a line.
4. The system applies the difference (+ or −) to stock, moves the line to "Approved" and records the approver and date.
5. The stock change is written to the audit log.

**Alternative flows**
- 3a. **Reject:** the Manager rejects the line. The system moves it to "Rejected"; stock does not change.
- 3b. The line is already approved or rejected: the system rejects the operation; the difference is never applied twice.
- 4a. After the adjustment, the on-hand quantity would be lower than the reserved quantity: the system rejects the approval and shows a stock error.
- 1a. The user is not a Manager: the system denies access to the screen.

---

## UC-11 View adjustment history and reports

- **Actor:** Manager
- **Requirements:** FR-26, FR-04
- **Precondition:** The user has the Manager role.

**Main flow**
1. The Manager opens the adjustment history screen.
2. The system lists all proposed, approved and rejected adjustments with date, product, recorded quantity, counted quantity, difference, reason, proposer and approver.
3. The Manager can also open the audit log to see every stock-changing operation (who, when, what).

**Alternative flows**
- 2a. There are no adjustments yet: the system shows an empty list.

---

## UC-12 Manage users and roles

- **Actor:** Manager
- **Requirements:** FR-05 (optional)
- **Precondition:** The user has the Manager role.

**Main flow**
1. The Manager opens the user management screen.
2. The Manager adds a new user or selects an existing one.
3. The Manager assigns one or more roles or deactivates the user.
4. The system saves the change.

**Alternative flows**
- 2a. The username already exists: the system shows an error.

---

## UC-13 Define products, locations and suppliers

- **Actors:** Purchasing Officer (products and suppliers), Warehouse Staff (locations, because they place the goods in the drawers; decision 2 below)
- **Requirements:** FR-06, FR-09, FR-10
- **Precondition:** Common precondition.

**Main flow**
1. The user opens the product, location or supplier screen (the screens shown depend on the user's role).
2. The user adds a new record or edits an existing one (product: stock code, model name, colour, category, unit, default supplier and location; location: cabinet and drawer; supplier: name, contact details and lead time).
3. The system validates and saves the record.

**Alternative flows**
- 3a. A product with the same stock code exists: the system shows an error.
- 3b. The same cabinet and drawer are already defined: the system shows an error.
- 3c. A required field is empty: the system shows an error.

---

## UC-14 Set minimum level and lead time

- **Actor:** Purchasing Officer
- **Requirements:** FR-10, FR-11
- **Precondition:** The product and supplier are defined.

**Main flow**
1. On the product edit screen, the user enters the minimum stock level.
2. On the supplier edit screen, the user enters the lead time (business days).
3. The system saves the values; reorder suggestions are calculated with them.

**Alternative flows**
- 1a. The minimum level is left as 0: the product is not monitored for reorder suggestions.
- 2a. The lead time is less than 1: the system shows an error.

---

## UC-15 Review reorder suggestions

- **Actor:** Purchasing Officer
- **Requirements:** FR-27, FR-28, FR-29
- **Precondition:** Common precondition.

**Main flow**
1. When a product's available quantity falls below its minimum level, the system creates a reorder suggestion automatically.
2. The suggested quantity is: minimum level + (average daily issue × lead time) − available quantity.
3. The user opens the reorder suggestions screen.
4. The system lists the open suggestions grouped by supplier.

**Alternative flows**
- 1a. The product already has an open suggestion or is in a draft/sent request: no new suggestion is created.
- 4a. There are no open suggestions: the system shows an empty list.

---

## UC-16 Convert to purchase request

- **Actor:** Purchasing Officer
- **Requirements:** FR-30
- **Precondition:** At least one open reorder suggestion exists.

**Main flow**
1. The user selects one or more suggestions of the same supplier.
2. The user can change the suggested quantities.
3. The system checks the quantities and the supplier.
4. The system creates a purchase request with status "Draft" and marks the suggestions as "Converted".

**Alternative flows**
- 1a. No suggestion is selected: the system shows an error.
- 3a. The selected suggestions belong to different suppliers: the system shows an error and no request is created.
- 3b. A quantity is less than 1 or not a number: the system shows an error and nothing is saved.

---

## UC-17 Update request status

- **Actor:** Purchasing Officer
- **Requirements:** FR-30, FR-31 (optional)
- **Precondition:** A purchase request exists.

**Main flow**
1. The user selects a request from the purchase requests screen.
2. The user updates its status: Draft → Sent → Received.
3. The system checks that the transition is allowed and saves the new status.

**Alternative flows**
- 2a. The user cancels the request: a Draft or Sent request becomes "Cancelled".
- 3a. A transition that is not allowed is requested (for example, cancelling a received request): the system shows an error.
- 3b. (Optional, FR-31) When the request becomes "Received", the goods receipt screen opens pre-filled with the request quantities.

---

## Decisions

The team agreed on these points on 20 December 2026. They match the code and the Requirements Document (decisions D-02 – D-04).

1. **Reservations (UC-06, UC-07) are handled by the Warehouse Staff,** because reservations are made at the counter together with stock issues.
2. **Products and suppliers are defined by the Purchasing Officer; locations are defined by the Warehouse Staff** (UC-13), who places the goods in the drawers.
3. **Partial delivery is not supported.** A reservation is delivered in one step; for a partial delivery the reservation is cancelled and a new one is created for the rest.
