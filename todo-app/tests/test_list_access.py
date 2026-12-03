"""Tests for the list access helper and the shared-lists query."""

from app.core.access import (
    get_list_access,
    get_shared_lists,
    owner_refusal_status,
    refusal_message,
)
from app.database import ListShare, Todo


class TestGetListAccess:
    """Tests for get_list_access."""

    def test_roles_and_no_access(self, db_session, make_user, make_list, share_list):
        """Only the owner and a recipient get the list back, each with their own role."""
        owner = make_user("a@example.com")
        recipient = make_user("b@example.com")
        stranger = make_user("d@example.com")
        todo_list = make_list(owner, "Groceries")
        share_list(todo_list, recipient)
        # A share on another list must not open this one.
        share_list(make_list(owner, "Secrets", position=1), stranger)

        assert get_list_access(db_session, todo_list.id, owner.id) == (todo_list, "owner")
        assert get_list_access(db_session, todo_list.id, recipient.id) == (todo_list, "recipient")
        assert get_list_access(db_session, todo_list.id, stranger.id) == (None, None)
        assert get_list_access(db_session, "no-such-list", owner.id) == (None, None)

    def test_share_row_for_missing_list_grants_nothing(self, db_session, make_user):
        """A stray share row must not grant access, because the list itself is loaded."""
        recipient = make_user("b@example.com")
        db_session.add(ListShare(list_id="gone", recipient_id=recipient.id))
        db_session.commit()

        assert get_list_access(db_session, "gone", recipient.id) == (None, None)

    def test_owner_refusal_status(self):
        """A recipient is refused with 403, anyone else without a role with 404."""
        assert owner_refusal_status("owner") is None
        assert owner_refusal_status("recipient") == 403
        assert owner_refusal_status(None) == 404

    def test_refusal_message(self):
        """A missing list or task keeps the route's own 'not found' text; only a recipient hears 'Not authorized'."""
        assert refusal_message(404, "Todo not found") == "Todo not found"
        assert refusal_message(403, "Todo not found") == "Not authorized"


class TestSharedLists:
    """Tests for get_shared_lists."""

    def test_owner_email_open_count_and_order(
        self, db_session, make_user, make_list, share_list
    ):
        """Rows carry owner email and open count, ordered by list name then owner email."""
        recipient = make_user("b@example.com")
        owner_z = make_user("z@example.com")
        owner_a = make_user("a@example.com")
        zed = make_list(owner_z, "Groceries", todos=["Milk", "Eggs"])
        aye = make_list(owner_a, "Groceries", todos=["Bread", "Done"])
        empty = make_list(owner_a, "Archive")
        db_session.query(Todo).filter(Todo.title == "Done").update({"is_completed": True})
        db_session.commit()
        for shared in (zed, aye, empty):
            share_list(shared, recipient)
        # Not shared with the recipient, so it must not appear.
        make_list(owner_a, "Private", todos=["Secret"])

        rows = get_shared_lists(db_session, recipient.id)

        assert [(r.name, r.owner_email, r.open_count) for r in rows] == [
            ("Archive", "a@example.com", 0),
            ("Groceries", "a@example.com", 1),
            ("Groceries", "z@example.com", 2),
        ]
        assert rows[1].id == aye.id and rows[1].color == aye.color

    def test_other_recipients_shares_are_absent(
        self, db_session, make_user, make_list, share_list
    ):
        """A share addressed to someone else never shows in the viewer's rows."""
        recipient = make_user("b@example.com")
        other = make_user("c@example.com")
        owner = make_user("a@example.com")
        mine = make_list(owner, "Groceries")
        share_list(mine, recipient)
        share_list(make_list(owner, "Secrets", position=1), other)

        rows = get_shared_lists(db_session, recipient.id)

        assert [r.id for r in rows] == [mine.id]

    def test_one_statement_for_any_number_of_lists(
        self, db_session, make_user, make_list, share_list, count_statements
    ):
        """Open counts come from one statement, not one per shared list."""
        recipient = make_user("b@example.com")
        owner = make_user("a@example.com")
        lists = [make_list(owner, f"List {i}", todos=["x", "y"]) for i in range(3)]
        recipient_id = recipient.id

        share_list(lists[0], recipient)
        db_session.expire_all()
        with count_statements() as one:
            get_shared_lists(db_session, recipient_id)

        share_list(lists[1], recipient)
        share_list(lists[2], recipient)
        db_session.expire_all()
        with count_statements() as three:
            rows = get_shared_lists(db_session, recipient_id)

        assert len(rows) == 3
        assert len(one) == len(three) == 1
