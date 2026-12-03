# Refuse recipient changes

**Plan**: docs/specs/let-people-share-their-lists/plan.json
**Story-ID**: S02

## Feature Overview and Goal

**Intent**: A list the owner shares stays the owner's to change: the server, not the hidden buttons, guarantees that a recipient reads the owner's current list and can never alter it, and that a stranger cannot tell the list or its tasks exist.

**Expected Outcomes**:

- [OC01] A recipient's attempt to change a shared list or any of its tasks, however the request is sent, is refused and leaves the database unchanged.
- [OC02] A user who is neither owner nor recipient gets the answer for a missing list or task from every list, task, search and page route, and never a 403.
- [OC03] The owner of a shared list keeps every change they had before sharing.


## Required Context

- `docs/specs/let-people-share-their-lists/prd.md#fr3-read-only-shared-list` – the refusal and non-recipient criteria, including the 404 that replaces today's 403 for a foreign task.
- `docs/specs/let-people-share-their-lists/prd.md#non-functional-requirements` – the two Security rows this story proves route by route.
- `docs/adrs/ADR-002-list-access-check.md#decision` – owner-only change routes, 403 for a recipient, 404 for anyone else.
- `docs/requirements-discovered.md` – RULE-D03 and GAP-D08 (the foreign-todo 403 this story replaces), RULE-D05 (list reorder skips ids the user does not own).


## Acceptance Scenarios

- **S01 [OC01] A recipient's todo changes are refused**
  - **Given** `b@example.com` is a recipient of owner `a@example.com`'s list "Groceries", which holds open tasks "Milk" (position 0) and "Bread" (position 1)
  - **When** `b@example.com` sends a create of "Eggs", an edit of "Milk" to "Hacked", a completion toggle of "Milk", a delete of "Milk", and a move of "Milk" to position 1
  - **Then** each answers 403, and the list, its tasks (titles, completion, positions) and its shares are exactly as before

- **S02 [OC01] A recipient's list edit and delete are refused**
  - **Given** the same shared list
  - **When** `b@example.com` sends an edit of the list's name to "Hacked" and a delete of the list
  - **Then** both answer 403, and the list, its tasks and its shares are exactly as before

- **S03 [OC01] The refusal comes before validation**
  - **Given** the same shared list
  - **When** `b@example.com` sends a todo create with an empty title, a todo edit with an empty title, and a list edit with an empty name
  - **Then** each answers 403 and not the validation message, and nothing changes

- **S04 [OC01] A recipient cannot reorder a shared list through the list reorder**
  - **Given** `b@example.com` owns lists "Home" (position 0) and "Work" (position 1) and is a recipient of `a@example.com`'s "Groceries" (position 0 on a's side)
  - **When** `b@example.com` posts a list reorder naming "Work", "Groceries", "Home"
  - **Then** "Work" is at position 0 and "Home" at position 2 as today, "Groceries" keeps its position, and no other row changes
  - ASSUMPTION: the reorder skips the shared list silently with the same status as for any id the user does not own (RULE-D05) instead of answering 403, because the shared decision "List access helper" keeps `reorder_lists` on owner-filtered queries – a requirement that a refused list id fail the whole request changes this.

- **S05 [OC02] A stranger gets the missing-list answer from every list route**
  - **Given** `d@example.com` is neither owner nor recipient of `a@example.com`'s shared list "Groceries" or of a's unshared list "Secrets"
  - **When** `d@example.com` requests the list's page, its list fragment, a list edit and a list delete, once for each of the two lists and once for a list id that does not exist
  - **Then** the answers for the existing lists equal the answer for the nonexistent id in status, body and redirect target (the page redirects to `/app`; the others answer 404, with "List not found" where a body exists); no list changes

- **S06 [OC02] A stranger gets the missing-task answer from every todo route**
  - **Given** the same two lists, each with a task
  - **When** `d@example.com` searches the list, creates a task in it, and fetches, edits, toggles, deletes and reorders one of its tasks, for each list and for a list or task id that does not exist
  - **Then** the answers for the existing lists and tasks equal those for the nonexistent ids in status and body (404, "List not found" for search and create, "Todo not found" for the task routes where a body exists; `delete_todo` and `reorder_todo` answer an empty-body 404 for both), none answers 403, and nothing changes

- **S07 [OC03] The owner of a shared list can still change it**
  - **Given** `a@example.com` owns "Groceries", shared with `b@example.com`
  - **When** `a@example.com` creates, edits, toggles, reorders and deletes a task, edits the list, and deletes the list
  - **Then** each succeeds as it did before the list was shared, with the same status and effect


## Structural Criteria

