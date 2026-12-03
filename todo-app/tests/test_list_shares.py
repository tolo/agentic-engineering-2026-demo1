"""Tests for list sharing: storage, the share dialog, read-only viewing and the sidebar group."""

import re
from datetime import datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.database import ListShare, Todo

# What a recipient must never be offered, as it appears in the rendered HTML.
CHANGE_CONTROLS = [
    "hx-patch",
    "todo-drag-handle",
    "edit-todo-btn",
    "delete-todo-btn",
    "quick-add-form",
    "edit-list-header-btn",
    "delete-list-header-btn",
    "share-list-header-btn",
]


def _main_content(page: str) -> str:
    """The part of a full page that holds the active list."""
    return page.split('id="main-content"', 1)[1]


def _sidebar(page: str) -> str:
    """The part of a full page that holds the sidebar."""
    return page.split("<aside", 1)[1].split("</aside>", 1)[0]


def _shares(db_session, list_id):
    """The recipient ids a list is shared with, read back from the database."""
    db_session.expire_all()
    return [s.recipient_id for s in db_session.query(ListShare).filter_by(list_id=list_id)]


class TestListShareStorage:
    """Tests for the list_shares table (ADR-001)."""

    def test_one_share_per_list_and_recipient(
        self, db_session, make_user, make_list, share_list
    ):
        """A second row for the same list and recipient is rejected."""
        owner, recipient = make_user("a@example.com"), make_user("b@example.com")
        todo_list = make_list(owner, "Groceries")
        share_list(todo_list, recipient)

        db_session.add(ListShare(list_id=todo_list.id, recipient_id=recipient.id))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    def test_deleting_a_list_deletes_its_shares(
        self, db_session, make_user, make_list, share_list
    ):
        """The ORM cascade removes the shares, since SQLite foreign keys are off."""
        owner, recipient = make_user("a@example.com"), make_user("b@example.com")
        todo_list = make_list(owner, "Groceries")
        share_list(todo_list, recipient)

        db_session.delete(todo_list)
        db_session.commit()

        assert db_session.query(ListShare).count() == 0

    def test_sharing_again_after_removal_inserts_a_fresh_row(
        self, db_session, make_user, make_list, share_list
    ):
        """Nothing from an earlier share carries over (PRD Edge Cases)."""
        owner, recipient = make_user("a@example.com"), make_user("b@example.com")
        todo_list = make_list(owner, "Groceries")
        first = share_list(todo_list, recipient)
        first_id = first.id
        db_session.delete(first)
        db_session.commit()

        second = share_list(todo_list, recipient)

        assert second.id != first_id
        assert db_session.query(ListShare).count() == 1


class TestCreateShare:
    """Tests for POST /api/lists/{id}/shares, one per refusal and the success path."""

    @pytest.fixture
    def setup(self, db_session, client, make_user, make_list, login_as):
        owner = make_user("a@example.com")
        users = {
            "owner": owner,
            "b": make_user("b@example.com"),
            "c": make_user("c@example.com"),
            "d": make_user("d@example.com"),
        }
        users["list"] = make_list(owner, "Groceries")
        login_as(owner)
        return users

    def _post(self, client, list_id, email):
        return client.post(f"/api/lists/{list_id}/shares", data={"email": email})

    def test_share_with_registered_user_adds_recipient(self, client, db_session, setup):
        """S03: the registered user becomes a recipient and shows in the dialog."""
        response = self._post(client, setup["list"].id, "c@example.com")

        assert response.status_code == 200
        assert _shares(db_session, setup["list"].id) == [setup["c"].id]
        assert b"c@example.com" in response.content
        assert "HX-Retarget" not in response.headers

    def test_unknown_email_refused_case_included(
        self, client, db_session, setup, share_list
    ):
        """S04: a miss, or a different case, shows the message in the error slot only."""
        share_list(setup["list"], setup["b"])

        for typed in ("nobody@example.com", "B@example.com"):
            response = self._post(client, setup["list"].id, typed)

            assert response.status_code == 200
            assert b"No user with that email" in response.content
            # Swapped into the error slot, so the email field and recipient rows are untouched.
            assert response.headers["HX-Retarget"] == "#share-error"
            assert b'name="email"' not in response.content
            assert _shares(db_session, setup["list"].id) == [setup["b"].id]

        dialog = client.get(f"/api/lists/{setup['list'].id}/shares")
        assert b"b@example.com" in dialog.content

    def test_invalid_email_refused_with_registers_message(self, client, db_session, setup):
        """S05: same message as register, and no share."""
        response = self._post(client, setup["list"].id, "not-an-email")

        assert b"Invalid email format" in response.content
        assert response.headers["HX-Retarget"] == "#share-error"
        assert _shares(db_session, setup["list"].id) == []

    def test_sharing_with_the_owner_refused(self, client, db_session, setup):
        """S06: a list cannot be shared with its owner."""
        response = self._post(client, setup["list"].id, "a@example.com")

        assert b"A list cannot be shared with its owner" in response.content
        assert _shares(db_session, setup["list"].id) == []

    def test_second_share_with_same_recipient_refused(
        self, client, db_session, setup, share_list
    ):
        """S07: the list keeps exactly one share with that user."""
        share_list(setup["list"], setup["b"])

        response = self._post(client, setup["list"].id, "b@example.com")

        assert b"Already shared with b@example.com" in response.content
        assert _shares(db_session, setup["list"].id) == [setup["b"].id]

    def test_only_the_owner_can_share(
        self, client, db_session, setup, share_list, login_as
    ):
        """S08: recipient 403, stranger and missing list 404, and never a share."""
        share_list(setup["list"], setup["b"])

        login_as(setup["b"])
        assert self._post(client, setup["list"].id, "c@example.com").status_code == 403

        login_as(setup["d"])
        assert self._post(client, setup["list"].id, "c@example.com").status_code == 404
        assert self._post(client, "no-such-list", "c@example.com").status_code == 404

        assert _shares(db_session, setup["list"].id) == [setup["b"].id]


