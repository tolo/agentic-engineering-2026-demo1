# Share a list and read it

**Plan**: docs/specs/let-people-share-their-lists/plan.json
**Story-ID**: S01

## Feature Overview and Goal

**Intent**: A person who keeps a list someone else needs can let that registered user read the owner's current list in the app, so the owner stops pasting copies that go stale.

**Expected Outcomes**:

- [OC01] An owner shares one of their lists with a registered user by exact email, and every misuse of the dialog is refused with a clear message and no share.
- [OC02] The recipient finds the list under "Shared with me" and reads its current tasks, with search, and the page offers no way to change anything.
- [OC03] A user who is neither owner nor recipient cannot tell that the list or its tasks exist.


## Required Context

- `docs/specs/let-people-share-their-lists/prd.md#fr1-share-a-list` – the share dialog and its refusals, with their literal messages.
- `docs/specs/let-people-share-their-lists/prd.md#fr2-shared-with-me` – the sidebar group; its Leave action belongs to story S03.
- `docs/specs/let-people-share-their-lists/prd.md#fr3-read-only-shared-list` – the read-only view and the non-recipient answers.
- `docs/specs/let-people-share-their-lists/prd.md#non-functional-requirements` – the one-extra-query cap on the sidebar group.
- `docs/specs/let-people-share-their-lists/prd.md#edge-cases` – same-name lists from two owners, share/remove/share again.
- `docs/adrs/ADR-001-list-share-storage.md#decision` – the `list_shares` table, `ListShare` model, relationships and cascades.
- `docs/adrs/ADR-002-list-access-check.md#decision` – the access helper, the roles and the refusal statuses.


## Acceptance Scenarios

- **S01 [OC01,OC02] [runtime] Owner shares, recipient reads, owner's later change shows on reload**
  - **Given** owner `a@example.com` has a list "Groceries" with an open task "Milk", and `b@example.com` is registered
  - **When** the owner shares "Groceries" with `b@example.com`, then adds a task "Eggs"; `b@example.com` loads `/app`, opens "Groceries" from "Shared with me", searches "eg", and reloads the list
  - **Then** `b@example.com` sees the list with "Milk" and, after the reload, "Eggs"; the search returns only "Eggs"; no change control appears anywhere along the way

- **S02 [OC01] The share dialog shows the email field and the current recipients**
  - **Given** the owner views their own list that is already shared with `b@example.com`
  - **When** the owner opens the share dialog
  - **Then** it shows an email field and lists `b@example.com`; a list with no recipients shows the field and no recipient rows

- **S03 [OC01] Sharing with a registered user adds them as a recipient**
  - **Given** the owner views their list and `c@example.com` is registered and not yet a recipient
  - **When** the owner submits `c@example.com`
  - **Then** `c@example.com` is a recipient of that list and appears in the dialog's recipients

- **S04 [OC01] An unknown email is refused, case included**
  - **Given** `b@example.com` is registered
  - **When** the owner submits `nobody@example.com`, and then `B@example.com`
  - **Then** each time the dialog shows "No user with that email" and no share exists, while the email field still holds the typed email and the existing recipient rows stay listed, so the owner corrects it and retries (PRD User Flow 3)

