# Product Requirements Document: Read-only list sharing

> **Source**: inline:sha256:95083c2c0484
> **Shipped**: 2026-12-03T09:26Z
> **Context**: reverses the "Multi-user sharing of lists" Non-Goal and the 2026-11-09 "Lists are private to their owner" decision in `docs/PRODUCT.md`
> **Related Assets**: `docs/UBIQUITOUS_LANGUAGE.md` (Share, Recipient, Shared list); `docs/requirements-discovered.md` RULE-D02, RULE-D03, RULE-D06, GAP-D07, GAP-D08


## Executive Summary

- **Problem**: A person who keeps a list someone else needs (groceries, trip packing) can only pass it on as a pasted copy or screenshot, which is stale as soon as the owner changes a task.
- **Vision**: The other person opens the list in the app and sees the owner's current tasks every time, so the owner never re-sends it.
- **Target Users**: Owners of household and errand lists, and the registered users they share them with.
- **Success Metrics**: copies or screenshots re-sent after a change: 0. Owner changes visible to the recipient on the next load: 100%.

### Capabilities at a Glance

- **FR1: Share a list** _(Must / P0)_ – the owner grants a registered user read-only access to one list by typing that user's email.
- **FR2: Shared with me** _(Must / P0)_ – a recipient's sidebar lists their shared lists in their own group, each showing the owner's email.
- **FR3: Read-only shared list** _(Must / P0)_ – a recipient sees the owner's current tasks and can search them, but cannot change anything, and the server refuses changes.
- **FR4: Manage recipients** _(Must / P0)_ – the owner sees who a list is shared with and removes any of them.
- **FR5: Leave a shared list** _(Should / P1)_ – a recipient removes a shared list from their own sidebar.

### Scope Highlights
- **In scope**: sharing one list with registered users by exact email, read-only viewing and search, a "Shared with me" sidebar group, removal by the owner, leaving by the recipient.
- **Out of scope**: edit or complete access, link sharing, pending invites for unregistered emails, notifications.
- **MVP boundary**: this whole PRD is the MVP: read-only sharing between registered users, current on every load.

### Key Constraints, Assumptions & Dependencies
- *Constraint:* no external services (`docs/PRODUCT.md` Proportionality), so nothing is emailed, and a recipient must already be registered.
- *Constraint:* the recipient email is matched exactly, as login matches it (RULE-D06), so sharing never picks a different user than the one who logs in with that email.
- *Constraint:* updates show on load or reload. There is no live push or polling.


## Problem Definition

### Problem Statement
Lists are private to their owner (RULE-D02). When someone else in the household needs a list, the owner pastes or screenshots it into a message. That copy goes stale as soon as the owner adds, edits or completes a task, so the other person shops or packs from an old version, or the owner has to send it again after every change.

### Target Users
- **List owner** (the existing Individual planner persona): keeps a household or errand list and wants someone else to see it without sending it again.
- **Recipient**: a registered user who needs to see that list's current tasks, for example while shopping, and does not need to change them.

### Desired Outcome
The recipient opens the list in the app and sees what the owner sees now: the tasks, due dates, priorities and completion. The owner stops pasting or screenshotting the list. The owner's private lists stay private, because only the lists they explicitly share become visible, and only to the users they name.

### Evidence & Context
- The interviewed user chose household and errand lists as the problem, and the always-current view as the outcome (interview, 2026-12-02).
- The app is a prototype for a handful of users, one process with one SQLite file and no external services (`docs/PRODUCT.md` Proportionality). That rules out email invitations.


## Success Metrics

| Metric | Baseline | Target | How observed |
|--------|----------|--------|--------------|
| Copies or screenshots of a shared list re-sent after the owner changes it | unknown (every change today) | 0 once the list is shared | Asking the owner and recipient in the household use or lab demo |
| Owner changes the recipient sees on their next load or reload | 0% (no sharing exists) | 100% | Scenario check: owner adds, edits and completes tasks, recipient reloads the shared list |


## Scope

### In Scope
- The owner shares one list at a time with a registered user, by exact email.
- The owner sees each list's recipients and removes any of them.
- The recipient sees shared lists under "Shared with me" in the sidebar, with the owner's email.
- The recipient views a shared list read-only and searches its tasks.
- The recipient leaves a shared list.
- The server refuses every change a recipient attempts on a shared list or its tasks.