class TestShareDialog:
    """Tests for the owner's Share control and dialog contents."""

    def test_owner_sees_share_control_and_dialog_contents(
        self, client, make_user, make_list, share_list, login_as
    ):
        """S02: the control is on the page and fragment; the dialog lists the recipients."""
        owner, recipient = make_user("a@example.com"), make_user("b@example.com")
        shared = make_list(owner, "Groceries")
        empty = make_list(owner, "Empty")
        share_list(shared, recipient)
        login_as(owner)

        page = client.get(f"/app/lists/{shared.id}").text
        fragment = client.get(f"/api/lists/{shared.id}").text
        for html in (page, fragment):
            assert "share-list-header-btn" in html
            assert f'hx-get="/api/lists/{shared.id}/shares"' in html
        assert 'id="share-dialog"' in page

        dialog = client.get(f"/api/lists/{shared.id}/shares").text
        assert 'name="email"' in dialog
        assert dialog.count('class="share-recipient"') == 1
        assert "b@example.com" in dialog

        none_yet = client.get(f"/api/lists/{empty.id}/shares").text
        assert 'name="email"' in none_yet
        assert 'class="share-recipient"' not in none_yet

    def test_dialog_is_refused_to_non_owners(
        self, client, make_user, make_list, share_list, login_as
    ):
        """The dialog fragment never leaks recipients: recipient 403, stranger and missing 404."""
        owner, recipient = make_user("a@example.com"), make_user("b@example.com")
        stranger = make_user("d@example.com")
        todo_list = make_list(owner, "Groceries")
        share_list(todo_list, recipient)

        login_as(recipient)
        response = client.get(f"/api/lists/{todo_list.id}/shares")
        assert response.status_code == 403
        assert b"b@example.com" not in response.content

        login_as(stranger)
        assert client.get(f"/api/lists/{todo_list.id}/shares").status_code == 404
        assert client.get("/api/lists/no-such-list/shares").status_code == 404


@pytest.fixture
def shared_list_setup(db_session, client, make_user, make_list, share_list, login_as):
    """A shared list with an overdue, a due-today and a completed task, and its recipient."""
    owner, recipient = make_user("a@example.com"), make_user("b@example.com")
    todo_list = make_list(
        owner, "Groceries", description="Weekly shop", todos=["Milk", "Bread", "Done"]
    )
    todos = {t.title: t for t in db_session.query(Todo).filter_by(list_id=todo_list.id)}
    todos["Milk"].due_date = datetime.now() - timedelta(days=3)
    todos["Bread"].due_date = datetime.now()
    todos["Done"].is_completed = True
    db_session.commit()
    share_list(todo_list, recipient)
    login_as(recipient)
    return {"owner": owner, "recipient": recipient, "list": todo_list, "todos": todos}


