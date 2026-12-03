# Decisions

<!-- One Current ADRs row per ADR, keyed on its ID; the `andthen:decide` skill writes them.
     Status: Proposed | Accepted | Deprecated. A superseded row moves to Superseded; a rejected
     ADR leaves the index, and its file keeps the record. -->

## Current ADRs

| ID | Title | Status | Scope |
|----|-------|--------|-------|
| [ADR-001](adrs/ADR-001-list-share-storage.md) | Store list shares in a `list_shares` table | Accepted | Share storage schema for read-only list sharing |
| [ADR-002](adrs/ADR-002-list-access-check.md) | One list access helper for owners and recipients | Accepted | Access checks and refusal status on every list and todo route |

## Superseded

<!-- Never delete a superseded row: its lineage tells agents why the code is shaped as it is. -->

| Prior Decision | Superseded By | Notes |
|----------------|---------------|-------|
| Authorization – per-user ownership checked in every route, no sharing ([decisions-discovered.md](decisions-discovered.md)) | [ADR-002](adrs/ADR-002-list-access-check.md) | Read-only list sharing admits recipients on read routes |

## Still Current

<!-- Load-bearing choices that don't warrant an ADR, one bullet each:
     `- **<Topic>**: <decision + brief rationale>`. State each as it holds now, rewriting or
     deleting it when a later choice changes it; promote a contested one to an ADR. -->

None.

## Pending

<!-- Decisions under discussion, not yet accepted. -->

None.
