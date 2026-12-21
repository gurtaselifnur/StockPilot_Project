# StockPilot

StockPilot is a web application for a small retailer or wholesaler. It records daily stock movements, corrects differences between recorded and actual stock with a reason, and suggests purchase orders before stock runs out.

Software Design Patterns course project. Requirements come from the project brief and an industry visit to Arar Toka, a shop that sells shoe and bag accessories (interview on 9 December 2026, follow-up call on 14 December 2026). 

## Documents

All project deliverables are in `docs/`:

| Deliverable | File |
| --- | --- |
| Requirements document (SRS) | `docs/StockPilot Requirements Document.docx` |
| Stakeholder findings | `docs/StockPilot Stakeholder Interview.docx`, `docs/Industry Visit Summary - Arar Toka.docx` |
| Design document (architecture, UML, design patterns) | `docs/StockPilot Design Document.pdf` (and `.docx`) |
| Use cases | `docs/use_case_descriptions.md` |
| UML and other diagrams | `docs/diagrams/` |
| Test report | `docs/test_report.pdf` |
| Traceability matrix | `docs/traceability_matrix.md` |
| AI usage log | `docs/StockPilot_AI_Usage_Log.pdf` |

The `*_sdd_contribution.md` files are each member's original sections of the design document.

## Features

| Module | What it does | Requirements | Design pattern |
| --- | --- | --- | --- |
| `accounts` | Login, roles, role-based menu, audit log | FR-01 – FR-04 (FR-05 through Django admin) | Observer (audit log listener) |
| `catalog` | Products, locations, suppliers, search, barcode / stock code lookup | FR-06 – FR-11 | Repository |
| `inventory` | Goods receipt, issue, transfer, stock balance, movement history | FR-12 – FR-17 | Factory |
| `reservations`, `counts` | Reservations, stock counts, difference approval | FR-18 – FR-26 | State |
| `replenishment` | Reorder suggestions and purchase requests | FR-27 – FR-32 | Strategy, Observer |

## Requirements

- Python 3.10 or newer (tested with 3.13 and 3.14)
- Git
- No separate database server is needed; the project uses SQLite.

All Python packages are listed in `requirements.txt` (Django 5.2).

## Installation

```bash
git clone https://github.com/gurtaselifnur/StockPilot_Project.git
cd StockPilot_Project
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

On Windows, use `python` instead of `python3`.

## Database setup

```bash
python manage.py migrate
```

This creates `db.sqlite3` in the project folder with all tables and the three user roles. The database file is not stored in Git.

## Sample data

```bash
python manage.py seed_users      # sample users (see below)
python manage.py seed_catalog    # 12 locations, 5 suppliers, 30 products
```

Both commands can be run more than once.

### Sample users

All sample users have the password **`Demo.2026`**.

| Username | Role | Can do |
| --- | --- | --- |
| `warehouse1` | Warehouse Staff | Goods receipt, issue, transfer, reservations, stock counts |
| `purchasing1` | Purchasing Officer | Suppliers, reorder suggestions, purchase requests |
| `manager1` | Manager | Everything, including difference approval and the audit log |
| `multirole1` | Warehouse Staff + Purchasing Officer | Both roles (one person doing all stock work, as in the interviewed business) |

To create your own administrator account:

```bash
python manage.py createsuperuser
```

## Running the application

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000 in a browser and log in with one of the sample users. Stop the server with `Ctrl + C`.

## Running the tests

```bash
python manage.py test                  # all tests
python manage.py test inventory        # one module
```

All tests should pass. Test IDs (for example `TC-PEL-04`) are written in each test's description and link the test to a requirement.

## Usage flow

1. **Log in** as `manager1`. The menu shows the pages allowed for the user's roles. The home page shows a summary for the user's roles: products below their minimum level, open reservations, open reorder suggestions and purchase requests, and (for the Manager) differences waiting for approval.
2. **Products:** add a product, choose its location and find it by stock code.
3. **Stock operations:** open a product and use the buttons at the bottom of the page.
   - *Goods receipt:* enter the quantity on the delivery note and the counted quantity. If they differ, a note is required.
   - *Issue:* choose the issue type (wholesale, retail, sample, damage, return). Reserved stock cannot be issued.
   - *Transfer:* move the product to another location.

   The stock panel shows the on-hand, reserved and available quantities and the movement history.
4. **Audit log:** log in as `manager1` and open *Audit log* in the menu. Every stock change is listed with the user, date and time, and action. Other roles get a 403 error on this page.
5. **Reservations and stock counts:** under *Reservations*, reserve stock for a customer, then try to sell the reserved stock (it is rejected). Under *Stock counts*, start a count, enter the counted quantity and propose an adjustment with a reason. A Manager approves or rejects it under *Pending differences*; all decisions are listed under *Adjustment history*.
6. **Replenishment:** when the available quantity falls below the minimum, a reorder suggestion is created automatically (*Reorder suggestions*). A Purchasing Officer turns suggestions into a purchase request (*Purchase requests*). When a request is marked *Received*, each line has a *Goods receipt* link that opens the receipt form with the delivery note quantity already filled in (visible to users who also have the Warehouse Staff role, e.g. `multirole1` or `manager1`).

   Demo tip: the sample products have no stock yet, so all of them appear as critical on the home page. To see an automatic suggestion, first receive more than the minimum level for a product, then issue enough to fall below it.

## Project structure

```
stockpilot/      settings and main URL configuration
accounts/        login, roles, audit log
catalog/         products, locations, suppliers
inventory/       stock movements and balances
reservations/    reservations
counts/          stock counts and difference approval
replenishment/   reorder suggestions and purchase requests
templates/       shared page layout (base.html)
static/          CSS
docs/            project documents (see Documents above) and diagrams
```

Each module follows the same layers: `models.py` (data), `repositories.py` or the ORM (data access), `services.py` (business rules), `views.py` and `templates/` (screens), `tests/`.

## Git workflow

- `main`: final, submitted version
- `develop`: integration branch; all features are merged here first
- `feature/<module>`: one branch per piece of work, for example `feature/inventory`
- `fix/<topic>`: small fixes

Rules:

1. Create your branch from the latest `develop`.
2. Commit in small steps. Message format: `<module>: <what changed>`, for example `inventory: add concurrency test`.
3. Before opening a pull request, pull `develop` into your branch, resolve conflicts and run all tests.
4. Open a pull request into `develop` and fill in the template.
5. Code review ring: Arzu → Sevde → Pelin → Buse → Elif → Arzu (each person reviews the next person's pull requests).
6. Merge only after the reviewer approves. Never revert a merged pull request without asking the team; fix forward with a new commit.

## Team

| Member | Module | Document |
| --- | --- | --- |
| Arzu Bingül | Accounts, roles, audit log | Test report |
| Sevde Elmas | Catalog: products, locations, suppliers | Industry visit summary, design document |
| Pelin Başıbüyük | Inventory: stock movements and balances | README, Git workflow |
| Busenaz Erdoğan | Reservations, counts, difference approval | Requirements document, use cases |
| Elif Nur Gürtaş | Replenishment and purchasing | AI usage log, presentation |
