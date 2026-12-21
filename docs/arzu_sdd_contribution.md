# Software Design Document – Contribution: Users, Roles and Audit Log

**Author:** Arzu · **Module:** `accounts` · **Requirements:** FR-01 – FR-05

This file contains Arzu's sections of the Software Design Document (SDD). The section numbers follow the SDD outline given in the course (Software Design Documentation lecture), in the same way as the other team members' contributions. The Observer pattern, in which the audit log takes part, is described in full in Elif's contribution (`elif_sdd_contribution.md`), so it is only referenced here.

---

## 4.1 Data Design

### Database tables

| Table (Django model) | Fields | Relationships |
|---|---|---|
| `audit_logs` (`AuditLog`) | `action_type` (receipt / issue / transfer / adjustment / reversal / reservation), `description`, `created_at` | `user` → `User` (many-to-one, PROTECT, may be empty); `product` → `catalog.Product` (many-to-one, PROTECT) |
| `auth_user` (Django `User`) | `username`, `password` (hash), `is_active`, `is_superuser` | `groups` → `Group` (many-to-many) |
| `auth_group` (Django `Group`) | `name`: Warehouse Staff, Purchasing Officer, Manager | – |

The full schema of all modules is shown in `diagrams/er_diagram.png`. Besides the Django tables, the role assignment uses Django's join table `auth_user_groups` (`user_id` → `auth_user`, `group_id` → `auth_group`).

Design decisions:

- **Roles are Django groups, not a table of our own.** The three roles of the requirements (FR-02) are stored as `Group` records, and a user's roles are the many-to-many relation `user.groups`. A user can therefore have more than one role (B-01, TC-ARZ-05), and the Django admin page can assign roles without extra code (FR-05, optional).
- **Roles are created by a data migration.** `0001_create_roles` creates the groups when the database is set up, so every installation has the same roles. They were first created with Turkish names and renamed to English in `0002_rename_roles_to_english`, because a migration that has already been applied must not change.
- **The action types follow the stock movement types.** `action_type` has the same values as Pelin's movement types plus `reservation`, so every stock-changing operation (FR-04) has a matching record type.
- **The user may be empty.** The stock and reservation services accept `user=None`, so a stock change can be published without a user, and the audit record must still be written. The audit log screen shows "-" for these records.
- **`PROTECT` on user and product:** a user or product that has audit records cannot be deleted, so the log never loses who did what to which product.
- **Newest first:** the model's default ordering is `-created_at`, so the log always reads from the latest operation.

---

## 4.2 Component Design

### Components

