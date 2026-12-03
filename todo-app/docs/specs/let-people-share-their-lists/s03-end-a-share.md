# End a share

**Plan**: docs/specs/let-people-share-their-lists/plan.json
**Story-ID**: S03

## Feature Overview and Goal

**Intent**: A list stays under its owner's control and its recipient's sidebar stays theirs, so either side can end a share and the former recipient loses sight of the list at once.

**Expected Outcomes**:

- [OC01] The owner sees who a list is shared with, removes any recipient from the same dialog, and only the owner can do either; deleting the list ends every share with it.
- [OC02] A recipient leaves a shared list from their sidebar, landing on `/app` when it was the list they were viewing and staying put otherwise, and the owner and other recipients are unaffected.
- [OC03] Once a share has ended, the former recipient gets the answers for a list that does not exist, and no one but the owner or the recipient concerned can end a share.


## Required Context

- `docs/specs/let-people-share-their-lists/prd.md#fr4-manage-recipients` – owner-only listing and removal, and ending all shares with the list.
- `docs/specs/let-people-share-their-lists/prd.md#fr5-leave-a-shared-list` – Leave, its two landing cases and its refusal.
- `docs/specs/let-people-share-their-lists/prd.md#fr2-shared-with-me` – no group while the user is a recipient of nothing.
- `docs/specs/let-people-share-their-lists/prd.md#edge-cases` – share, remove, share again; recipient with the list open when the owner removes them.
- `docs/adrs/ADR-001-list-share-storage.md#implementation-notes` – address a share by list and recipient, owner check first.
- `docs/adrs/ADR-002-list-access-check.md#decision` – roles and refusal statuses: no role 404, a role that may not act 403.
- `docs/specs/let-people-share-their-lists/s01-share-a-list-and-read-it.md` – story S01's share router, dialog, "Shared with me" group and shared-lists query, which this story extends.


## Acceptance Scenarios

- **S01 [OC01,OC02,OC03] [runtime] Remove, re-share and leave across three users**
  - **Given** owner `a@example.com` has shared "Groceries" with `b@example.com` and `c@example.com`
  - **When** the owner removes `b@example.com` in the share dialog; `b@example.com` reloads; the owner shares with `b@example.com` again; `c@example.com` leaves "Groceries" while viewing it; the owner opens the share dialog
  - **Then** after the removal `b@example.com`'s sidebar has no "Groceries" and its requests for it answer as for a missing list while `c@example.com` still reads it; after the second share `b@example.com` reads it again; `c@example.com` lands on `/app`; the dialog lists only `b@example.com`

- **S02 [OC01] The owner removes one recipient**
  - **Given** the owner's list is shared with `b@example.com` and `c@example.com`
  - **When** the owner removes `b@example.com` from the dialog
  - **Then** the dialog lists only `c@example.com`, `b@example.com`'s share is gone, `c@example.com`'s share and the list with its tasks are unchanged; every recipient row in the dialog (on open, after sharing, after removing) carries a remove action

- **S03 [OC01] Removing someone who is not a recipient of that list changes nothing**
  - **Given** `c@example.com` is a recipient of the owner's list "Work" but not of "Groceries"
  - **When** the owner asks to remove `c@example.com` from "Groceries", and then to remove a user id that exists nowhere
  - **Then** each request answers 404 and the share of `c@example.com` on "Work" is intact

- **S04 [OC01,OC03] Only the owner can list or remove recipients**
  - **Given** `b@example.com` is a recipient of the list shared with `c@example.com` too, and `d@example.com` is neither owner nor recipient
  - **When** each of them requests the list's recipients and asks to remove `c@example.com`, and the owner's request names a list id that does not exist
  - **Then** the recipient gets 403, the other user gets the answer for a list that does not exist (404), a missing list id answers 404, no response shows any recipient's email, and every share remains

