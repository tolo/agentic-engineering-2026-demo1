# Project Learnings

<!-- Traps only, one bullet each: `- **<title>** – <trap + fix>`. Admit a trap only if the code
     and git history don't carry it, it outlives the current initiative, and a frontier model
     doesn't know it or it was made here more than once anyway; an initiative-only trap goes in
     that initiative's PRD, plan, or FIS. Where a lint rule, type, or test could catch the trap,
     the fix names that check, because a red check is enforced and a bullet is not. Before
     appending, check for a reworded duplicate. Delete an entry once a check encodes it. -->

## Testing

- **Access tests whose fixtures lack the forbidden value pass against a broken filter** – an absence or privacy test proves nothing unless its data holds what must stay hidden: a stranger with no shares at all cannot catch a dropped `ListShare.list_id == list_id`, and a group test with one recipient cannot catch a dropped `recipient_id` filter. Made twice in the list-sharing work, both caught only by mutation. Give the "outsider" a share on another list, and the viewer a neighbour whose rows must not appear; prove the test by removing the filter in a copy and watching it fail.

## Framework Patterns

- **htmx refocusing a swapped-out Shoelace `sl-input` aborts the swap** – after a request from a form whose `sl-input` has focus, htmx refocuses the fresh element; Shoelace's `focus()` throws (`this.input` is null before first render), htmx raises `htmx:swapError`, and nothing after the swap (new handlers, rows) is wired. Blur before the request (`hx-on::before-request="document.activeElement.blur()"`), and expect the same with `autofocus` on swapped-in Shoelace inputs. Guarded by `test_share_form_drops_focus_before_its_swap` (markup only; no browser suite).
