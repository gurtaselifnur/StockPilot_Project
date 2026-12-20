# Software Design Document – Contribution: Master Data (Catalog)

**Author:** Sevde · **Module:** `catalog` · **Requirements:** FR-06 – FR-11, NFR-01

This file contains Sevde's sections of the Software Design Document (SDD). The section numbers follow the SDD outline given in the course (Software Design Documentation lecture), in the same way as the other team members' contributions.

---

## 4.1 Data Design

### Database tables

| Table (Django model) | Fields | Relationships |
|---|---|---|
| `catalog_location` (`Location`) | `cabinet`, `drawer` | – |
| `catalog_supplier` (`Supplier`) | `name` (unique), `contact_info`, `lead_time_days` (business days, at least 1) | – |
| `catalog_product` (`Product`) | `stock_code` (unique), `model_name` (indexed), `color`, `category` (shoe_accessory / bag_accessory), `unit` (pair / piece), `min_stock_level` (not negative), `created_at`, `updated_at` | `default_supplier` → `Supplier` (many-to-one, PROTECT); `location` → `Location` (many-to-one, PROTECT) |

The full schema of all modules is shown in `diagrams/er_diagram.png`.

![ER diagram](diagrams/er_diagram.png)

Design decisions:

- **Unique cabinet and drawer:** a `UniqueConstraint` on (`cabinet`, `drawer`) prevents the same drawer from being defined twice, so each product points to exactly one physical place (FR-09).
- **`PROTECT` on supplier and location:** a supplier or location that is still used by a product cannot be deleted, so no product loses its supplier or place.
- **Indexes for search (NFR-01):** `stock_code` is unique, so the database creates an index for it; `model_name` has `db_index=True`. These are the two fields searched most often.
- **Categories and colors from the interview:** the two categories (shoe accessories and bag accessories) and the default unit "pair" come from the stakeholder interview. Color is free text because the business sometimes uses colors other than the four basic ones.
- **Catalog is the base of the other modules:** stock balances, movements, reservations, count lines, reorder suggestions and the audit log all reference `Product`. The lead time stored in `Supplier` is used by Elif's reorder formula (FR-28), and the location is changed by Pelin's transfer (FR-14).

---

## 4.2 Component Design

### Components

| Component | Responsibility |
|---|---|
| `Product`, `Location`, `Supplier` (models) | Store master data and declare the field rules (unique, minimum values). |
| `ProductRepository` | All database access for products: find by ID, find by stock code (FR-08), search with paging (FR-07), check whether a stock code exists, list colors, validate and save. |
| `LocationRepository` | List locations (with product counts), find by ID, validate and save. |
| `SupplierRepository` | List suppliers (with product counts), find by ID, validate and save. |
| `ProductForm`, `LocationForm`, `SupplierForm` | Read and validate the screen input. `ProductForm` trims the stock code, converts it to upper case and asks the repository whether it is already used. |
| `catalog/views.py` | Screens. Check the role, call the forms and repositories, render the templates. |

### Interfaces and dependencies

```
views ──uses──> ProductForm / LocationForm / SupplierForm
views ──uses──> ProductRepository / LocationRepository / SupplierRepository ──uses──> Django ORM
ProductForm ──uses──> ProductRepository.stock_code_exists()
views ──protected by──> accounts.role_required (Arzu)
product detail page ──includes──> inventory/stock_panel.html (Pelin)
inventory, reservations, counts, replenishment, accounts ──reference──> catalog.Product
```

### Layers inside the module

| Layer | Files | Rule |
|---|---|---|
| Presentation | `views.py`, `forms.py`, templates | No queries; reads input, calls repositories, shows the result. |
| Data access | `repositories.py` | The only place in the module that builds queries. |
| Data | `models.py` | Fields and constraints. |

---

## 4.3 User Interface Design

| Screen | Actor | Main interaction |
|---|---|---|
| Product list and search | Warehouse Staff, Purchasing Officer | A barcode / stock code box (focused when the page opens, so a scanner can be used at once) and a search box with category and color filters. The table shows stock code, model, color, category, **location**, supplier and minimum level, 25 products per page. |
| Product detail | Warehouse Staff, Purchasing Officer | Product data; Pelin's stock panel (on hand, reserved, available, movement history and stock operation buttons) is included on this page. |
| New / edit product | Purchasing Officer | Form with all product fields; an error is shown next to the stock code if it is already used. |
| Locations | Warehouse Staff | Add a cabinet / drawer; the list shows how many products are kept in each place. |
| Suppliers | Purchasing Officer | List with lead time and product count; add and edit suppliers. |

The Manager can open all of these screens (FR-02). The interaction flow is described in the use case descriptions (UC-02).

---

## 5. Dynamic System Design

- **Sequence diagram:** `diagrams/product_search_sequence.png` – searching products and finding a product by scanned barcode or typed stock code, including the role check and the calls to `ProductRepository`.

![Product search sequence](diagrams/product_search_sequence.png)

---

## Design Pattern: Repository

### Problem

Every catalog screen needs data: the product list searches by several fields with paging, the barcode lookup finds one product by stock code, the product form must check that a stock code is not used yet, and the location and supplier lists need product counts.

If each view wrote its own queries, the same rules would be repeated in many places. For example, "a stock code is compared without case and without spaces" would have to be written in the lookup, the form and the search; "load the location and supplier together with the product" would be forgotten in some views, which makes the list slower with 3,000 products. Changing a query later would mean finding and changing every copy.

### Why the Repository pattern?