- **SC01** Every route in `routes/todos.py` and `routes/todo_lists.py` that resolves one list, or a todo's list, goes through `get_list_access` (the shared decision "List access helper"), and `_verify_list_access` no longer exists.
- **SC02** The refusal mapping (no role gives 404, recipient gives 403) is written once in `src/app/core/access.py`, so the two route modules contain no 403 of their own.
- **SC03** Route coverage is checked, not remembered: a test fails when a route under `/api/lists`, `/api/todos` or `/app/lists` is in neither the route table the access tests run nor its exempt list.


## Scope & Boundaries

### Work Areas
- `src/app/core/access.py`: the refusal mapping beside `get_list_access`.
- `src/app/routes/todos.py`: `create_todo`, `update_todo`, `toggle_todo`, `delete_todo`, `reorder_todo` resolve through the helper; `_verify_list_access` removed.
- `src/app/routes/todo_lists.py`: `update_list`, `delete_list` resolve through the helper.
- `tests/test_route_access.py` (new): the route table, the recipient, stranger and owner tests, the coverage guard.
- `tests/test_todos.py`: `test_cannot_modify_other_users_todo` changes from 403 to 404.

### What We're NOT Doing
- Moving `create_list`, `get_lists` and `reorder_lists` onto the helper – they have no list to resolve or query only the user's own lists (shared decision "List access helper"). Their only change here is S04's proof.
- Any template, JavaScript or CSS change – story S01 already hides every change control from a recipient, so only hand-crafted requests reach these refusals.
- Refusal tests for the share router (non-owner listing or removing recipients, Leave) – story S03 owns them, and story S01 the share-creation refusals. They are exempt from SC03's table.
- Reshaping any route's error response: a route that returns `partials/error.html` keeps doing so, and `delete_todo`, `reorder_todo` and `delete_list` keep their bare `Response`, as the Conventions record for HTMX 4xx handling.
- Editing `docs/requirements-discovered.md` – its RULE-D02, RULE-D03 and GAP-D08 are discovered records, not this story's deliverable.


## Architecture Decision

**Approach**: Each of the seven change routes calls `get_list_access` and requires role `"owner"`; a shared mapping in `src/app/core/access.py` turns "no role" into 404 and "recipient" into 403 (ADR-002). A todo route first loads the todo, and a missing todo and an inaccessible one answer identically.
**Why this over the floor**: the floor is leaving these routes on owner-only filters, as story S01 leaves them. Those already change nothing for a recipient, but they answer a recipient on the list routes with 404 where ADR-002 and FR3 require 403, answer a foreign todo 403 where FR3 requires 404, and have no test proving either refusal route by route, which NFR Security demands.


## Constraints & Gotchas

- **Constraint**: in every change route the access check stays first, before body validation and before the first write, as today. S03 and the unchanged-database proofs depend on it.
- **Constraint**: a todo route answers a stranger with the todo's own "Todo not found" text, not "List not found" and not "Not authorized", because any other text tells a stranger that the todo exists.
- **Constraint**: the route table, the recipient tests and the stranger tests share one table (method, path template, form data, kind, group), and the SC03 guard reads the same table. Compare the stranger's answers against a nonexistent id's through the same table row.
- **Constraint**: `create_todo` and `toggle_todo` feed the list the helper returns to their `todo_item_with_oob.html` context, so the owner's path keeps rendering as before.
- **Gotcha**: the tests' `client` and `db_session` share one SQLAlchemy session, so "database unchanged" snapshots (rows of `todo_lists`, `todos`, `list_shares`) must call `db_session.expire_all()` before reading, or they compare cached objects.
- **Gotcha**: session switching follows `TestTodoAccess` in `tests/test_todos.py` (`create_session`, then `client.cookies.set("session_id", ...)`); page redirects need `follow_redirects=False`.


## Implementation Plan

### Implementation Tasks

- **TI01** The five todo change routes require the owner through the helper and the shared refusal mapping, and `_verify_list_access` is gone.
  - Reuses the owner-required refusal mapping story S01 adds to `src/app/core/access.py` for share creation (`sharedDecisions` "List access helper"), extending it only where these routes need more.
  - Writes the route table and the `tests/test_route_access.py` classes `TestRecipientChanges`, `TestStrangerRoutes` and `TestOwnerOfSharedList` for the todo group. A recipient's request on a todo route answers 403 today only by accident of the owner filter; the stranger's 404 is the red part.
  - **Verify**: `test_route_access#TestRecipientChanges::test_todo_changes_refused_database_unchanged`, `test_route_access#TestRecipientChanges::test_todo_refusal_precedes_validation`, `test_route_access#TestStrangerRoutes::test_todo_routes_answer_as_missing` and `test_route_access#TestOwnerOfSharedList::test_owner_todo_changes_still_work` – each route's status asserted, the stranger's answers equal to the nonexistent id's and never 403, the empty-title requests refused with 403, and the snapshot unchanged.
  - **SATISFIES**: S01, S03, S06, S07, SC01, SC02

