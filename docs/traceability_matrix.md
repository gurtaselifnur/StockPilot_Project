# Requirements Traceability Matrix

Shows which tests verify each requirement. This section belongs to the Requirements Document.

**Status:** compiled from the GitHub branches on 18 December 2026. It must be updated as new tests are added.

**Test ID prefixes:** TC-ARZ (Arzu), TC-SEV (Sevde), TC-PEL (Pelin), TC-BUS (Buse), TC-ELF (Elif)

**Abbreviations:** U = unit test, I = integration test, P = performance test, M = manual check (during the demo)

## Functional requirements

| Requirement | Short description | Tests | Status |
|---|---|---|---|
| FR-01 | Log in and log out | TC-ARZ-01 (U), TC-ARZ-03 (I) | ✅ |
| FR-02 | Three roles; a user can have more than one role | TC-ARZ-05 (U) | ✅ |
| FR-03 | Role-based authorization | TC-ARZ-04 (I) | ✅ |
| FR-04 | Audit log for every stock-changing operation | – | ⏳ Arzu (audit log observer) |
| FR-05 | User and role management (optional) | – | Optional |
| FR-06 | Product record, unique stock code | TC-SEV-01 (U), TC-SEV-03 (U), TC-SEV-04 (I) | ✅ |
| FR-07 | Product search | TC-SEV-04 (I) | ✅ |
| FR-08 | Find by barcode / stock code | TC-SEV-04 (I), TC-SEV-05 (I) | ✅ |
| FR-09 | Locations (cabinet / drawer) | TC-SEV-09 (I), TC-SEV-10 (U), TC-SEV-11 (I) | ✅ |
| FR-10 | Supplier record and lead time | TC-SEV-12 (U), TC-SEV-13 (I) | ✅ |
| FR-11 | Minimum stock level | TC-SEV-02 (U) | ✅ |
| FR-12 | Goods receipt | – | ⏳ Pelin |
| FR-13 | Stock issue and issue types | – | ⏳ Pelin |
| FR-14 | Transfer | – | ⏳ Pelin |
| FR-15 | Stock changes only through movements | – | ⏳ Pelin |
| FR-16 | No issue above the available quantity | TC-BUS-02 (U) | ✅ (Pelin's issue test should also be added) |
| FR-17 | Consistency under concurrent operations | – | ⏳ Pelin |
| FR-18 | Create reservation | TC-BUS-01 (U), TC-BUS-05 (U) | ✅ |
| FR-19 | On hand / reserved / available | TC-BUS-01 (U) | ✅ |
| FR-20 | Delivery becomes a sale; cancellation releases stock | TC-BUS-03 (U), TC-BUS-04 (U) | ✅ |
| FR-21 | Reserved stock cannot be sold; holding reservations are shown | TC-BUS-02 (U) | ✅ |
| FR-22 | Stock count, difference calculated automatically | TC-BUS-06 (U) | ✅ |
| FR-23 | Recount | TC-BUS-10 (U) | ✅ |
| FR-24 | No adjustment without a reason | TC-BUS-07 (U) | ✅ |
| FR-25 | Adjustment applied only after Manager approval | TC-BUS-08 (U), TC-BUS-09 (U) | ✅ |
| FR-26 | Adjustment history | TC-BUS-11 (U) | ✅ |
| FR-27 | Suggestion when stock falls below minimum | TC-ELF-05, 06, 07, 08 (U) | ✅ (automatic trigger test to be added) |
| FR-28 | Suggested quantity formula | TC-ELF-01, 02, 03, 04, 09 (U) | ✅ |
| FR-29 | Suggestions grouped by supplier | TC-ELF-10 (U), TC-ELF-13 (U) | ✅ |
| FR-30 | Convert suggestion to request; request statuses | TC-ELF-11, 12, 13, 14, 15 (U) | ✅ |
| FR-31 | Goods receipt from a received request (optional) | – | Optional |
| FR-32 | Dashboard summary (optional) | – | Optional |

## Non-functional requirements

| Requirement | Short description | Tests | Status |
|---|---|---|---|
| NFR-01 | Search in 3000 records under 1 second | TC-SEV-06 (P) | ✅ |
| NFR-02 | Transactions and optimistic locking | – | ⏳ Pelin |
| NFR-03 | Server-side input validation | TC-BUS-05, TC-BUS-07, TC-ELF-12, TC-SEV-02 (U) | ✅ |
| NFR-04 | A stock movement in at most 3 steps | – | M (demo) |
| NFR-05 | Movement and adjustment records cannot be deleted | – | ⏳ Pelin |
| NFR-06 | User interface language: English (revised from Turkish per the course requirement) | – | M (demo) |

## Planned integration tests (Buse)

To be added after Pelin's `StockService` is merged into develop:

| Test | Scenario | Requirements |
|---|---|---|
| TC-BUS-12 (I) | A product has 10 units, 8 are reserved; an issue of 5 units is rejected (B-10) | FR-16, FR-21 |
| TC-BUS-13 (I) | When a count difference is approved, the real balance changes and an audit log entry is created | FR-25, FR-04 |

## Notes

- TC-ELF tests are on Elif's `feature/replenishment` branch; they reach develop when PR #4 is merged.
- The requirement mapping of TC-ARZ tests is based on their descriptions; Arzu should confirm it. There is no test numbered TC-ARZ-02.
- There are no tests yet on Pelin's `feature/inventory` branch (FR-12 – FR-17, NFR-02, NFR-05).
