# Requirements Traceability Matrix

Shows which tests verify each requirement. This section belongs to the Requirements Document.

**Status:** compiled from the `develop` branch on 20 December 2026 and updated for `feature/reservations-fr21` (86 tests, all passing). Every test ID below is written in the test's description in the code.

**Test ID prefixes:** TC-ARZ (Arzu), TC-SEV (Sevde), TC-PEL (Pelin), TC-BUS (Buse), TC-ELF (Elif)

**Abbreviations:** U = unit test, I = integration test (through the screens or with the real services), P = performance test, M = manual check (during the demo)

## Functional requirements

| Requirement | Short description | Tests | Status |
|---|---|---|---|
| FR-01 | Log in and log out | TC-ARZ-01 (U), TC-ARZ-03, 11, 12, 13 (I) | ✅ |
| FR-02 | Three roles; a user can have more than one role | TC-ARZ-05, 09, 15 (U), TC-SEV-09 (I) | ✅ |
| FR-03 | Role-based authorization | TC-ARZ-04, 07, 14 (I), TC-SEV-07, 08 (I), TC-BUS-14 (I), TC-ELF-17, 28, 33 (I) | ✅ |
| FR-04 | Audit log for every stock-changing operation | TC-ARZ-02, 08 (U), TC-ARZ-06, 07 (I), TC-BUS-13 (I) | ✅ |
| FR-05 | User and role management (optional) | – | Optional: done through the Django admin page, M (demo) |
| FR-06 | Product record, unique stock code | TC-SEV-01, 03 (U), TC-SEV-04 (I) | ✅ |
| FR-07 | Product search | TC-SEV-04, 09 (I) | ✅ |
| FR-08 | Find by barcode / stock code | TC-SEV-04, 05 (I) | ✅ |
| FR-09 | Locations (cabinet / drawer) | TC-SEV-10 (U), TC-SEV-09, 11 (I) | ✅ |
| FR-10 | Supplier record and lead time | TC-SEV-12 (U), TC-SEV-13 (I) | ✅ |
| FR-11 | Minimum stock level | TC-SEV-02 (U) | ✅ |
| FR-12 | Goods receipt | TC-PEL-01, 02 (U), TC-PEL-06 (I) | ✅ |
| FR-13 | Stock issue and issue types | TC-PEL-03 (U), TC-PEL-07 (I), TC-BUS-15 (I, wholesale issue) | ✅ |
| FR-14 | Transfer | – | ⚠️ No automated test yet (Pelin); M (demo) |
| FR-15 | Stock changes only through movements | TC-PEL-06 (I) | ✅ |
| FR-16 | No issue above the available quantity | TC-PEL-03, TC-BUS-02 (U), TC-PEL-07, TC-BUS-12 (I) | ✅ |
| FR-17 | Consistency under concurrent operations | TC-PEL-04 (U) | ✅ |
| FR-18 | Create reservation | TC-BUS-01, 05 (U), TC-BUS-12 (I) | ✅ |
| FR-19 | On hand / reserved / available | TC-BUS-01 (U), TC-BUS-16, 18 (I) | ✅ |
| FR-20 | Delivery becomes a sale; cancellation releases stock | TC-BUS-03, 04 (U), TC-BUS-15 (I) | ✅ |
| FR-21 | Reserved stock cannot be sold; holding reservations are shown | TC-BUS-02 (U), TC-BUS-12, 16, 17 (I) | ✅ |
| FR-22 | Stock count, difference calculated automatically | TC-BUS-06 (U), TC-BUS-13 (I) | ✅ |
| FR-23 | Recount | TC-BUS-10 (U) | ✅ |
| FR-24 | No adjustment without a reason | TC-BUS-07 (U), TC-BUS-13 (I) | ✅ |
| FR-25 | Adjustment applied only after Manager approval | TC-BUS-08, 09 (U), TC-BUS-13, 14 (I) | ✅ |
| FR-26 | Adjustment history | TC-BUS-11 (U) | ✅ |
| FR-27 | Suggestion when stock falls below minimum | TC-ELF-02, 08, 09, 10, 24 (U), TC-ELF-04, 25 (I) | ✅ |
| FR-28 | Suggested quantity formula | TC-ELF-01, 03, 06, 07, 11, 22, 23 (U) | ✅ |
| FR-29 | Suggestions grouped by supplier | TC-ELF-12, 15 (U), TC-ELF-18 (I) | ✅ |
| FR-30 | Convert suggestion to request; request statuses | TC-ELF-05, 13, 14, 15, 16 (U), TC-ELF-19, 20, 21 (I) | ✅ |
| FR-31 | Goods receipt from a received request (optional) | TC-ELF-29, 30 (I) | ✅ |
| FR-32 | Dashboard summary (optional) | TC-ELF-26, 27, 31, 32 (U), TC-ELF-28, 33 (I) | ✅ |

## Non-functional requirements

| Requirement | Short description | Tests | Status |
|---|---|---|---|
| NFR-01 | Search in 3000 records under 1 second | TC-SEV-06 (P) | ✅ |
| NFR-02 | Transactions and optimistic locking | TC-PEL-04 (U) | ✅ |
| NFR-03 | Server-side input validation | TC-SEV-02, 12, TC-PEL-02, TC-BUS-05, 07, TC-ELF-14 (U), TC-ELF-20 (I) | ✅ |
| NFR-04 | A stock movement in at most 3 steps | – | M (demo) |
| NFR-05 | Movement and adjustment records cannot be deleted | TC-PEL-05 (U) | ✅ |
| NFR-06 | User interface language: English (revised from Turkish per the course requirement) | – | M (demo) |

## Summary

- 30 of 32 functional requirements have at least one automated test. FR-05 is optional and is shown in the demo through the Django admin page.
- FR-14 (transfer) is the only required function without an automated test.
- 4 of 6 non-functional requirements have automated tests; NFR-04 and NFR-06 are checked by hand in the demo.

## Notes

- TC-ARZ-10 (running `seed_users` twice creates no duplicate users) checks the demo data command and is not linked to a requirement.
- Test types follow the test descriptions where they say so; otherwise a test that goes through the screens or uses the real services is counted as an integration test.
- When a new test is added, its ID and requirement should be written in the test description and added to this table.