- **S05 [OC01] An invalid email is refused with register's message**
  - **When** the owner submits `not-an-email`
  - **Then** the dialog shows "Invalid email format" (register's message) and no share exists

- **S06 [OC01] Sharing a list with its owner is refused**
  - **When** the owner submits their own email
  - **Then** the dialog shows "A list cannot be shared with its owner" and no share exists
  - ASSUMPTION: that wording is the author's, since the PRD fixes only the meaning – a copy decision from the team changes the string.

- **S07 [OC01] A second share with the same recipient is refused**
  - **Given** the list is already shared with `b@example.com`
  - **When** the owner submits `b@example.com` again
  - **Then** the dialog shows "Already shared with b@example.com" and the list still has exactly one share with that user

- **S08 [OC01,OC03] Only the owner can share**
  - **Given** `b@example.com` is a recipient of the list, and `d@example.com` is neither owner nor recipient
  - **When** each of them sends a share request for that list, naming a registered user
  - **Then** the recipient is refused with 403, the other user gets the answer for a list that does not exist (404), and no share is created in either case; a share request for a list id that does not exist also answers 404

- **S09 [OC02] The recipient's sidebar shows the "Shared with me" group**
  - **Given** `b@example.com` has own lists "Home" and "Work", and two owners share a list both named "Groceries", one with 2 open tasks and one with 1 open and 1 completed
  - **When** `b@example.com` loads any app page
  - **Then** the sidebar shows "Home" and "Work" as before, in their own position order, and below them a "Shared with me" group of two "Groceries" entries, each with only its color, its owner's email and its open count (no description, PRD FR2), ordered by list name then owner email; entries have no edit, delete or drag control and no share-removal action (story S03 adds Leave); the entry of the open list is marked active
  - ASSUMPTION: the group's order is the author's, since the PRD fixes none – a requirement for order of sharing or owner changes the sort.

- **S10 [OC02] No group without shares**
  - **Given** a user who is a recipient of no list
  - **When** they load an app page
  - **Then** the sidebar shows no "Shared with me" group

- **S11 [OC02] A recipient with no own lists still gets the group**
  - **Given** `b@example.com` has no own lists and is a recipient of "Groceries"
  - **When** they open `/app`
  - **Then** the existing empty state shows with the "Shared with me" group in the sidebar, and they are not redirected

- **S12 [OC02] The recipient opens a shared list read-only**
  - **Given** a shared list with description "Weekly shop" and tasks in the owner's order, one overdue, one due today, one completed
  - **When** the recipient opens it by `/app/lists/{id}` and by selecting it in the sidebar
  - **Then** both show its current name, description and tasks in the owner's position order, with the same overdue and due-today marking the owner sees; there is no quick add, edit, delete or share control and no drag handle, and each completion checkbox is disabled and sends nothing; an empty shared list shows the empty-state text without the prompt to add a task; the owner still sees all of those controls plus a Share control
  - ASSUMPTION: the recipient's empty-state text drops "Add your first task above!", since a recipient has no quick add – a copy decision from the team changes the string.

- **S13 [OC02] The recipient searches a shared list**
  - **Given** a shared list with tasks "Milk" and "Bread"
  - **When** the recipient searches "mi"
  - **Then** only "Milk" returns, with no change control and a disabled checkbox; a search matching nothing shows the existing no-match text

- **S14 [OC02] The recipient fetches a single shared task**
  - **When** the recipient requests one task of a shared list
  - **Then** the task renders with its note, due date and priority and with no edit, delete or drag control, and a disabled checkbox

- **S15 [OC03] A user without access gets the answers for a missing list**
  - **Given** `d@example.com` is neither owner nor recipient of a shared list
  - **When** they request its page, its list fragment, a search of it, and one of its tasks
  - **Then** the page redirects to `/app` (RULE-D02, as for a missing list); the list fragment and the search answer 404 "List not found"; the task answers 404 "Todo not found" instead of today's 403; the answers are identical whether the list exists or not


## Structural Criteria

- **SC01** Share storage follows ADR-001: a `list_shares` table behind a `ListShare` model with at most one row per list and recipient, whose rows are deleted through the ORM when their list is.
- **SC02** The "Shared with me" group, open counts included, costs at most one extra database query per page load however many lists are shared, and no per-list query.
- **SC03** `get_list_access(db, list_id, user_id)` in `src/app/core/access.py` loads the list itself and returns `(list, role)` with role `"owner"` or `"recipient"`, or `(None, None)` for anyone else, so a share row pointing at a missing list grants nothing.
- **SC04** The change routes (list create, update, delete, reorder; todo create, update, toggle, delete, reorder) behave exactly as before this story, so a recipient gains no write path.


## Scope & Boundaries

### Work Areas
- `src/app/database.py`: `ListShare` and its relationships.
- `src/app/core/access.py` (new): the access helper and the "shared lists with owner email and open count" query.
- `src/app/routes/list_shares.py` (new, registered in `src/app/main.py`): share dialog fragment and share creation.
- `src/app/routes/pages.py`, `src/app/routes/todo_lists.py` (`get_list` only), `src/app/routes/todos.py` (`search_todos`, `get_todo`): read routes resolve through the helper.
- `src/app/templates/`: `app.html` (group, share dialog shell), `partials/todo_list_content.html`, `todos_list.html`, `todo_item.html` (read-only variant), new share and shared-entry partials; `static/css/styles.css` for the group.
- `tests/`: new `test_list_shares.py` and `test_list_access.py`; one changed assertion in `tests/test_todos.py`.

### What We're NOT Doing
- Migrating any change route to the helper, or making them answer a recipient with 403 and a non-recipient with 404 – story S02 owns that and `_verify_list_access`'s retirement; until then change routes stay owner-only as written.
- A foreign-todo 404 on update, toggle, delete and reorder – story S02. Only `get_todo` changes here, because it is a read route this story migrates.
- The Leave action, removing a recipient, and the route-level proof that deleting a list through `DELETE /api/lists/{id}` ends its shares – story S03. The cascade itself is SC01. The share dialog lists recipients without a remove action.
- Refusal tests for the dialog fragment (recipient and non-recipient) – story S03's TI02 owns them (FR4's owner-only listing); story S02's route guard exempts the share router. The fragment endpoint refuses with TI04's access statuses from the start, so it never leaks recipients.
- Handling a same-moment duplicate share (`IntegrityError`): ADR-001 accepts the 500 fragment at prototype scale, and the up-front existing-share check covers normal use.
- The group in `GET /api/lists` and the `POST /api/lists/reorder` fragment. Both swap into the reorderable `#sidebar-lists` form, where the group must not sit, and the page routes carry it. ASSUMPTION: PRD FR2's "sidebar fragments" means the page's sidebar – a requirement that those two fragments also carry the group (for example as an out-of-band swap) adds that work.
- Case-insensitive matching, notifications, roles (PRD Out of Scope).


