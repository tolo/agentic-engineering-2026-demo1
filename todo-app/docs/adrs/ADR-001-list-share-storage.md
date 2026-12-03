# ADR-001: Store list shares in a `list_shares` table

## Status
Accepted (2026-12-02)

## Context
Read-only list sharing (`docs/specs/let-people-share-their-lists/prd.md`) needs a way to record which registered users can read which list. At most one share may exist per list and recipient. A share ends when the list is deleted (FR4), when the owner removes the recipient (FR4), or when the recipient leaves (FR5). The "Shared with me" sidebar has to load in at most one extra query, open counts included (PRD NFR Performance).

The schema is built by `Base.metadata.create_all` with no migrations, and cascades run in the ORM because SQLite foreign keys are never enabled (`docs/ARCHITECTURE.md` Key Constraints). The project is a prototype for a handful of users with one SQLite file (`docs/PRODUCT.md` Proportionality).

## Decision
Add a new table `list_shares` with ORM model `ListShare` in `src/app/database.py`:

- `id`: UUID string primary key (`generate_uuid`), following the convention that every table has one (`docs/decisions-discovered.md` Data model shape).
- `list_id`: FK `todo_lists.id`, not null.
- `recipient_id`: FK `users.id`, not null. It is named `recipient_id`, not `user_id`, because `TodoList.user_id` already means the Owner (`docs/UBIQUITOUS_LANGUAGE.md`).
- `created_at`.
- `UniqueConstraint(list_id, recipient_id)` and an index on `recipient_id`.
- Relationships: `TodoList.shares` and `User.received_shares`, both `cascade="all, delete-orphan"`, plus `ListShare.todo_list` and `ListShare.recipient`.

Shares are deleted outright (hard delete), never soft-deleted.

## Consequences
- `create_all` adds the table to an existing `todo.db` and leaves the existing rows alone, so nobody has to recreate the database. The second-opinion probe checked this on a copy of `todo.db` with SQLAlchemy 2.0.44.
- The unique constraint enforces one share per list and recipient even though `PRAGMA foreign_keys` is off.
- Deleting a list, its owner, or the recipient removes the matching shares through the ORM cascades. `Query.delete()` bypasses those cascades. `src/` contains no bulk deletes today, and new code must not add one for lists or users.
- Sharing again after a removal inserts a fresh row, and nothing from the earlier share carries over (PRD Edge Cases).
- The "Shared with me" group is one query: shares joined to lists and owners, outer-joined to open todos, grouped by list.
- Two duplicate shares submitted at the same moment raise `IntegrityError`, which the global `SQLAlchemyError` handler (`src/app/main.py`) turns into a 500 fragment instead of "Already shared". The route checks for an existing share before inserting, and that covers normal use.
- Objection the decision was kept over: none. The second opinion supported the table and led to the `recipient_id` name, to the reversal cost stated below, and to the reason given for alternative 3.

**Reversal**: two-way door. `list_shares` is a leaf table, since no other table references it, so `DROP TABLE list_shares` or `ALTER TABLE ... ADD COLUMN` works in SQLite. Reversing it costs the existing shares, which owners would make again. Because reversal is cheap, no role or permission column is added now. Edit access is deferred (PRD Out of Scope).

## Alternatives Considered
1. **Generic `list_memberships` table holding the owner too, with a role column, replacing `TodoList.user_id`** – rejected: it rewrites every ownership filter and the reorder logic (`routes/todo_lists.py`, `routes/pages.py`) to support roles that the PRD defers.
2. **Model with a composite primary key `(list_id, recipient_id)` and no surrogate id** – rejected only to keep the codebase's UUID-primary-key convention. It would work, because leave and remove are both addressable by list and recipient.
3. **Floor option – extend `todo_lists` with a text or JSON column of recipient ids** – rejected: no uniqueness, no cascade, no indexed lookup for "Shared with me" (every list gets scanned), and remove or leave becomes a read-modify-write on a blob. It also changes a column on an existing table, which `create_all` cannot apply.

## Implementation Notes
- A route that removes a share by its `id` must first check that the requester owns the list, then filter on `ListShare.id == share_id AND ListShare.list_id == list_id`. Without that filter, the owner of one list could remove shares from another list by guessing its id. Addressing the share by list and recipient avoids the problem.
- The share route may catch `IntegrityError` and show "Already shared with <email>". That is a plan-level choice.
- The access helper (ADR-002) loads the `TodoList` itself and does not trust a share row on its own.

## Project Compliance
Follows the Still Current entries in `docs/decisions-discovered.md`: data model shape (UUID keys, timestamps), cascades in the ORM, `create_all` with no migrations. Adds no external service, process or job (`docs/PRODUCT.md` Proportionality).

## References
- `docs/specs/let-people-share-their-lists/prd.md` (FR1–FR5, Data Requirements, NFR Performance, Open Questions)
- ADR-002 (list access check)
- `docs/UBIQUITOUS_LANGUAGE.md` (Owner, Recipient, Share)
