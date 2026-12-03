# ADR-002: One list access helper for owners and recipients

## Status
Accepted (2026-12-02)

## Context
Today ownership is checked in about 15 places. Pages and list routes filter on `TodoList.user_id == user_id` (`routes/pages.py`, `routes/todo_lists.py`), and todo routes go through `_verify_list_access` (`routes/todos.py`). With sharing, every read path has to admit recipients and every change path has to keep refusing them (PRD FR3). A user who is neither owner nor recipient must get the same answer as for a list or task that does not exist, which is 404 (PRD FR3, NFR Security). The PRD left two questions open: how access is checked, and what status a recipient's refused change gets.

## Decision
1. **One helper decides access.** Add a single function, for example `get_list_access(db, list_id, user_id)`, in a shared module (placement is the plan's call). It loads the `TodoList` and returns it together with the user's role on it: `owner` when `TodoList.user_id == user_id`, `recipient` when a `ListShare` row (ADR-001) links that list to `recipient_id == user_id`, otherwise `None`. It replaces `_verify_list_access` and the per-route single-list ownership filters. Read routes (list page, `GET /api/lists/{id}`, todo search, `GET /api/todos/{id}`) accept either role. Every change route requires `owner`. Queries over a user's own lists, such as the sidebar list and `reorder_lists`, keep filtering on `TodoList.user_id`, because they deal only with owned lists.
2. **Refusal status.** No role (a non-recipient) answers 404 for lists and tasks, as the PRD requires. A recipient attempting a change answers 403. Recipients can already see the list, so a 404 would hide nothing, and 403 matches the existing `error.html` and HTMX toast path.

## Consequences
- Each route's rule becomes one line ("needs owner" or "needs owner or recipient"), so the NFR Security tests can cover every route against one rule.
- Changing a foreign task's answer from today's 403 to 404 (PRD FR3, GAP-D08) happens inside the helper's callers and existing tests that assert 403 for a foreign task change.
- Refused changes never show in the UI, because recipients get no change controls (FR3). Only hand-crafted requests reach the 403.
- The `pages.py` routes still read the cookie by hand (CLAUDE.md Conventions). The helper takes a `user_id`, so it works with both auth styles.

**Reversal**: two-way door. It is a code-only change with no stored data, so going back to per-route filters means editing the call sites.

## Alternatives Considered
1. **FastAPI dependency (`Depends(require_list_role(...))`)** – rejected for now: todo routes resolve the list from the todo first, so a dependency would need a second variant keyed by todo id. A plain function covers both call shapes. The plan may still wrap the helper in a dependency.
2. **Refuse recipients with 404** – rejected: it hides nothing from someone who can see the list, and it makes a refused change look like a missing task in the error toast.
3. **Floor option – extend the existing per-route filters with an `OR EXISTS (share)` clause each, keeping `_verify_list_access` owner-only** – rejected: it repeats the access rule in about 15 places, where one missed or mistyped filter is a silent authorization bug (ADR-001 names the `user_id` / `recipient_id` slip). The helper buys a single place to test and review.

## Implementation Notes
- Add the helper and its tests first. Then move each route over and add a recipient test and a non-recipient test for it (PRD NFR Security).
- The helper loads the list itself, so a stray share row pointing at a missing list grants nothing (ADR-001).

## Project Compliance
Keeps the HTML-over-the-wire error convention: `error.html` with 403/404 for `TemplateResponse` routes, and a bare `Response` where the route already returns one (`docs/decisions-discovered.md` Error convention). It refines the Still Current "Authorization – per-user ownership checked in every route", which no longer holds once lists can be shared.

## References
- `docs/specs/let-people-share-their-lists/prd.md` (FR3, FR4, NFR Security, Open Questions)
- ADR-001 (share storage)
- `docs/requirements-discovered.md` RULE-D02, RULE-D03, GAP-D08