## Architecture Decision

**Approach**: One `ListShare` table (ADR-001) and one access helper (ADR-002, `sharedDecisions` "List access helper") that the four read routes call. The recipient's group is one grouped query beside the helper. See ADR: `docs/adrs/ADR-001-list-share-storage.md`, `docs/adrs/ADR-002-list-access-check.md`.
**Why this over the floor**: the floor is the existing per-route `TodoList.user_id` filters, each extended with an `OR EXISTS (share)` clause. ADR-002 rules it out: it repeats the access rule across about 15 routes, where one wrong filter is a silent authorization hole, and stories S02 and S03 consume the helper.
**Flow**: model, then helper and group query, then read routes and templates and the share router; the owner's Share control and the journey test close it.


## Constraints & Gotchas

- **Constraint**: the group renders outside the `#sidebar-lists` form, because that form is both the reorder target (`hx-swap="innerHTML"`) and the create-list target (`beforeend`), and a shared entry inside it would be reordered or displaced.
- **Constraint**: a shared entry keeps `id="list-{{ id }}"` and class `list-item`, because the `htmx:afterSwap` handler in `static/js/app.js` re-marks the active entry by that id and class. It carries none of the `edit-list-btn`, `delete-list-btn` or `drag-handle` classes that `initButtonHandlers` binds.
- **Constraint**: `partials/todo_list_content.html` renders from two contexts (`list` from `get_list`, `active_list` from the page), and `todos_list.html` also serves search. The read-only flag must reach all of them.
- **Constraint**: the group's open count must not touch `TodoList.todos` in the template. `todo_list_item.html` does (a lazy load per list), and copying it would break SC02.
- **Constraint**: the `htmx:afterRequest` handler in `app.html` closes only the dialogs it lists. The share dialog stays out of that list so it remains open to show the new recipient.