- **S05 [OC03] A former recipient gets the answers for a missing list**
  - **Given** `b@example.com` was a recipient of "Groceries", and the share ended by the owner's removal (and in a second run, by `b@example.com` leaving)
  - **When** `b@example.com` loads any app page and requests the list's page, its list fragment, a search of it, and one of its tasks
  - **Then** the sidebar has no entry for it; the page redirects to `/app`; the fragment and the search answer 404 "List not found"; the task answers 404 "Todo not found"; the answers equal those for a nonexistent list id

- **S06 [OC01] Sharing again after a removal starts a fresh share**
  - **Given** the owner shared with `b@example.com` and then removed them
  - **When** the owner submits `b@example.com` again
  - **Then** `b@example.com` is a recipient exactly once and reads the list, and the dialog shows them once

- **S07 [OC02] Leaving a shared list the recipient is not viewing**
  - **Given** `b@example.com` is a recipient of "Groceries" and "Trip", owned by two owners, `c@example.com` is a recipient of "Groceries", and `b@example.com` is viewing their own list "Home"
  - **When** `b@example.com` leaves "Groceries"
  - **Then** the response keeps `b@example.com` on "Home", the "Shared with me" group shows only "Trip", "Home" is still the active entry, `b@example.com`'s share of "Groceries" is gone, and the owner's list, `c@example.com`'s share and `b@example.com`'s share of "Trip" are unchanged; when `b@example.com` is instead viewing "Trip", "Trip" stays the active entry after the leave

- **S08 [OC02] Leaving the shared list being viewed lands on `/app`**
  - **Given** `b@example.com` is viewing the shared list "Groceries"
  - **When** `b@example.com` leaves it
  - **Then** the response sends them to `/app`, and the share is gone

- **S09 [OC02] Leaving the last shared list removes the group**
  - **Given** "Groceries" is the only list shared with `b@example.com`, and `b@example.com` is viewing another list
  - **When** `b@example.com` leaves it
  - **Then** the sidebar has no "Shared with me" group, heading included
  - The group goes at once, heading included, because PRD FR2 shows no group while the user is a recipient of nothing.

- **S10 [OC02,OC03] Only a recipient can leave, and only their own share ends**
  - **Given** `b@example.com` and `c@example.com` are recipients of the owner's list, and `d@example.com` is neither owner nor recipient
  - **When** the owner, `d@example.com` and a request for a missing list id each ask to leave, and then `b@example.com` leaves
  - **Then** the owner gets 403, `d@example.com` gets 404 and the missing list gets 404, each changing nothing; `b@example.com`'s leave ends `b@example.com`'s share only and leaves `c@example.com`'s share in place

- **S11 [OC01] Deleting a shared list ends all its shares**
  - **Given** the owner's list "Groceries" with tasks is shared with `b@example.com` and `c@example.com`
  - **When** the owner deletes "Groceries"
  - **Then** no share of it remains, neither recipient's sidebar shows it, and each recipient's request for it answers as for a missing list

- **S12 [OC01,OC02] The controls to end a share are there, and only there**
  - **Given** a recipient with a shared entry in the sidebar, and an owner with a shared list
  - **When** the recipient's page and the owner's share dialog render
  - **Then** the shared entry carries a Leave action, and still no edit, delete or drag control; each recipient row of the owner's dialog carries a remove action; the recipient's list view still shows no share control


## Structural Criteria

- **SC01** The routes this story adds resolve the list only through `get_list_access` (plan `sharedDecisions` "List access helper"): none filters on `TodoList.user_id` or calls `_verify_list_access`.
- **SC02** No bulk `.delete()` is introduced, so shares end through the ORM session, and a deleted list's shares go with it through ADR-001's cascade, as that ADR's consequences require.
- **SC03** The "Shared with me" group a leave response re-renders comes from story S01's shared-lists query, so the group still costs at most one extra query and no per-list query (PRD NFR Performance).


## Scope & Boundaries