class TestSharedListReadOnly:
    """Tests for a recipient reading a shared list (S12 to S14)."""

    def test_page_and_fragment_show_the_list_without_change_controls(
        self, client, shared_list_setup
    ):
        """S12: current content in the owner's order and markings, nothing to change."""
        todo_list = shared_list_setup["list"]
        page = client.get(f"/app/lists/{todo_list.id}")
        fragment = client.get(f"/api/lists/{todo_list.id}")

        for html in (_main_content(page.text), fragment.text):
            assert "Groceries" in html and "Weekly shop" in html
            assert html.index("Milk") < html.index("Bread") < html.index("Done")
            assert "<sl-checkbox disabled" in html
            for control in CHANGE_CONTROLS:
                assert control not in html, control
        # The sidebar of a recipient without own lists carries no list controls either.
        sidebar = _sidebar(page.text)
        for control in ("drag-handle", "edit-list-btn", "delete-list-btn"):
            assert control not in sidebar, control

    def test_marking_matches_the_owners_view(self, client, shared_list_setup, login_as):
        """The recipient sees the same overdue and due-today classes as the owner."""
        todo_list = shared_list_setup["list"]
        recipient_html = client.get(f"/api/lists/{todo_list.id}").text
        login_as(shared_list_setup["owner"])
        owner_html = client.get(f"/api/lists/{todo_list.id}").text

        def marks(html):
            return re.findall(r'class="todo-item ([^"]*)"', html)

        assert [m.split() for m in marks(recipient_html)] == [m.split() for m in marks(owner_html)]
        assert any("overdue" in m for m in marks(recipient_html))
        assert any("due-today" in m for m in marks(recipient_html))

    def test_owner_still_sees_all_controls(self, client, shared_list_setup, login_as):
        """Read-only is for recipients: the owner keeps every control plus Share."""
        login_as(shared_list_setup["owner"])
        html = client.get(f"/api/lists/{shared_list_setup['list'].id}").text

        for control in CHANGE_CONTROLS:
            assert control in html, control

    def test_empty_shared_list_drops_the_add_prompt(
        self, client, make_list, share_list, shared_list_setup, login_as
    ):
        """A recipient has no quick add, so the empty state must not point at one."""
        empty = make_list(shared_list_setup["owner"], "Empty")
        share_list(empty, shared_list_setup["recipient"])

        recipient_html = client.get(f"/api/lists/{empty.id}").text
        assert "No todos yet." in recipient_html
        assert "Add your first task" not in recipient_html

        login_as(shared_list_setup["owner"])
        assert "Add your first task above!" in client.get(f"/api/lists/{empty.id}").text

    def test_search_returns_matches_without_controls(self, client, shared_list_setup):
        """S13: only the matching task, a disabled checkbox, and the no-match text."""
        list_id = shared_list_setup["list"].id

        hit = client.get("/api/todos/search", params={"list_id": list_id, "q": "mi"}).text
        assert "Milk" in hit and "Bread" not in hit
        assert "<sl-checkbox disabled" in hit
        for control in CHANGE_CONTROLS:
            assert control not in hit, control

        miss = client.get("/api/todos/search", params={"list_id": list_id, "q": "zzz"}).text
        assert 'No todos match "zzz"' in miss

    def test_single_task_fragment_is_read_only(self, client, shared_list_setup):
        """S14: note, due date and priority show; no edit, delete or drag; disabled checkbox."""
        milk = shared_list_setup["todos"]["Milk"]

        response = client.get(f"/api/todos/{milk.id}")

        assert response.status_code == 200
        assert "Milk" in response.text and "Low" in response.text
        assert re.search(r"[A-Z][a-z]{2} \d{2}, \d{4}", response.text)
        assert "<sl-checkbox disabled" in response.text
        for control in CHANGE_CONTROLS:
            assert control not in response.text, control


class TestStrangerReads:
    """Tests for S15: a user without access cannot tell the list or its tasks exist."""

    def _reads(self, client, list_id, todo_id):
        return {
            "page": client.get(f"/app/lists/{list_id}", follow_redirects=False),
            "fragment": client.get(f"/api/lists/{list_id}"),
            "search": client.get("/api/todos/search", params={"list_id": list_id, "q": ""}),
            "todo": client.get(f"/api/todos/{todo_id}"),
        }

    def test_answers_equal_those_for_a_nonexistent_list(
        self, client, shared_list_setup, make_user, login_as
    ):
        """Stranger gets redirect or 404 with the same bodies as for ids that do not exist."""
        stranger = make_user("d@example.com")
        login_as(stranger)

        real = self._reads(
            client, shared_list_setup["list"].id, shared_list_setup["todos"]["Milk"].id
        )
        missing = self._reads(client, "no-such-list", "no-such-todo")

        assert real["page"].status_code == 302
        assert real["page"].headers["location"] == "/app"
        assert real["fragment"].status_code == 404 and b"List not found" in real["fragment"].content
        assert real["search"].status_code == 404 and b"List not found" in real["search"].content
        assert real["todo"].status_code == 404 and b"Todo not found" in real["todo"].content
        for name, response in real.items():
            assert response.status_code == missing[name].status_code, name
            assert response.content == missing[name].content, name
            assert response.headers.get("location") == missing[name].headers.get("location"), name
        assert b"Milk" not in b"".join(r.content for r in real.values())