The Repository pattern places all data access for one kind of object behind a class whose methods describe *what* is needed in the language of the business (`get_by_stock_code`, `search`, `stock_code_exists`), not *how* it is fetched. The rest of the code works with this class as if it were a collection of products and does not build queries itself.

Django's ORM already hides SQL, but it does not group the business's queries in one place. The repository adds that missing layer: each query rule is written once, and screens, forms and tests use the same method.

### Where is it used?

| Role in the pattern | Class | Responsibility |
|---|---|---|
| Repository | `ProductRepository` (`catalog/repositories.py`) | Product queries: `get_by_id`, `get_by_stock_code`, `search`, `stock_code_exists`, `list_colors`, `save`. |
| Repository | `LocationRepository`, `SupplierRepository` | List with product counts, `get_by_id`, `save`. |
| Client | `catalog/views.py`, `ProductForm` | Call repository methods; contain no queries. |
| Data source | Django ORM and the `catalog_*` tables | Used only inside the repositories. |

```python
# catalog/repositories.py
class ProductRepository:
    def _base_queryset(self):
        return Product.objects.select_related("location", "default_supplier")

    def get_by_stock_code(self, stock_code):
        """Finds one product by a scanned or typed stock code (FR-08)."""
        if not stock_code:
            return None
        return self._base_queryset().filter(stock_code__iexact=stock_code.strip()).first()

# catalog/views.py – the view asks the repository, it does not build a query
product = product_repo.get_by_stock_code(code)
```

### What did it bring?

- **One place for each rule.** Case-insensitive stock code matching, loading location and supplier in the same query (`select_related`) and the search fields are written once in the repository.
- **Validation cannot be skipped.** Every `save()` calls `full_clean()` before writing, so the unique stock code, the non-negative minimum level and the minimum lead time are checked even when a record is saved without a form (TC-SEV-01, TC-SEV-02, TC-SEV-10, TC-SEV-12).
- **Performance in one place.** The search used for the 3,000-product test (TC-SEV-06, NFR-01) is a single method; if it needs to be made faster, only that method changes.
- **Readable screens.** The views read like the use case: check the role, read the input, ask the repository, show the result.

**Limitation:** the views create the repositories as module-level objects instead of receiving them from outside. This is enough for this project, because the tests run against a test database; if the data source had to be replaced in tests, the repositories could be passed into the views in the same way Buse's services receive the stock service.

---

## SOLID Principles

### Single Responsibility Principle

**Principle:** A class should have only one reason to change.

**Application:** in the catalog module, the work around a product is split into classes that each change for one reason:

| Class | Its single responsibility | It changes when… |
|---|---|---|
| `Product` (model) | Describe the product data and its constraints | a field is added or a constraint changes |
| `ProductRepository` | Fetch and save products | a query or the way data is stored changes |
| `ProductForm` | Read and validate screen input | the form fields or input rules change |
| `product_lookup` (view) | Handle the barcode lookup request and choose the response | the screen flow changes |

```python
# catalog/forms.py – the form validates input; the query stays in the repository
def clean_stock_code(self):
    code = self.cleaned_data["stock_code"].strip().upper()
    if ProductRepository().stock_code_exists(code, exclude_id=self.instance.pk):
        raise forms.ValidationError("This stock code is already used by another product.")
    return code
```

**Benefits:** a change in how a stock code is compared is made only in the repository and affects the form, the lookup and the search at the same time; a change in the screen layout does not touch any query. Each part is tested on its own: the repository in the unit tests (TC-SEV-01, TC-SEV-02, TC-SEV-10, TC-SEV-12) and the screens in the integration tests (TC-SEV-04, TC-SEV-05, TC-SEV-11, TC-SEV-13).

---

## 7. Error Handling and Recovery

| Error | Raised when | Example message |
|---|---|---|
| Form validation error | The stock code is already used, a required field is empty, the minimum level is negative, the lead time is less than 1 | "This stock code is already used by another product." |
| `ValidationError` from `full_clean()` | A record that breaks a model rule is saved without a form | "This cabinet and drawer already exist." |
| Product not found (lookup) | No product has the scanned or typed stock code | "No product found with stock code '…'." |
| `Http404` | A product or supplier ID in the address does not exist | "Product not found." |

- **Where errors are handled:** forms show their errors next to the field; the lookup shows a message and returns to the product list, so the user can scan again at once.
- **No broken references:** suppliers and locations in use cannot be deleted (`PROTECT`).

---

## 8. Security Design

- **Authorization:** every catalog screen uses Arzu's `role_required` check (FR-03). Warehouse Staff can search products and manage locations; only the Purchasing Officer can add or edit products and suppliers; the Manager can do everything. Users who are not logged in are sent to the login page (TC-SEV-07); a logged-in user without the role gets a 403 error (TC-SEV-08).
- **Server-side validation:** all input is validated on the server by the forms and again by `full_clean()` in the repositories (NFR-03).
- **Queries:** the repositories build queries through the Django ORM, which passes user input as parameters, so search text cannot change the query (SQL injection).

---

## 10. Quality Attributes

- **Performance (NFR-01):** search over 3,000 products returns in under one second (TC-SEV-06), thanks to indexes on the stock code and model name, `select_related` for location and supplier, and paging of 25 products per page.
- **Maintainability:** all queries of the module are in `repositories.py`; screens and forms do not change when a query changes (Single Responsibility).
- **Testability:** 13 tests (TC-SEV-01 – TC-SEV-13) cover validation, search, lookup, authorization, locations and suppliers.
- **Usability:** the barcode box is focused when the page opens, so a product can be found with one scan.