### Work Areas
- `src/app/routes/list_shares.py`: remove a recipient and leave, added beside story S01's share creation and dialog routes.
- `src/app/templates/`: the recipients partial of the share dialog (remove action) and the shared sidebar entry (Leave action), both from story S01; a swappable container for the whole group, heading included, which this story adds because story S01 does not require one.
- `src/app/static/js/app.js` or inline markup: only if the Leave action needs a handler beyond what htmx markup carries.
- `tests/test_list_shares.py`: new classes for S01 to S12; the sidebar and dialog assertions of story S01's `TestSharedWithMe` and `TestShareDialog` that say no removal action exists are narrowed to match S12.

### What We're NOT Doing
- Change-route refusals (create, edit, delete, toggle, reorder) and the route-by-route NFR Security coverage – story S02. This story only drives `DELETE /api/lists/{list_id}` as the owner in S11.
- Retiring `_verify_list_access` or migrating any route – stories S01 and S02.
- A confirmation dialog for Leave or for removing a recipient. ASSUMPTION: both act at once, since the PRD asks for no confirmation; an owner can share again after a mistaken removal, while a recipient who leaves by mistake must ask the owner to share again – a requirement for confirmation (most likely for Leave, as every other destructive action in `app.html` confirms) adds a dialog like `delete-confirm-dialog`.
- Pushing the end of a share to a page already open, or any notification (PRD Out of Scope, Edge Cases): the open page stays until the next request.
- A bulk "remove all recipients" action, and removing a recipient by anything but the dialog's per-row action.
- The sidebar group in `GET /api/lists` and the reorder fragment – excluded by story S01 for the same reason.


## Architecture Decision

**Approach**: Two routes in story S01's `list_shares.py`, both resolved through `get_list_access`: the owner's removal addresses the share by list and recipient (ADR-001 Implementation Notes), and the recipient's leave takes the user from the session, never from the request, so it can only end the requester's own share. A role without the right gets 403, no role 404 (ADR-002).
**Why this over the floor**: the floor is no new endpoints, ending a share only by deleting the list. FR4 and FR5 require ending one share while the list and other shares stay.
**Flow**: removal returns the dialog's recipients partial (the one story S01 renders on open and on share). Leave returns the re-rendered "Shared with me" group, or `HX-Redirect: /app` when the browser is on that list.


## Constraints & Gotchas

- **Constraint**: the recipients partial is one template rendered by the dialog fragment, share creation and removal, so the remove action must appear in all three (S02) – ADR-001's route-by-list-and-recipient rule is useless if one render path lacks the action and another renders it differently.
- **Constraint**: the leave response knows whether the recipient is viewing the list from the `HX-Current-URL` request header that htmx sends (path equal to `/app/lists/{list_id}`). `reorder_lists` in `routes/todo_lists.py` reads `Referer` and splits the string instead. Use the header, since a browser may strip `Referer` and the split mis-reads ids that prefix one another.
- **Constraint**: a click on a control inside a shared entry bubbles to the entry's `hx-get` and would open the list. The Leave control stops propagation as `delete-list-btn` does, and takes none of the classes `initButtonHandlers` in `static/js/app.js` binds (`edit-list-btn`, `delete-list-btn`, `drag-handle`).
- **Constraint**: remove-recipient and leave sit under one path prefix with a path parameter. Declare or shape them so a recipient's leave can never match the owner's removal route (a literal segment declared before the parameterised route, or distinct paths).
- **Constraint**: a refusal renders `partials/error.html` with 403 or 404, as story S01's share creation does; htmx 2 does not swap those, so they reach the toast in the `htmx:responseError` handler.


## Implementation Plan

### Implementation Tasks

- **TI01** The owner removes a recipient: the share of that list and recipient is deleted and the dialog's recipients, each with a remove action, come back; naming a user who is no recipient of that list answers 404 and changes nothing.
  - Extends story S01's recipients partial and share router; the share is found by `list_id` AND `recipient_id`, after the owner check.
  - **Verify**: `test_list_shares#TestRemoveRecipient` – S02, S03 and S06 through the routes: the remaining recipients listed, the removed share's row gone, the other row and the list's tasks unchanged, a recipient of another list not removable through this one, a re-share inserting exactly one row.
  - **SATISFIES**: S02, S03, S06, SC01