### Out of Scope
Deferred: none of these is rejected, so a later PRD may take them up.
- Edit, complete, or add access for recipients, and roles.
- Sharing by link, including access for people who are not logged in.
- Pending invites for emails with no registered user. Sharing works only with existing users.
- Notifications that a list was shared, changed, or unshared. Nothing is emailed or pushed.
- Live updates while a shared list is open.
- Transferring ownership of a list.
- Case-insensitive email matching (GAP-D07, an app-wide issue, not sharing's).
- Sharing several lists at once, or all of an owner's lists.
- Reaching shared lists on screens narrower than 768px. The app hides its sidebar there and has no mobile navigation for any list, own lists included, so this is an app-wide gap, not sharing's.

### MVP Boundary
Read-only sharing of a single list with registered users by exact email, a "Shared with me" sidebar group, removal by the owner, and leaving by the recipient. Changes are visible on the next load.


## Functional Requirements

### User Stories

| ID | Story | Acceptance Criteria | Priority |
|----|-------|---------------------|----------|
| US01 | As a list owner, I want to share a list with another registered user, so that they can see it without me sending copies. | FR1 | Must / P0 |
| US02 | As a recipient, I want lists shared with me kept apart from my own, so that I can tell whose list I am reading and my own lists stay as they are. | FR2 | Must / P0 |
| US03 | As a recipient, I want to see the owner's current tasks whenever I open the list, so that I never act on a stale copy. | FR3 | Must / P0 |
| US04 | As a list owner, I want to see and remove who a list is shared with, so that I decide who keeps seeing it. | FR4 | Must / P0 |
| US05 | As a recipient, I want to remove a shared list I no longer need, so that my sidebar holds only lists I use. | FR5 | Should / P1 |

### Feature Specifications

#### FR1: Share a list
**Description**: From one of their own lists, the owner opens a share dialog, types a registered user's email, and confirms. The list then appears for that user. Nothing is sent to them.

**Acceptance Criteria**:
- [ ] While the owner is viewing one of their own lists, when they open the share dialog, the app shall show an email field and the list's current recipients.
- [ ] When the owner submits the email of an existing user who is not yet a recipient of the list, the app shall make that user a recipient of the list and show them in the dialog's recipients.
- [ ] If no user has exactly the submitted email (case included), then the app shall show "No user with that email" and create no share.
- [ ] If the submitted email is not a valid email address, then the app shall show the same invalid-email error that register uses and create no share.
- [ ] If the submitted email is the owner's own, then the app shall show that a list cannot be shared with its owner and create no share.
- [ ] If the user is already a recipient of the list, then the app shall show "Already shared with <email>" and create no second share.
- [ ] If the requester is not the list's owner, recipients included, then the app shall refuse the request and create no share.

**Inputs / Outputs**:
- **Inputs**: list id, recipient email.
- **Outputs**: a share of that list with that user; the updated recipients in the dialog; an error alert on failure.

**Priority**: Must / P0

#### FR2: Shared with me
**Description**: A recipient's sidebar shows a "Shared with me" group below their own lists, holding every list shared with them.

**Acceptance Criteria**:
- [ ] While a user is a recipient of at least one list, when any app page loads, the sidebar shall show a "Shared with me" group listing those lists, each with its name, color and owner's email.
- [ ] While a user is a recipient of no list, the sidebar shall show no "Shared with me" group.
- [ ] When a recipient selects a shared list, the app shall open it as the active list.
- [ ] The app shall keep a recipient's own lists, their order, and their drag-and-drop reordering unchanged, and shall not let shared lists be reordered.
- [ ] The app shall show each shared sidebar entry with only its name, color, owner's email, open count, and a Leave action, with no edit, delete or drag control.
- [ ] While a recipient has no own lists, when they open `/app`, the app shall show the existing empty state with the "Shared with me" group in the sidebar.
- [ ] Error conditions: none beyond FR3's, because the group only lists shares that exist when the page loads.

**Inputs / Outputs**:
- **Inputs**: the logged-in user's shares.
- **Outputs**: the sidebar group in the full page and in sidebar fragments.

**Priority**: Must / P0

#### FR3: Read-only shared list
**Description**: A recipient sees a shared list as the owner has it at that moment: its name, description, tasks in the owner's order, notes, due dates (overdue and due today highlighted), priorities and completion. They can search its tasks. Nothing on the page lets them change the list or its tasks, and the server refuses changes sent directly.

**Acceptance Criteria**:
- [ ] When a recipient opens or reloads a shared list, the app shall show its current name, description and tasks, in the owner's position order, with the same overdue and due-today marking the owner sees.
- [ ] While a recipient is viewing a shared list, the app shall show no quick add, edit, delete, or share control, no draggable tasks, and a completion checkbox that cannot be changed, in the list view and in search results alike.
- [ ] While a recipient is viewing a shared list, when they search, the app shall return the matching tasks of that list, as search works for the owner.
- [ ] If a recipient sends any change to a shared list or its tasks (create, edit, delete, complete, reorder, or a list edit or delete), then the app shall refuse it and leave the list and its tasks unchanged.
- [ ] If a user who is neither the owner nor a recipient requests the list, then the app shall answer exactly as for a list that does not exist today (RULE-D02).
- [ ] If a user who is neither the owner nor a recipient requests a task of a list they cannot see, shared or not, then the app shall answer exactly as for a task that does not exist (404). This replaces today's 403 for every foreign task (RULE-D03, GAP-D08).

**Inputs / Outputs**:
- **Inputs**: list id; search query.
- **Outputs**: the read-only list page or fragment; refusals for change attempts.

**Priority**: Must / P0

#### FR4: Manage recipients
**Description**: The share dialog lists each recipient's email with a remove action. Removing one ends that share at once.

**Acceptance Criteria**:
- [ ] When the owner opens the share dialog, the app shall list every recipient of the list by email.
- [ ] When the owner removes a recipient, the app shall end that share and remove them from the dialog's recipients.
- [ ] While a share has been removed, when the former recipient next loads any app page, the app shall no longer show the list, and shall answer requests for it as FR3's rule for non-recipients states.
- [ ] When the owner deletes a shared list, the app shall end all of its shares together with the list.
- [ ] If the requester is not the list's owner, then the app shall refuse to list or remove its recipients.

**Inputs / Outputs**:
- **Inputs**: list id, recipient to remove.
- **Outputs**: updated recipients; the share ended.

**Priority**: Must / P0

#### FR5: Leave a shared list
**Description**: A recipient removes a list shared with them from their own sidebar. This ends their share only. The owner and other recipients are unaffected.

**Acceptance Criteria**:
- [ ] When a recipient leaves a shared list, the app shall end their share and remove the list from their "Shared with me" group.
- [ ] When a recipient leaves the shared list they are viewing, the app shall take them to `/app`.
- [ ] When a recipient leaves a shared list they are not viewing, the app shall keep the current page and remove only that sidebar entry.
- [ ] If the requester is not a recipient of the list, then the app shall refuse the request and change nothing.

**Inputs / Outputs**:
- **Inputs**: list id.
- **Outputs**: the share ended; an updated sidebar.

**Priority**: Should / P1

### User Flows
1. **Share**: owner opens their list, then Share, types the email, and confirms. The recipient appears in the dialog. On their next page load the recipient sees the list under "Shared with me", opens it, and reads the current tasks.
2. **Stay current**: owner completes and adds tasks. The recipient reloads the shared list and sees the changes.
3. **Unknown email**: owner types an email no user is registered with, sees "No user with that email", corrects it, and retries.
4. **Remove**: owner opens Share and removes the recipient. On their next load the recipient no longer sees the list, and opening an old link to it behaves like a missing list.
5. **Leave**: recipient leaves a shared list from the sidebar. If it was the list they were viewing, they land on `/app`; otherwise they stay where they are.

### Data Requirements
- A share links one list to one recipient user. There is at most one share per list and recipient. It is removed when the list is deleted, the owner removes the recipient, or the recipient leaves.
- How shares are stored (a new table or another shape) is an open design decision (see Open Questions). The schema is built by `create_all` with no migrations, so a new table needs no column changes, while altering existing columns means recreating `todo.db` (`docs/ARCHITECTURE.md` Key Constraints). Settled by `docs/adrs/ADR-001-list-share-storage.md` (Accepted).


## Non-Functional Requirements

| Category | Requirement | Threshold / Target |
|----------|-------------|--------------------|
| Security | A user who is neither owner nor recipient gets the same response for a shared list or its tasks as for a missing one | Every list, task, search and page route covered by a test for this case |
| Security | Recipients can change nothing | Every change route covered by a test showing it refuses a recipient and leaves the database unchanged |
| Performance | The sidebar with shared lists loads in the same request as today | No extra HTTP request per page load. At most one extra query for the "Shared with me" group, open counts included, not one per shared list |
| Usability | Sharing takes one dialog | Open Share, type email, Enter: three actions from the list view |
| Proportionality | Sharing adds no machinery the Product document's facts exclude | No external service, second process, or background job |


## Edge Cases

| Scenario | Expected Behavior | Recovery Path |
|----------|-------------------|---------------|
| Recipient has a shared list open when the owner removes them or deletes the list | The open page stays until the next action. The next request for the list answers as for a missing list (FR3 non-recipient rule). The HTMX error toast or a redirect to `/app` follows today's behavior | Recipient reloads and sees their sidebar without the list |
| Recipient has a shared list open while the owner changes it | The page shows the state at load time | Reload shows the current state (FR3) |
| Two owners share lists with the same name with one recipient | Both appear under "Shared with me", told apart by the owner's email | none needed |
| Owner shares, removes, then shares again with the same user | A new share is created. Nothing from the earlier share carries over | none needed |
| The email differs from a registered user's only in case | "No user with that email" (exact match, Decisions Log) | Owner retypes the email exactly as registered |
| The demo user takes part in sharing | Behaves like any user | none needed |


## Constraints & Assumptions

### Constraints
- No external services (`docs/PRODUCT.md` Proportionality): no invitation email, so recipients must already be registered.
- Email matching is exact, as in login (RULE-D06).
- Every route returns HTML fragments or HTMX headers, never JSON (`docs/ARCHITECTURE.md` Key Constraints).
- Schema changes go through `create_all` with no migrations (`docs/ARCHITECTURE.md` Key Constraints).

### Assumptions
- Shared lists in "Shared with me" show their open count, as own lists do, computed together in one query (the NFR Performance cap) instead of the per-list pattern own lists use in `todo_list_item.html`. Recipients would otherwise lose a signal the owner has.
- There is no cap on recipients per list, because the app has a handful of users.
- A recipient can see that they are reading someone else's list from the owner's email in the sidebar. No extra banner is required.
- Owners accept that the "No user with that email" message reveals whether an email is registered, which is acceptable for a prototype with a handful of users (Decisions Log).

### Dependencies

| Dependency | Why It Matters |
|------------|----------------|
| `docs/PRODUCT.md` Non-Goals and Decisions Log | They currently forbid sharing. They are updated with this PRD so that `decide` and `plan` do not flag a contradiction |
| Access model decision (`decide`) | Every FR depends on how shares are stored and checked |


## Open Questions

- How should access to a list be modelled and checked: a share table joined into each ownership check, a shared access helper replacing `_verify_list_access` and the per-route `user_id` filters, or another shape? To be closed by `decide`. Settled by `docs/adrs/ADR-002-list-access-check.md` (Accepted): one access helper, with storage in `docs/adrs/ADR-001-list-share-storage.md`.
- What status should a recipient's refused change get: 403 (they can see the list), or 404? Non-recipients get 404 for both lists and tasks (FR3). To be closed by `plan` or `decide`. Settled by `docs/adrs/ADR-002-list-access-check.md` (Accepted): 403 for a recipient.


## Decisions Log

| Decision | Rationale | Alternatives Considered |
|----------|-----------|-------------------------|
| Reverse the sharing Non-Goal, narrowing it to team and project features | The household-list problem needs sharing. Invitations, roles and edit access become deferred, not rejected | Reverse it entirely; keep it and drop the feature |
| Problem: household and errand lists another person needs | Interview choice | Status visibility for colleagues; joint work on one list |
| Outcome: the recipient always sees the current list | Interview choice | Fewer duplicate lists; recipients contribute |
| Scope: smallest MVP only | Matches the prototype stage. Later directions are listed as deferred in Out of Scope | Whole direction, phased; MVP plus edit access |
| Recipient: a registered user identified by email | No email can be sent (Proportionality), so only existing users can be reached | Anyone with a link; pending invite by email |
| Access: view only, with search | Serves the always-current view without conflicting edits | View and complete; full edit |
| Placement: a separate "Shared with me" sidebar group | Keeps the recipient's own lists and reordering untouched | Mixed into own lists; separate page |
| Ending a share: the owner removes, the recipient leaves | The owner controls access, and the recipient controls their sidebar | Owner removes only; automatic expiry |
| Email match: exact, as login | Sharing never picks a different user than the one who logs in with that email. Case handling stays GAP-D07 | Ignore case |
| An unknown email shows "No user with that email" | Clear feedback. Revealing that an email is registered is acceptable at prototype stage | A generic message |
| Freshness: on load or reload | No polling machinery. Reload is enough for errands | Live updates while open |
| Self-share and duplicate share are refused with a message | Neither has a meaning. Recommended in the playback and confirmed | Silent no-op |
| No design step before planning | Reuses the existing Shoelace dialog and sidebar patterns | Wireframes first (`ui-ux-design`) |
| Terms: Share, Recipient, Shared list | Recorded in `docs/UBIQUITOUS_LANGUAGE.md`. "Recipient" survives a later edit role, where "Viewer" would not | Share / Viewer / Shared list |
| A foreign task answers 404 for every non-owner, non-recipient, shared list or not | A 403 only for shared lists would reveal that a list is shared; this also closes GAP-D08 for non-recipients | Keep 403 for all foreign tasks |
| Open counts for shared lists in one query | Keeps the NFR Performance cap | Relax the cap to match the per-list pattern of own lists |
| Shared lists below 768px are out of scope (plan review Finding 5, 2026-12-03) | The app hides its sidebar on small screens for every list; mobile navigation is its own change | Show "Shared with me" on the `/app` empty state; build mobile navigation now |
