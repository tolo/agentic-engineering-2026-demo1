# Product Vision: Todo App

> **Source**: course seed for the Agentic Software Engineering 2026 foundation labs

## Vision
A personal todo app for one person's own lists, which they can let another user read: capture a task in a second, find it again by name, and see what is due today or overdue at a glance.

## Problem Statement
People keep tasks in several places (notes, mail, paper) and lose track of what is due. Heavy project tools are too much for personal lists, and a plain notes file shows no due dates or priorities.

## Target Users & Personas
- **Individual planner** – keeps a few lists (work, personal) for their own tasks, adds items quickly during the day, checks due dates in the morning.

## Value Propositions
- Adding a todo takes one field and Enter.
- Overdue and due-today items stand out without opening them.
- Lists stay private to their owner unless the owner shares one, and a recipient can only read it.

## Product Principles
- Personal before collaborative: every feature works for one person on their own lists.
- Fast capture over rich structure: the quick-add path stays one field.

## Non-Goals
- Team or project management features (assignment, workflows, reporting).
- Native mobile apps; the responsive web UI is the mobile experience.

## Proportionality
- **Stage**: prototype
- **Scale**: a handful of users · small per-user data · one process with one SQLite file · course maintainers
- **Standing technical non-goals**: no external services (no email sending, no third-party APIs); no second process, database, or job runner

## Success Metrics
### North Star
- Todos completed per active user per week.
### Leading Indicators
- Share of todos created through quick-add.
- Share of todos with a due date.

## Strategic Constraints
- **Business**: none recorded.
- **Regulatory**: none recorded.
- **Technical**: none recorded.

## Roadmap Themes
- **Personal productivity** – search, due dates and priorities that help one person plan their day.

## Open Questions
- Area to revisit: reminders – whether due-date alerts belong in the app at all.

## Decisions Log
| Decision | Rationale | Date |
|----------|-----------|------|
| ~~Lists are private to their owner~~ (superseded 2026-12-02 by read-only list sharing) | Keeps the product personal and the data model simple | 2026-11-09 |
| Owners may share a list read-only with registered users; team and project features stay out, while edit access, invitations and roles are deferred, not rejected | Household lists need an always-current view for a second person (`docs/specs/let-people-share-their-lists/prd.md`) | 2026-12-02 |
