# Week 3 — Listings & Keyword Search (CM Sprint 3)

**Sprint goal:** Sellers can create, edit, and manage listings safely under concurrent edits, and buyers can browse,
filter, and keyword-search their campus marketplace in the UI.

| | |
|---|---|
| Epic | E3 Listings & keyword search |
| Estimated effort | ~55 hours (45 points + learning time) |
| Release at end | `v0.3.0` |
| Spec sections | §5.2, §6.1, §6.3, §7.2 (Catalog/Listings/Search), §11.1 |

---

## Concept primers

| Concept | What you should be able to explain | Read more |
|---|---|---|
| Domain services | thin views, logic in services, why it helps testing and reuse | — |
| State machines | explicit allowed transitions; table-driven tests | — |
| Database constraints | CHECK, UNIQUE, partial unique indexes; app validation vs DB enforcement | postgresql.org/docs "Constraints" |
| Transactions & isolation | atomicity; READ COMMITTED; what can go wrong with concurrent edits | postgresql.org/docs "Transaction Isolation" |
| Optimistic concurrency | version columns, conditional UPDATE, 409 vs 428, ETag/If-Match | MDN "If-Match", "ETag" |
| Soft delete | why keep rows; filtering everywhere | — |
| Pagination | offset vs cursor; why cursor is stable under inserts | DRF CursorPagination docs |
| Indexes | B-tree, composite index column order, partial indexes, `EXPLAIN ANALYZE` | use-the-index-luke.com |
| Full-text search | tsvector, tsquery, stemming, weights, GIN index, ranking | postgresql.org/docs "Full Text Search" |
| React data fetching | TanStack Query queries/mutations, cache keys, invalidation | tanstack.com/query |
| URL as state | search params for filters (shareable, back button works) | reactrouter.com |
| Forms & money | entering dollars, storing cents, why not floats | — |
| Accessibility | labels, focus, keyboard nav, contrast | web.dev/accessibility |

---

## Tickets

| ID | Type | Summary | Pts | Labels |
|---|---|---|---|---|
| S3-01 | Story | Categories model, seed, and API | 2 | backend |
| S3-02 | Story | Create and view listings | 5 | backend |
| S3-03 | Story | Edit listing with optimistic concurrency | 5 | backend |
| S3-04 | Story | Listing status state machine | 5 | backend |
| S3-05 | Story | Soft delete and 'my listings' | 3 | backend |
| S3-06 | Story | Browse with filters, sorting, and cursor pagination | 5 | backend, database |
| S3-07 | Story | Keyword search with PostgreSQL full-text search | 5 | backend, database, search |
| S3-08 | Story | Frontend marketplace page: browse, search, filters | 5 | frontend |
| S3-09 | Story | Frontend listing create/edit/detail and status controls | 8 | frontend |
| S3-10 | Task | Development seed data (200 demo listings) | 2 | backend, data |
| | | **Total** | **45** | |

### Acceptance criteria

**S3-01 — Categories model, seed, and API** (2 pts · spec: SPEC §6.1)
- [ ] Category model with 12 seeded slugs; GET /categories returns active ones ordered

**S3-02 — Create and view listings** (5 pts · spec: SPEC §5.2, §7.2)
- [ ] POST /listings validates title, description, category, condition, price; campus copied from seller
- [ ] GET /listings/{id} returns detail with is_owner flag; other campus → 404
- [ ] DB CHECK constraints for price, condition, status (tested by bypassing the serializer)

**S3-03 — Edit listing with optimistic concurrency** (5 pts · spec: SPEC §5.2)
- [ ] PATCH requires If-Match; missing → 428, stale → 409 VERSION_CONFLICT with current_version
- [ ] Conditional UPDATE … WHERE version = ?; version increments
- [ ] Non-owner → 403; concurrency test: two edits with same version → one 409

**S3-04 — Listing status state machine** (5 pts · spec: SPEC §5.2)
- [ ] POST /listings/{id}/status enforces the transition table; invalid → 409 INVALID_TRANSITION
- [ ] Seller only; expected_version required
- [ ] Table-driven tests for every allowed and forbidden transition

**S3-05 — Soft delete and 'my listings'** (3 pts · spec: SPEC §5.2)
- [ ] DELETE sets deleted_at (owner or staff, If-Match); deleted listings 404 for others
- [ ] GET /me/listings shows all own listings with status and deleted flag