- **TI02** `update_list` and `delete_list` require the owner through the helper and the same mapping.
  - Depends on TI01's table and mapping. A recipient's list edit or delete answers 403 (404 before this task); delete_list keeps its bare `Response`.
  - **Verify**: `test_route_access#TestRecipientChanges::test_list_edit_and_delete_refused_database_unchanged`, `test_route_access#TestRecipientChanges::test_list_refusal_precedes_validation`, `test_route_access#TestStrangerRoutes::test_list_routes_answer_as_missing` (page, list fragment, edit and delete) and `test_route_access#TestOwnerOfSharedList::test_owner_list_changes_still_work` – statuses, equality with the nonexistent id's answer, and the unchanged snapshot, the shares included.
  - **SATISFIES**: S02, S03, S05, S07, SC01

- **TI03** The list reorder leaves a shared list's position alone.
  - Expected to need no code change (`reorder_lists` filters on `TodoList.user_id`); the task is the proof.
  - **Verify**: `test_route_access#TestRecipientChanges::test_list_reorder_skips_shared_list` – the recipient's own lists reorder as asked, the shared list's position and every other row are unchanged.
  - **SATISFIES**: S04

- **TI04** A guard test fails for any list, todo or page route that the access tests do not cover.
  - Walks the app's routes under `/api/lists`, `/api/todos` and `/app/lists`; the exempt list names a reason per entry (own-list queries and creation: `GET /api/lists`, `POST /api/lists`, `POST /api/lists/reorder` with S04's proof; the share router: stories S01 and S03, exempted by its `/api/lists/{list_id}/shares` prefix so story S03's routes need no new entry).
  - **Verify**: `test_route_access#TestRouteCoverage::test_every_list_and_todo_route_is_covered_or_exempt` – passes on the tree, and fails when a route is removed from the table (checked once by hand, not committed).
  - **SATISFIES**: SC03

- **TI05** The whole suite passes with the one changed existing assertion, and the structural criteria hold.
  - **Verify**: `cmd: uv run pytest -x -q` – everything passes; `test_todos#TestTodoAccess::test_cannot_modify_other_users_todo` now expects 404, the only existing assertion this story changes.
  - **Verify**: `cmd: test -z "$(git grep --untracked -n '_verify_list_access' -- src tests)"` – no trace of the retired helper.
  - **Verify**: `cmd: test -z "$(git grep --untracked -n '403' -- src/app/routes/todos.py src/app/routes/todo_lists.py)"` – the mapping lives only in `access.py`.
  - **SATISFIES**: SC01, SC02

## Discovered Requirements

- **Title**: Story S01 already migrated the read routes and the foreign-todo answer. **Description**: `get_list_access` and `owner_refusal_status` exist in `src/app/core/access.py`; `GET /api/todos/{id}`, todo search, the list fragment and the list page already call `get_list_access`, and `tests/test_todos.py::test_cannot_access_other_users_todo` already expects 404 (S01 TI06). `_verify_list_access` in `routes/todos.py` still serves the create, edit, toggle, delete and reorder routes. The share routes answer a non-owner with "Not authorized" (403) and "List not found" (404). `tests/conftest.py` now offers `make_user`, `make_list`, `share_list`, `login_as` and `count_statements`. **Rationale**: this FIS was written before S01 ran. **Interpretation**: migrate only the change routes still on `_verify_list_access` (and the list edit/delete routes), reuse `owner_refusal_status` and the S01 fixtures, and keep the recipient-403 text consistent with the share routes ("Not authorized") unless a scenario here names other text; the routes S01 already migrated still get this story's NFR Security tests. **Traced from**: S01/TI06. **Date**: 2026-12-03.

## Implementation Observations

- ASSUMPTION: the recipient's 403 text is "Not authorized" and a stranger's todo-route 404 text is "Todo not found" (list routes "List not found"), through `refusal_message` in `src/app/core/access.py` – a scenario naming other refusal text would change it (follows the S01 Discovered Requirement).
- ASSUMPTION: S04's proof sends one `POST /api/lists/reorder` as recipient with the shared id in the middle and asserts the shared list keeps its position with 200 – a requirement that a refused id fail the whole request changes it.
- Falsifiability: before the route changes, 5 of the new tests failed (recipient list edit/delete answered 404, stranger todo edit answered 403); with the `toggle_todo` row removed from `ROUTES`, `TestRouteCoverage` failed naming `PATCH /api/todos/{todo_id}/toggle` (checked by hand, not committed).
- Tidies: removed the unused `TodoList` import in `routes/todos.py`; removed the unused sidebar `lists` query in `update_list`; `docs/KEY_DEVELOPMENT_COMMANDS.md` no longer states a stale test count (63).
- Reviewed: fresh reviewer (`--quick --fix --auto`) tried OC01-OC03, SC01-SC03 and found no failing claim; one LOW finding fixed (missing docstrings on four test helpers); two LOW Notes (unused query, stale test count) were fixed here as tidies. Nothing open.