## Implementation Plan

### Implementation Tasks

- **TI01** `ListShare` exists as in ADR-001, with its relationships on `TodoList` and `User`.
  - **Verify**: `test_list_shares#TestListShareStorage::test_one_share_per_list_and_recipient` and `test_list_shares#TestListShareStorage::test_deleting_a_list_deletes_its_shares` – a second row for the same pair is rejected, the cascade removes the shares through `db.delete(list)`, and sharing again after deleting a share inserts a fresh row.
  - **SATISFIES**: SC01

- **TI02** `get_list_access` exists in `src/app/core/access.py` as SC03 states.
  - **Verify**: `test_list_access#TestGetListAccess::test_roles_and_no_access` – owner, recipient, stranger and a nonexistent list id; a share row for a missing list yields `(None, None)`.
  - **SATISFIES**: SC03

- **TI03** One function returns a user's shared lists with owner email and open count in one statement.
  - Lives beside the helper in `src/app/core/access.py`; the query shape is ADR-001's last consequence, with ordering from S09.
  - **Verify**: `test_list_access#TestSharedLists::test_owner_email_open_count_and_order` and `test_list_access#TestSharedLists::test_one_statement_for_any_number_of_lists` – counts the statements issued (an engine `before_cursor_execute` listener on `db_session`'s bind) for one and for three shared lists and asserts they are equal; a list with no open task shows 0.
  - **SATISFIES**: SC02

- **TI04** `src/app/routes/list_shares.py` creates shares under `/api/lists/{list_id}/shares` and is registered in `main.py`.
  - Owner-only, resolved through the helper. A refusal renders `partials/error.html` with status 200 (validation, as `register` does) or 403/404 (access). The owner-required access mapping (recipient 403, no role or missing list 404) is the one in `src/app/core/access.py` that `sharedDecisions` "List access helper" names; this task adds it. Email match is exact, as login.
  - A 200 refusal swaps into an error slot in the dialog, not over the recipient rows (for example `HX-Retarget`), and the email field is not cleared on it (htmx treats 200 as success).
  - **Verify**: `test_list_shares#TestCreateShare` – one test per scenario S03 to S08, each asserting the message or status (S04 also the email field's value and the recipient rows still in the dialog after the refusal) and the `ListShare` rows read back through `db_session`, including that S08 creates none for the recipient, the stranger and a missing list.
  - **SATISFIES**: S03, S04, S05, S06, S07, S08

- **TI05** An owner's list view carries a Share control that opens a dialog showing the email field and recipients.
  - `GET /api/lists/{list_id}/shares` returns the dialog contents, refusing a recipient with 403 and a stranger or missing list with 404 through TI04's mapping; the dialog shell lives in `app.html`. Pressing Enter in the email field submits.
  - **Verify**: `test_list_shares#TestShareDialog::test_owner_sees_share_control_and_dialog_contents` – the owner's page and list fragment both carry the control; the dialog fragment shows the email field and the existing recipient, and an empty list shows no recipient rows.
  - **SATISFIES**: S02

- **TI06** The list page, `GET /api/lists/{id}`, search and `GET /api/todos/{id}` resolve through the helper, admit owner and recipient, render read-only for a recipient, and answer a stranger as S15 states.
  - Existing `test_todos#TestTodoAccess::test_cannot_access_other_users_todo` changes from 403 to 404 here; `test_cannot_modify_other_users_todo` stays 403 (story S02 changes it).
  - **Verify**: `test_list_shares#TestSharedListReadOnly` and `test_list_shares#TestStrangerReads` – S12 to S15: absent controls asserted by the control classes and `hx-patch` missing from the response, tasks in position order, owner's view still carrying all controls, and the stranger's answers equal to those for a nonexistent list id.
  - **SATISFIES**: S12, S13, S14, S15

- **TI07** Both page routes pass the group to `app.html`, which renders it as S09 to S11 state.
  - **Verify**: `test_list_shares#TestSharedWithMe` – S09 to S11, plus the full-page statement count equal for one and for three shared lists (SC02 at page level, since the template is where a per-list query would sneak in).
  - **SATISFIES**: S09, S10, S11, SC02

- **TI08** The walking skeleton passes end to end.
  - **Verify**: `test_list_shares#TestShareJourney::test_owner_shares_and_recipient_reads` – S01 through the real routes with two sessions on one `TestClient` (switch the `session_id` cookie as `TestTodoAccess` does).
  - **SATISFIES**: S01

- **TI09** The change routes are untouched.
  - **Verify**: `cmd: uv run pytest -x -q` – the whole suite passes, with the only changed existing assertion being `test_cannot_access_other_users_todo` (403 to 404).
  - **SATISFIES**: SC04


## Final Validation Checklist

- Run the app (`uv run uvicorn app.main:app`) and in a browser: open Share on an owned list, type a registered email and press Enter, and see the recipient appear with the dialog still open; as that recipient, confirm a shared task's checkbox cannot be toggled. The project has no browser suite, so this confirms two mechanisms the library source already shows: Shoelace 2.19.1 `sl-input` submits its form on Enter and htmx 2.0.4 collects its value through `FormData` (the add-list dialog in `app.html` uses the same path), and a disabled `sl-checkbox` cannot toggle, while TI06's missing `hx-patch` proves it sends nothing.


## Implementation Observations

- ASSUMPTION: the share email field is a plain `sl-input` without `type="email"` – browser validation would block `not-an-email` before the server could show register's "Invalid email format" (S05); a requirement for client-side validation changes it.
- ASSUMPTION: the "Shared with me" group sits pinned at the bottom of the sidebar below the own-lists form, capped at 40% height with its own scroll – the FIS fixes "below them" but no layout; a layout requirement changes it.
- ASSUMPTION: the refusal messages for the access answers on the share routes are "Not authorized" (403) and "List not found" (404) – the FIS names the statuses only.
- S04's "email field still holds the typed email" is proved at the HTTP level (refusal carries `HX-Retarget: #share-error`, and its body holds neither the field nor the recipient rows) and in a browser run, not by a DOM test.
- Chain Attestation:
  - OC01: `TestCreateShare` (S03 to S08), each refusal asserting message or status and the `ListShare` rows read back.
  - OC02: `TestSharedWithMe`, `TestSharedListReadOnly`, `TestShareJourney`, `TestSharedLists`.
  - OC03: `TestStrangerReads` compares a stranger's answers to those for nonexistent ids, body for body.
- Deferred to plan-final verification: `uv run pytest` (full tier) on the integrated tree, assertion: the whole suite passes; left to the caller by `--no-full-tier`.
- Final Validation Checklist, run in a browser against a scratch copy of `todo.db` (restored afterwards): Share opened from the list header, `nobody@example.com` + Enter showed "No user with that email" with the field value kept, recipients listed and the dialog still open; `ben@example.com` + Enter listed the recipient with the dialog open. As ben, "Shared with me" showed Groceries with ana's email and count 1, and its checkbox was `disabled=true`, did not toggle, and no `[hx-patch]` was on the page.
- NOTICED BUT NOT TOUCHING: `docs/requirements-discovered.md` RULE-D02 ("There is no sharing") and RULE-D03 (foreign todo answers 403) no longer hold after this story; PRD marks them superseded, and stories S02/S03 or `ship` own the doc update.
- NOTICED BUT NOT TOUCHING: the review's F2 – the new authorization surface got only the code lens; run `/andthen:review --mode code,security --auto docs/specs/let-people-share-their-lists/plan.json` at plan end.
- Reviewed: fresh reviewer (`andthen:review --quick --fix --auto`) found no code defects; one finding fixed in the repair round (stale `_verify_list_access`/403 and ownership descriptions in `docs/ARCHITECTURE.md`, Fix); F2 (security lens not run on the quick path) stays open as Note. Suite re-run after the fix: 91 passed.