- **TI02** Listing and removing recipients is refused to anyone but the owner.
  - The dialog fragment is already owner-only from story S01; this task proves it and the new removal route.
  - **Verify**: `test_list_shares#TestRecipientsOwnerOnly` – S04: statuses 403, 404 and 404 for the recipient, the stranger and a missing list on both routes, no recipient email in any body, every `ListShare` row still there.
  - **SATISFIES**: S04

- **TI03** A recipient leaves a shared list: only their share is deleted, and the response is the re-rendered group, or `HX-Redirect: /app` when the current URL is that list; the owner and a stranger are refused (403, 404).
  - Group from story S01's shared-lists query; the user comes from the session.
  - Owner-required listing and removal reuse the refusal mapping in `src/app/core/access.py` (story S01 adds it, `sharedDecisions` "List access helper"); leave writes only its inverse rule (owner 403, no role or missing list 404).
  - The re-rendered group marks the entry of the list the recipient is viewing as active, taking it from the same `HX-Current-URL` path, since `htmx:afterSwap` in `static/js/app.js` re-marks only after `#main-content` swaps.
  - **Verify**: `test_list_shares#TestLeave` – S07 to S10: with and without the `HX-Current-URL` header for the viewed list, the group's remaining entries, the viewed shared list's entry still active after leaving another shared list, the group absent after the last leave, and the refusals changing nothing.
  - **SATISFIES**: S07, S08, S09, S10, SC01, SC03

- **TI04** The shared sidebar entry carries a Leave action and the dialog's recipient rows a remove action, wired to those routes.
  - Markup follows the Constraints above; narrow story S01's "no removal action" assertions to "no edit, delete or drag control".
  - **Verify**: `test_list_shares#TestEndShareControls` – S12: the control present on the shared entry and on each dialog row, absent classes still absent, no share control in the recipient's list view.
  - **SATISFIES**: S12

- **TI05** A former recipient is answered as for a missing list, whichever side ended the share.
  - Needs no new code beyond TI01 and TI03: story S01's helper already yields `(None, None)`.
  - **Verify**: `test_list_shares#TestFormerRecipient` – S05 for both endings, comparing the four answers and the sidebar with those for a nonexistent list id.
  - **SATISFIES**: S05

- **TI06** Deleting a shared list as its owner leaves no share of it.
  - **Verify**: `test_list_shares#TestDeleteSharedList` – S11: no `ListShare` row for the list, both recipients' sidebars without it, their requests answering as for a missing list.
  - **SATISFIES**: S11, SC02

- **TI07** The end-of-share paths pass end to end.
  - **Verify**: `test_list_shares#TestEndShareJourney::test_remove_reshare_and_leave` – S01 with three sessions on one `TestClient`, switching the `session_id` cookie as story S01's journey does.
  - **SATISFIES**: S01

- **TI08** Nothing else regressed and no bulk delete crept in.
  - **Verify**: `cmd: uv run pytest -x -q` – the whole suite passes; and `cmd: test -z "$(git grep --untracked -nE '\.delete\(\)' -- src)"` – exits 0.
  - **SATISFIES**: SC02

- **TI09** The owner-side route is free of ownership filters of its own.
  - **Verify**: `cmd: test -z "$(git grep --untracked -nE 'TodoList\.user_id|_verify_list_access' -- src/app/routes/list_shares.py)"` – exits 0.
  - **SATISFIES**: SC01


## Final Validation Checklist

- Run the app (`uv run uvicorn app.main:app`) and in a browser, with two users: as the owner, remove a recipient in the share dialog and see the row go with the dialog still open; as the recipient, click Leave on a shared entry that is not the open list (the page stays, the entry goes, and the group goes with the last one) and on the open list (landing on `/app`), and confirm the click does not first open the list. The project has no browser suite, so this confirms in a live page what the htmx 2.0.4 source shows (`HX-Current-URL` set to `location.href` on every request, the full URL, so compare its parsed path) and that the Leave click does not bubble to the entry's `hx-get`.

## Discovered Requirements