**S3-06 — Browse with filters, sorting, and cursor pagination** (5 pts · spec: SPEC §7.1, §6.3)
- [ ] GET /listings filters: category, condition (multi), price range, include_pending; sorts NEWEST/PRICE_ASC/PRICE_DESC
- [ ] Cursor pagination with stable ordering (created_at, id)
- [ ] Indexes added with EXPLAIN ANALYZE before/after saved in the PR

**S3-07 — Keyword search with PostgreSQL full-text search** (5 pts · spec: SPEC §11.1)
- [ ] search_vector (weighted title/category/description) updated in the same transaction as edits
- [ ] GIN index; GET /search?q=&mode=keyword uses websearch_to_tsquery + ts_rank_cd with all filters
- [ ] Tests: stemming ('chairs' finds 'chair'), filters apply, sold/deleted excluded

**S3-08 — Frontend marketplace page: browse, search, filters** (5 pts · spec: SPEC §7.2)
- [ ] Search box, filter panel, sort, result cards, infinite scroll or 'load more'
- [ ] Filters reflected in the URL (shareable); loading, empty, and error states
- [ ] Accessible labels and keyboard navigation

**S3-09 — Frontend listing create/edit/detail and status controls** (8 pts · spec: SPEC §5.2)
- [ ] Create/edit form (RHF + Zod) with price entered in dollars, sent as cents
- [ ] Detail page with seller summary; owner sees status controls and edit/delete
- [ ] 409 conflict shows 'this listing changed' with reload option
- [ ] Component tests for form validation and conflict handling

**S3-10 — Development seed data (200 demo listings)** (2 pts · spec: SPEC §16.2)
- [ ] make seed creates demo users and ~200 varied listings in Demo University
- [ ] Idempotent (re-running doesn't duplicate)

---

## Build order (slices)

| Day | Slices |
|---|---|
| 1 | S3-01 categories → S3-02 create/view listing (+ DB constraints) |
| 2 | S3-03 edit with If-Match → S3-04 status state machine |
| 3 | S3-05 soft delete & my listings → S3-10 seed data → S3-06 browse/filters/pagination + EXPLAIN |
| 4 | S3-07 full-text search |
| 5 | S3-08 marketplace page (browse, search, filters in URL) |
| 6 | S3-09 listing form, detail, status controls, conflict UI |
| 7 | Buffer · demo · retro · `v0.3.0` · refine Week 4 |

---

## Break-it exercises

1. **Lost update:** open the same listing edit form in two tabs, save both. *Predict* which save wins without versioning,
   then see the 409 with versioning.
2. **Bypass validation:** insert a negative price directly in `psql`. The CHECK constraint stops it — explain why the
   serializer alone isn't enough.
3. **Illegal transition:** call the status endpoint to move a deleted listing to SOLD, or SOLD → PENDING. Read the error.
4. **Slow query:** drop the browse index, load 10,000 rows, compare `EXPLAIN ANALYZE` output (Seq Scan vs Index Scan).
5. **Pagination drift:** page through results with offset pagination while inserting new listings; see duplicates/skips.
   Repeat with cursor pagination.
6. **Search miss:** search "chairs" vs "chair" vs "chiar" — explain which match (stemming) and which don't (typos) and
   what Week 6 vector search might fix.

---

## Explain-back quiz

1. Trace `PATCH /listings/{id}` from URL to database, naming the view, serializer, and service.
2. What problem does the `version` column solve? What does the client do on 409?
3. Why return 428 when `If-Match` is missing?
4. Why do we enforce rules with both application checks and database constraints?
5. Why is cursor pagination preferred for a feed that changes often?
6. What is a GIN index and why does full-text search need one?
7. Why are title words weighted higher than description words?
8. How do you decide which columns go into a composite index, and in what order?
9. Why is the listing's campus copied from the seller instead of sent by the client?
10. How does TanStack Query know to refetch the listing after you edit it?

---

## Sprint review demo script
Create a listing → edit it → trigger a conflict from two tabs → mark PENDING → SOLD (disappears from browse) → relist.
Search with filters and share the URL. Show an `EXPLAIN ANALYZE` before/after an index.

## Exit criteria
- [ ] All Week 3 tickets Done; `v0.3.0` tagged
- [ ] Quiz, journal, retro complete
