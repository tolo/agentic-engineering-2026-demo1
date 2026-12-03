# Ubiquitous Language

> Domain glossary for the Todo App. Use these exact terms in code, documentation, and discussion; avoid the listed synonyms.
>
> **Glossary and nothing else.** A term earns a row when getting its name wrong causes a defect – ambiguity, schema drift, misrouting. A row is one sentence under 200 characters: what the term is and where it lives. Mechanism, rationale, status, and open questions stay in the document that owns them – point, don't restate. A row that needs more is a spec in a cell.

<!-- No Domain Map yet, so clusters are domain themes and the Bounded Context column stays empty.
     Canonical terms settled with the team on 2026-12-02: Task (code identifier `Todo`), List (code identifier `TodoList`),
     User with Owner as its relation to a list, and Log in / Register / Log out. -->

## Identity and Access

| Term | Definition | Avoid (synonyms) | Bounded Context |
|------|-----------|-------------------|-----------------|
| User | A person who registers with an email and password and owns lists; `User` in `src/app/database.py`. | account | |
| Owner | The one user a list belongs to, recorded as `TodoList.user_id`. | creator, account | |
| Register | Create a user from email, password and password confirmation; `/register` page and `POST /auth/register`. | sign up, create account | |
| Log in | Start a session with email and password; `/login` page and `POST /auth/login`. | sign in, login (as a verb) | |
| Log out | End the current session; `POST /auth/logout`. | logout (as a verb), sign out | |
| Session | A user's logged-in state, held in memory and keyed by the `session_id` cookie; `src/app/core/deps.py`. | login (as a noun) | |
| Demo user | The seeded user `demo@example.com` with two sample lists, created at startup when absent; `seed_demo_data` in `src/app/main.py`. | test user, sample account | |

## Lists

| Term | Definition | Avoid (synonyms) | Bounded Context |
|------|-----------|-------------------|-----------------|
| List | A named, colored container of tasks owned by one user; code identifier `TodoList`, routes under `/api/lists`. | todo list, project, category | |
| Description | Optional free text saying what a list is for; `TodoList.description`. | note (that is a task's) | |
| Color | A list's hex color, shown in the sidebar and list header; `TodoList.color`. | label, tag | |
| Active list | The list selected in the sidebar and shown in the main area; `active_list` in templates. | current list, selected list | |
| Open count | The number of open tasks in a list, shown beside it in the sidebar; `_get_list_todo_count` in `src/app/routes/todos.py`. | todo count, item count | |
| Share | An owner's grant of read-only access to one list for one other user; see `docs/specs/let-people-share-their-lists/prd.md`. | invite, invitation, permission | |
| Recipient | A user a list is shared with; reads it but never changes it. | collaborator, member, guest, viewer | |
| Shared list | A list as a recipient sees it, under "Shared with me" in the sidebar. | shared todo list, guest list | |

## Tasks

| Term | Definition | Avoid (synonyms) | Bounded Context |
|------|-----------|-------------------|-----------------|
| Task | One thing to do in a list, with title, note, due date, priority and completion; code identifier `Todo`, routes under `/api/todos`. | todo, to-do, item | |
| Title | A task's required one-line name; `Todo.title`. | name (that is a list's) | |
| Note | Optional free text on a task; `Todo.note`. | notes, description (that is a list's) | |
| Quick add | Creating a task from its title alone in the field above the tasks; quick-add form, `POST /api/todos`. | add todo, new item | |
| Due date | The calendar day a task should be done by, without a time of day; `Todo.due_date`. | deadline, due time | |
| Priority | A task's importance: low, medium or high; `Todo.priority`. | importance, urgency | |
| Completed | A task marked done through its checkbox, with `completed_at` set; `PATCH /api/todos/{id}/toggle`. | done, finished, checked | |
| Open task | A task not yet completed (`is_completed` false). | incomplete, pending, active | |
| Overdue | An open task whose due date is before today; `is_overdue` in `src/app/utils.py`. | late, past due | |
| Due today | A task whose due date is today, completed or not; `is_due_today` in `src/app/utils.py`. | due now | |

## Ordering and Finding

| Term | Definition | Avoid (synonyms) | Bounded Context |
|------|-----------|-------------------|-----------------|
| Position | A list's place among its owner's lists, or a task's place in its list; `position` columns. | order, index, rank | |
| Reorder | Move a list or task to a new position by drag and drop; `POST /api/lists/reorder`, `POST /api/todos/{id}/reorder`. | sort, move | |
| Search | Find the tasks in one list whose title contains the query, ignoring case; `GET /api/todos/search`. | filter | |

## Overloaded Terms

No overloaded domain terms found: each word above means one thing across the scanned sources.

| Term | Context A | Meaning A | Context B | Meaning B |
|------|-----------|-----------|-----------|-----------|