- **Title**: Share-route refusal texts and test fixtures from story S01. **Description**: `src/app/routes/list_shares.py` answers a non-owner with "Not authorized" (403, recipient) and "List not found" (404, stranger or missing list) through `owner_refusal_status` in `src/app/core/access.py`; `get_shared_lists` there feeds the "Shared with me" group (`partials/shared_list_item.html`). `tests/conftest.py` offers `make_user`, `make_list`, `share_list`, `login_as` and `count_statements`. **Rationale**: this FIS was written before S01 ran. **Interpretation**: the remove-recipient and list-recipients refusals reuse `owner_refusal_status` and the same texts; the Leave action extends `shared_list_item.html`; tests reuse the S01 fixtures. **Traced from**: S01/TI03. **Date**: 2026-12-03.
- **Title**: Shared refusal text helper from story S02. **Description**: `refusal_message(status, missing)` in `src/app/core/access.py` maps an `owner_refusal_status` result to "Not authorized" (403) or the route's own not-found text (404); `routes/todos.py` and `routes/todo_lists.py` use it, and every change route checks access before validating the body. **Rationale**: this FIS was written before S02 ran. **Interpretation**: the remove-recipient and leave routes check access first and take their refusal text from `refusal_message` (or from `list_shares.py`'s refusal path, if the simplify pass has folded it into that helper). **Traced from**: S02/TI01. **Date**: 2026-12-03.

## Implementation Observations

- ASSUMPTION: the owner's removal of a user who is no recipient of the list answers 404 "Not a recipient of this list" – a scenario naming other text would change it.
- ASSUMPTION: the leave route is `DELETE /api/lists/{list_id}/shares/me`, declared before `DELETE /api/lists/{list_id}/shares/{recipient_id}`; ids are UUIDs, so "me" never collides with a recipient id – a non-UUID id scheme would change it.
- ASSUMPTION: the "Shared with me" group lives in `partials/shared_lists.html`, which renders nothing when the user is a recipient of nothing; a leave swaps `#shared-lists` with `outerHTML`, and the empty body removes the group, heading included. No permanent empty container, since a recipient cannot gain a share without a page load.
- Defect found in a browser run and fixed: htmx refocuses the swapped-out `sl-input#share-email` after a share POST, Shoelace's `focus()` throws on the fresh element (`this.input` is null), and htmx aborts the swap (`htmx:swapError`) before wiring the new rows' remove buttons. The share form now blurs before its request (`hx-on::before-request`); proof is the markup test `test_share_form_drops_focus_before_its_swap` plus the live run below.
- Live check (Final Validation Checklist), uv-run app in a scratch cwd on a throwaway DB, agent-browser against htmx 2.0.4: as the recipient, Leave on a shared entry that is not the open list kept the URL and the open list's entry active, and removed the entry; Leave on the open list went to `/app` (then the app's own redirect to the first own list) and the group, heading included, was gone; the click did not open the list. As the owner, remove in the dialog removed the row with the dialog still open, also right after sharing (after the blur fix).
- Falsifiability (by hand, not committed): moving the leave route below the parameterised one failed 9 tests; ignoring `HX-Current-URL` failed the S08 and journey tests; letting the owner pass the leave role check failed S10.
- Deferred to plan-final verification: full tier `uv run pytest` on the integrated tree (this run used the fast tier, `--no-full-tier`).
- Reviewed: fresh reviewer (`--quick --fix --auto`) tried OC01-OC03 and SC01-SC03 and found no failing claim; one LOW (misnamed `four_left` in the SC03 test, now `three_left`) fixed. Two Notes stay open.
- NOTICED BUT NOT TOUCHING: `.list-actions` is `display: none` except on hover (pre-existing for own lists' edit and delete), so the new Leave button is unreachable by keyboard and on touch screens (`styles.css` mobile rule sets only `opacity`). Routing: Note, a project-wide sidebar decision.
- NOTICED BUT NOT TOUCHING: `leave_list` uses `.one()` after the access check, so an owner removing the share in the same instant would give a 500 instead of 404; unreachable in practice on single-writer SQLite.