| Component | Responsibility |
|---|---|
| `roles.py` – role names, `has_role()` | The three role names in one place, and the single rule that decides whether a user has a role. A Manager (and a superuser) has every role's access. |
| `role_required` (`decorators.py`) | Protects a view: a user who is not logged in goes to the login page; a logged-in user without the role gets a 403 error (FR-03). Used by every module's views. |
| `roles` context processor (`context_processors.py`) | Gives every template `is_warehouse`, `is_purchasing` and `is_manager`, so the menu shows only the items the user may open. |
| `AuditLog` (model) | Stores one record per stock-changing operation (FR-04). |
| `AuditLogListener` (`listeners.py`) | Observer: turns every `StockChangedEvent` into an audit record with user, action, product and the new quantities. |
| `seed_users` (management command) | Creates the four demo users with their roles; safe to run more than once. |
| `views.py`, `urls.py` | Login and logout (Django's `LoginView` / `LogoutView` with our template), the audit log list, and the home page. |

### Interfaces and dependencies

```
inventory.StockService (Pelin) ──publishes──> StockChangedEvent ──> StockEventPublisher
    StockEventPublisher ──notifies──> AuditLogListener ──creates──> AuditLog
AuditLog ──references──> catalog.Product (Sevde), User
catalog, inventory, reservations, counts, replenishment views ──protected by──> role_required
role_required, roles context processor ──use──> has_role
base.html menu ──reads──> is_warehouse / is_purchasing / is_manager
home view ──uses──> replenishment.DashboardService (Elif)
```

- **One rule, three users.** `role_required`, the context processor and the views all ask `has_role()`. The rule "a Manager can open everything" is written once, so the menu and the server check always agree.
- **The listener subscribes when Django starts** (`accounts/apps.py`, `ready()`). The stock module does not import `accounts`; see Elif's Observer section.
- **`role_required` builds on Django's `login_required`**, so the login redirect, including the `?next=` address that brings the user back after login, is Django's own tested code.

### Class diagram

`diagrams/arzu_class_diagram.png` shows the accounts classes and the classes they use from Django and from the other modules. `AuditLogListener` is the observer; Pelin's `StockEventPublisher` is the subject.

![Accounts module class diagram](diagrams/arzu_class_diagram.png)

### Layers inside the module

| Layer | Files | Rule |
|---|---|---|
| Presentation | `views.py`, `urls.py`, templates, `context_processors.py` | Login screen, audit log list, menu flags. |
| Access control | `roles.py`, `decorators.py` | The role rule and its use on views. |
| Business logic | `listeners.py`, `management/commands/seed_users.py` | Writes audit records; creates demo users. |
| Data | `models.py`, `migrations/` | The audit log table and the role groups. |

---

## 4.3 User Interface Design

| Screen | Actor | Main interaction |
|---|---|---|
| Login | All actors | Username and password. A wrong entry shows one message, "Invalid username or password.", and stays on the page. After login the user goes to the home page, or back to the page they tried to open. |
| Role-based menu | All actors | The top bar shows only the user's own items: Products for Warehouse Staff and the Purchasing Officer; Locations, Stock operations, Reservations and Stock counts for Warehouse Staff; Suppliers, Reorder suggestions and Purchase requests for the Purchasing Officer; Pending differences, Adjustment history and Audit log for the Manager. A user with two roles sees both sets. The username and a Log out button are on the right. |
| Audit log | Manager | The latest 200 records, newest first: date, user, action, product stock code and the quantities after the change. |

The login flow is described in the use case descriptions (UC-01). User and role management (UC-12, FR-05) is optional and is done through the Django admin page.

---

## 5. Dynamic System Design

- **Sequence diagram:** `diagrams/arzu_login_sequence.png` – login and authorization. Login checks the username and the hashed password. Authorization runs on the server for every protected page: a user without the required role gets 403, even if they type the address directly (FR-03).

![Login and authorization sequence](diagrams/arzu_login_sequence.png)

---

## Design Pattern: Observer

The audit log is one of the two observers of stock changes. The whole pattern (subject, event, publisher and both observers) is described in **Elif's Observer section** (`elif_sdd_contribution.md`).

The accounts module's part: `AuditLogListener` is a concrete observer. It subscribes in `accounts/apps.py` and writes one `AuditLog` record for every event. The publisher ignores a second subscription of the same listener class, so records are not written twice even if Django calls `ready()` again (TC-ARZ-08).

---

## SOLID Principles

### Single Responsibility Principle

**Principle:** A class should have only one reason to change.

**Application:** authorization is split into small parts that each change for one reason:

| Part | Its single responsibility | It changes when… |
|---|---|---|
| `has_role()` | Decide whether a user has a role | the role rules change (for example, a new role with extra access) |
| `role_required` | Protect a view and answer an unauthorized request | the response to unauthorized users changes (for example, a custom 403 page) |
| `roles` context processor | Tell the templates which menu items to show | the menu needs a new flag |
| `AuditLogListener` | Turn a stock event into an audit record | the content of the audit record changes |

```python
# accounts/roles.py – the rule is written once
def has_role(user, *roles):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    allowed = set(roles) | {MANAGER}
    return user.groups.filter(name__in=allowed).exists()

# accounts/decorators.py – the decorator only decides what happens when the rule says no
def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not has_role(request.user, *roles):
                raise PermissionDenied
            return view_func(request, *args, **kwargs)
        return login_required(wrapper)
    return decorator
```

If the role rule changes (for example, "a Manager can no longer do warehouse work"), only `has_role()` changes. The decorator, the menu and every view protected with `@role_required` keep working without any change.

**Benefits:** the rule "a Manager has every role's access" lives only in `has_role()`, and both the server check and the menu use it, so a user never sees a menu item they cannot open, and the other way round. The rule is tested on its own (TC-ARZ-05, TC-ARZ-15), and the decorator through the screens (TC-ARZ-04, TC-ARZ-14). The other four team members protect their views with one line, `@role_required(...)`, without knowing how roles are stored.

---

## 7. Error Handling and Recovery

| Error | Raised when | What the user sees |
|---|---|---|
| Login form error | The username or password is wrong | "Invalid username or password." on the login page (TC-ARZ-03) |
| Redirect to login | A user who is not logged in opens any page | The login page; after login, the page they asked for (TC-ARZ-11) |
| `PermissionDenied` (403) | A logged-in user opens a page their roles do not allow | 403 Forbidden (TC-ARZ-04) |
| 405 Method Not Allowed | Logout is requested with GET | Nothing changes; the user stays logged in (TC-ARZ-13) |
| `ProtectedError` | Someone tries to delete a user or product that has audit records | The deletion is refused (Django admin shows why) |

- **Audit record and stock change together:** the audit record is written inside the stock transaction. If it cannot be written, the stock change is rolled back too, so no stock change is left without its record (see Elif's Observer section).
- **Repeatable setup:** `seed_users` uses `get_or_create` and resets the demo users' passwords and roles, so running it again repairs the demo data instead of failing (TC-ARZ-10).

---

## 8. Security Design

Pelin's section "8. Security Design (all modules)" lists the rules that apply to every module. This section describes how the login and authorization mechanisms behind those rules work.

- **Password hashing (FR-01):** passwords are stored only as salted hashes made by Django's default hasher (PBKDF2 with SHA-256); the plain password is never stored (TC-ARZ-01). The demo command sets passwords with `set_password()`, so demo users are hashed in the same way. Django's password validators (minimum length, common passwords, only numbers, similar to the username) are switched on for passwords set through Django's password forms.
- **Login is required everywhere:** every view is protected by `login_required` or `role_required`; the only page open without login is the login page itself (TC-ARZ-11, TC-SEV-07).
- **403 for missing roles:** the check runs on the server for every request, so typing an address does not get around the hidden menu items (UC-01, alternative flow 4a; TC-ARZ-04, TC-SEV-08, TC-BUS-14, TC-ELF-17).
- **No hint on a failed login:** the error message does not say whether the username or the password was wrong.
- **Logout only by POST:** the Log out button is a form, and a GET request returns 405 (TC-ARZ-13). A link or image on another site cannot log the user out.
- **CSRF:** Django's CSRF middleware is on, and the login and logout forms carry a CSRF token, like every other form in the project.
- **The audit log is read-only and visible only to the Manager:** there is no screen to change or delete records, and the model is not registered in the Django admin. Records are written only by the server, from stock events.

**Limitation:** `SECRET_KEY` is written in `settings.py` and `DEBUG` is on. These are development settings for the course demo; for a real installation the key would be read from an environment variable and `DEBUG` turned off.

---

## 10. Quality Attributes

- **Security:** see section 8; authorization is checked on the server for every request.
- **Testability:** 15 tests (TC-ARZ-01 – TC-ARZ-15): 7 unit tests for password hashing, roles, audit records and demo users, and 8 integration tests for login, logout, redirects, 403 and the audit log screen.
- **Maintainability:** the role names are defined once in `roles.py`; the other modules import them, so renaming a role is one change (as the move from Turkish to English names showed).
- **Reliability:** every stock change has exactly one audit record, written in the same transaction; a second subscription is ignored (TC-ARZ-08).
- **Usability:** each user sees only their own menu items; the demo users are created with one command (`python manage.py seed_users`).
- **Performance (limitation):** `has_role()` runs one small query per check, so a page runs three for the menu flags. With a handful of users and three roles this is not noticeable.