class TestSharedWithMe:
    """Tests for the sidebar group (S09 to S11)."""

    def test_group_lists_shared_lists_below_own_lists(
        self, client, db_session, make_user, make_list, share_list, login_as
    ):
        """S09: own lists unchanged, then name-then-owner ordered entries with count and owner."""
        recipient = make_user("b@example.com")
        owner_z, owner_a = make_user("z@example.com"), make_user("a@example.com")
        home = make_list(recipient, "Home", position=0)
        make_list(recipient, "Work", position=1)
        zed = make_list(owner_z, "Groceries", description="Zed shop", todos=["x", "y"])
        aye = make_list(owner_a, "Groceries", description="Aye shop", todos=["x", "done"])
        db_session.query(Todo).filter_by(list_id=aye.id, title="done").update(
            {"is_completed": True}
        )
        db_session.commit()
        share_list(zed, recipient)
        share_list(aye, recipient)
        login_as(recipient)

        sidebar = _sidebar(client.get(f"/app/lists/{aye.id}").text)
        own, group = sidebar.split('id="shared-lists"')

        assert own.index("Home") < own.index("Work")
        assert "Shared with me" in group
        assert group.index("a@example.com") < group.index("z@example.com")
        assert re.findall(r'class="list-count"[^>]*>(\d+)<', group) == ["1", "2"]
        assert "Zed shop" not in group and "Aye shop" not in group
        for control in ("drag-handle", "edit-list-btn", "delete-list-btn", "leave"):
            assert control not in group, control
        # Only the open list's entry is active.
        entries = re.findall(r'<div class="(list-item[^"]*)"\s+id="list-([^"]+)"', group)
        assert {i: "active" in c for c, i in entries} == {aye.id: True, zed.id: False}
        # Shared entries stay out of the reorderable form.
        assert zed.id not in own and aye.id not in own
        assert home.id in own

    def test_no_group_without_shares(self, client, make_user, make_list, login_as):
        """S10: a user who receives nothing sees no group."""
        user = make_user("b@example.com")
        own = make_list(user, "Home")
        login_as(user)

        assert "Shared with me" not in client.get(f"/app/lists/{own.id}").text

    def test_recipient_without_own_lists_gets_the_group(
        self, client, make_user, make_list, share_list, login_as
    ):
        """S11: the empty state shows with the group, and /app does not redirect."""
        owner, recipient = make_user("a@example.com"), make_user("b@example.com")
        share_list(make_list(owner, "Groceries"), recipient)
        login_as(recipient)

        response = client.get("/app", follow_redirects=False)

        assert response.status_code == 200
        assert "Select a list to get started" in response.text
        assert "Shared with me" in response.text and "a@example.com" in response.text

    def test_page_statements_do_not_grow_with_shared_lists(
        self,
        client, db_session, make_user, make_list, share_list, login_as, count_statements,
    ):
        """SC02 at page level: a per-list query in the template would show up here."""
        recipient, owner = make_user("b@example.com"), make_user("a@example.com")
        home = make_list(recipient, "Home", todos=["x"])
        lists = [make_list(owner, f"List {i}", todos=["x", "y"]) for i in range(3)]
        login_as(recipient)

        def statements():
            db_session.expire_all()
            with count_statements() as issued:
                response = client.get(f"/app/lists/{home.id}")
            assert response.status_code == 200
            return len(issued)

        share_list(lists[0], recipient)
        one = statements()
        share_list(lists[1], recipient)
        share_list(lists[2], recipient)
        three = statements()

        assert one == three


class TestShareJourney:
    """The walking skeleton, end to end."""

    def test_owner_shares_and_recipient_reads(
        self, client, make_user, make_list, login_as
    ):
        """S01: share, a later owner change, then the recipient opens, searches and reloads."""
        owner, recipient = make_user("a@example.com"), make_user("b@example.com")
        groceries = make_list(owner, "Groceries", todos=["Milk"])

        login_as(owner)
        shared = client.post(
            f"/api/lists/{groceries.id}/shares", data={"email": "b@example.com"}
        )
        assert shared.status_code == 200
        added = client.post("/api/todos", data={"list_id": groceries.id, "title": "Eggs"})
        assert added.status_code == 200

        login_as(recipient)
        home = client.get("/app", follow_redirects=False)
        assert home.status_code == 200 and "Groceries" in _sidebar(home.text)

        opened = client.get(f"/app/lists/{groceries.id}")
        assert "Milk" in opened.text and "Eggs" in opened.text

        found = client.get("/api/todos/search", params={"list_id": groceries.id, "q": "eg"})
        assert "Eggs" in found.text and "Milk" not in found.text

        reloaded = client.get(f"/app/lists/{groceries.id}")
        assert "Eggs" in reloaded.text
        # Full pages are checked from the main area on: a recipient's own sidebar is not under test.
        for html in (_main_content(opened.text), found.text, _main_content(reloaded.text)):
            for control in CHANGE_CONTROLS:
                assert control not in html, control
