"""Route-by-route access tests: recipients are refused, strangers see nothing, owners keep every change.

One route table feeds the recipient tests, the stranger tests and the coverage guard,
so a route cannot be tested in one place and forgotten in another (PRD NFR Security).
"""

from collections import namedtuple

from app.database import ListShare, Todo, TodoList
from app.main import app

# group: "todo" routes resolve a list through a todo or a list_id field, "list" routes through the path.
# change: the route alters data, so a recipient is refused (403) rather than served.
# fields: form data (query string for GET), formatted with the ids under test.
Route = namedtuple("Route", "name method path fields change group")

ROUTES = [
    Route("search", "GET", "/api/todos/search", {"list_id": "{list_id}", "q": "a"}, False, "todo"),
    Route("create_todo", "POST", "/api/todos", {"list_id": "{list_id}", "title": "Eggs"}, True, "todo"),
    Route("get_todo", "GET", "/api/todos/{todo_id}", {}, False, "todo"),
    Route("update_todo", "PUT", "/api/todos/{todo_id}", {"title": "Hacked"}, True, "todo"),
    Route("toggle_todo", "PATCH", "/api/todos/{todo_id}/toggle", {}, True, "todo"),
    Route("delete_todo", "DELETE", "/api/todos/{todo_id}", {}, True, "todo"),
    Route("reorder_todo", "POST", "/api/todos/{todo_id}/reorder", {"position": "1"}, True, "todo"),
    Route("list_page", "GET", "/app/lists/{list_id}", {}, False, "list"),
    Route("get_list", "GET", "/api/lists/{list_id}", {}, False, "list"),
    Route("update_list", "PUT", "/api/lists/{list_id}", {"name": "Hacked"}, True, "list"),
    Route("delete_list", "DELETE", "/api/lists/{list_id}", {}, True, "list"),
]
BY_NAME = {route.name: route for route in ROUTES}

# Routes the table does not hold, each with its reason. A prefix entry exempts everything under it.
EXEMPT = {
    ("GET", "/api/lists"): "queries only the user's own lists",
    ("POST", "/api/lists"): "creates a list, so there is no list to resolve",
    ("POST", "/api/lists/reorder"): "own-list queries; test_list_reorder_skips_shared_list proves it",
}
EXEMPT_PREFIXES = {
    "/api/lists/{list_id}/shares": "share router, refusal tests live with the share stories",
}
COVERED_PREFIXES = ("/api/lists", "/api/todos", "/app/lists")


def send(client, route, ids, **overrides):
    """Send the route's request with the ids filled in; `overrides` replace form fields."""
    fields = {**route.fields, **overrides}
    fields = {key: value.format(**ids) for key, value in fields.items()}
    path = route.path.format(**ids)
    if route.method == "GET":
        return client.request("GET", path, params=fields, follow_redirects=False)
    return client.request(route.method, path, data=fields, follow_redirects=False)


def snapshot(db_session):
    """Every column of every list, todo and share row, read fresh from the database."""
    db_session.expire_all()
    rows = {}
    for model in (TodoList, Todo, ListShare):
        rows[model.__tablename__] = {
            row.id: {col.name: getattr(row, col.name) for col in model.__table__.columns}
            for row in db_session.query(model).all()
        }
    return rows


def routes_where(**match):
    """Table rows whose fields equal every given value."""
    return [route for route in ROUTES if all(getattr(route, k) == v for k, v in match.items())]


class Shared:
    """Owner a, recipient b and stranger d around a's shared list "Groceries" and unshared "Secrets"."""

    def __init__(self, make_user, make_list, share_list):
        self.a = make_user("a@example.com")
        self.b = make_user("b@example.com")
        self.d = make_user("d@example.com")
        self.groceries = make_list(self.a, "Groceries", todos=["Milk", "Bread"])
        self.secrets = make_list(self.a, "Secrets", todos=["Hidden"], position=1)
        share_list(self.groceries, self.b)

    def ids(self, todo_list):
        """The list's id and its first task's id, as the route table's placeholders."""
        todo = sorted(todo_list.todos, key=lambda t: t.position)[0]
        return {"list_id": todo_list.id, "todo_id": todo.id}


MISSING = {"list_id": "no-such-list", "todo_id": "no-such-todo"}


class TestRecipientChanges:
    """A recipient's change attempts are refused with 403 and leave the database as it was."""

    def test_todo_changes_refused_database_unchanged(
        self, client, db_session, login_as, make_user, make_list, share_list
    ):
        """Create, edit, toggle, delete and move each answer 403: the server, not hidden buttons, keeps lists read-only."""
        world = Shared(make_user, make_list, share_list)
        ids = world.ids(world.groceries)
        before = snapshot(db_session)
        login_as(world.b)

        for route in routes_where(group="todo", change=True):
            response = send(client, route, ids)
            assert response.status_code == 403, route.name

        assert snapshot(db_session) == before

    def test_todo_refusal_precedes_validation(
        self, client, db_session, login_as, make_user, make_list, share_list
    ):
        """An empty title is refused with 403, not the validation message, so a recipient learns nothing from validation."""
        world = Shared(make_user, make_list, share_list)
        ids = world.ids(world.groceries)
        before = snapshot(db_session)
        login_as(world.b)

        for name in ("create_todo", "update_todo"):
            route = BY_NAME[name]
            response = send(client, route, ids, title="")
            assert response.status_code == 403, name
            assert b"required" not in response.content

        assert snapshot(db_session) == before

    def test_list_edit_and_delete_refused_database_unchanged(
        self, client, db_session, login_as, make_user, make_list, share_list
    ):
        """List edit and delete answer 403 and keep the list, its tasks and its shares."""
        world = Shared(make_user, make_list, share_list)
        ids = world.ids(world.groceries)
        before = snapshot(db_session)
        login_as(world.b)

        for route in routes_where(group="list", change=True):
            response = send(client, route, ids)
            assert response.status_code == 403, route.name

        assert snapshot(db_session) == before

    def test_list_refusal_precedes_validation(
        self, client, db_session, login_as, make_user, make_list, share_list
    ):
        """An empty list name is refused with 403, not the validation message."""
        world = Shared(make_user, make_list, share_list)
        ids = world.ids(world.groceries)
        before = snapshot(db_session)
        login_as(world.b)

        route = BY_NAME["update_list"]
        response = send(client, route, ids, name="")

        assert response.status_code == 403
        assert b"required" not in response.content
        assert snapshot(db_session) == before

    def test_list_reorder_skips_shared_list(
        self, client, db_session, login_as, make_user, make_list, share_list
    ):
        """The list reorder moves only the recipient's own lists, because it queries by owner."""
        world = Shared(make_user, make_list, share_list)
        home = make_list(world.b, "Home", position=0)
        work = make_list(world.b, "Work", position=1)
        shared_position = world.groceries.position
        before = snapshot(db_session)
        login_as(world.b)

        response = client.post(
            "/api/lists/reorder",
            data={"list_id": [work.id, world.groceries.id, home.id]},
        )

        assert response.status_code == 200
        after = snapshot(db_session)
        assert after["todo_lists"][work.id]["position"] == 0
        assert after["todo_lists"][home.id]["position"] == 2
        assert after["todo_lists"][world.groceries.id]["position"] == shared_position
        # Nothing but those two positions (and their updated_at stamps) changed.
        for table, rows in before.items():
            for row_id, row in rows.items():
                if row_id in (work.id, home.id):
                    continue
                assert after[table][row_id] == row, (table, row_id)


class TestStrangerRoutes:
    """A user with no role on a list gets the answer for a list or task that does not exist."""

    def assert_answers_as_missing(self, client, db_session, world, routes):
        """Each route answers both of a's lists exactly as an unknown id, never 403, and changes nothing."""
        before = snapshot(db_session)
        for route in routes:
            missing = send(client, route, MISSING)
            for todo_list in (world.groceries, world.secrets):
                answer = send(client, route, world.ids(todo_list))
                where = (route.name, todo_list.name)
                assert answer.status_code != 403, where
                assert answer.status_code == missing.status_code, where
                assert answer.content == missing.content, where
                assert answer.headers.get("location") == missing.headers.get("location"), where
        assert snapshot(db_session) == before

    def test_todo_routes_answer_as_missing(
        self, client, db_session, login_as, make_user, make_list, share_list
    ):
        """Search, create and every task route say 'not found' for a stranger, as for an unknown id, never 403."""
        world = Shared(make_user, make_list, share_list)
        login_as(world.d)

        self.assert_answers_as_missing(client, db_session, world, routes_where(group="todo"))

        # The missing answers themselves: 404 with the text that hides the task's existence.
        ids = world.ids(world.groceries)
        for name, text in (("search", b"List not found"), ("create_todo", b"List not found"),
                           ("get_todo", b"Todo not found"), ("update_todo", b"Todo not found"),
                           ("toggle_todo", b"Todo not found")):
            response = send(client, BY_NAME[name], ids)
            assert response.status_code == 404 and text in response.content, name
        for name in ("delete_todo", "reorder_todo"):
            response = send(client, BY_NAME[name], ids)
            assert response.status_code == 404 and response.content == b"", name

    def test_list_routes_answer_as_missing(
        self, client, db_session, login_as, make_user, make_list, share_list
    ):
        """The list page, fragment, edit and delete answer a stranger as for an unknown list."""
        world = Shared(make_user, make_list, share_list)
        login_as(world.d)

        self.assert_answers_as_missing(client, db_session, world, routes_where(group="list"))

        ids = world.ids(world.groceries)
        page = send(client, BY_NAME["list_page"], ids)
        assert page.status_code == 302 and page.headers["location"] == "/app"
        for name in ("get_list", "update_list"):
            response = send(client, BY_NAME[name], ids)
            assert response.status_code == 404 and b"List not found" in response.content, name
        response = send(client, BY_NAME["delete_list"], ids)
        assert response.status_code == 404

    def test_recipient_of_another_list_sees_an_unshared_list_as_missing(
        self, client, db_session, login_as, make_user, make_list, share_list
    ):
        """b holds a share on Groceries only, so on a's unshared Secrets every route answers as for an unknown id, never 403."""
        world = Shared(make_user, make_list, share_list)
        login_as(world.b)
        before = snapshot(db_session)

        for route in ROUTES:
            missing = send(client, route, MISSING)
            answer = send(client, route, world.ids(world.secrets))
            assert answer.status_code != 403, route.name
            assert answer.status_code == missing.status_code, route.name
            assert answer.content == missing.content, route.name
            assert answer.headers.get("location") == missing.headers.get("location"), route.name
        assert snapshot(db_session) == before


class TestOwnerOfSharedList:
    """Sharing a list takes nothing away from its owner."""

    def run_owner_changes(self, client, todo_list):
        """Run every owner change on a list's first task (Milk) and return each route's status."""
        milk, bread = sorted(todo_list.todos, key=lambda t: t.position)
        ids = {"list_id": todo_list.id, "todo_id": milk.id}
        return {
            "create_todo": send(client, BY_NAME["create_todo"], ids).status_code,
            "update_todo": send(client, BY_NAME["update_todo"], ids).status_code,
            "toggle_todo": send(client, BY_NAME["toggle_todo"], ids).status_code,
            "reorder_todo": send(client, BY_NAME["reorder_todo"], ids).status_code,
            "delete_todo": send(client, BY_NAME["delete_todo"], {**ids, "todo_id": bread.id}).status_code,
        }

    def todo_state(self, db_session, list_id):
        """The list's tasks as (title, completed, position), read fresh and ordered by position."""
        db_session.expire_all()
        rows = db_session.query(Todo).filter(Todo.list_id == list_id).order_by(Todo.position).all()
        return [(t.title, t.is_completed, t.position) for t in rows]

    def test_owner_todo_changes_still_work(
        self, client, db_session, login_as, make_user, make_list, share_list
    ):
        """The same changes on a shared and an unshared list give the same statuses and effects."""
        world = Shared(make_user, make_list, share_list)
        plain = make_list(world.a, "Plain", todos=["Milk", "Bread"], position=2)
        login_as(world.a)

        shared_statuses = self.run_owner_changes(client, world.groceries)
        plain_statuses = self.run_owner_changes(client, plain)

        assert shared_statuses == plain_statuses
        assert set(shared_statuses.values()) == {200}
        assert self.todo_state(db_session, world.groceries.id) == self.todo_state(db_session, plain.id)
        # Milk edited, completed and moved to 1 (Bread shifts to 0, then is deleted); Eggs appended at 2.
        assert self.todo_state(db_session, plain.id) == [("Hacked", True, 1), ("Eggs", False, 2)]

    def test_owner_list_changes_still_work(
        self, client, db_session, login_as, make_user, make_list, share_list
    ):
        """List edit and delete succeed for the owner of a shared list as for an unshared one."""
        world = Shared(make_user, make_list, share_list)
        plain = make_list(world.a, "Plain", todos=["x"], position=2)
        login_as(world.a)
        update = BY_NAME["update_list"]
        delete = BY_NAME["delete_list"]

        for todo_list in (world.groceries, plain):
            ids = world.ids(todo_list)
            list_id = ids["list_id"]
            edited = send(client, update, ids)
            assert edited.status_code == 200
            db_session.expire_all()
            assert db_session.get(TodoList, list_id).name == "Hacked"

            deleted = send(client, delete, ids)
            assert deleted.status_code == 200
            assert deleted.headers["HX-Redirect"] == "/app"
            db_session.expire_all()
            assert db_session.get(TodoList, list_id) is None
            assert db_session.query(Todo).filter(Todo.list_id == list_id).count() == 0


class TestRouteCoverage:
    """The route table and its exempt list must name every list, todo and page route."""

    def test_every_list_and_todo_route_is_covered_or_exempt(self):
        """A new route under the covered prefixes fails here until it gets a table row or an exempt reason."""
        in_table = {(r.method, r.path) for r in ROUTES}
        found = set()
        for route in app.routes:
            path = getattr(route, "path", "")
            if not path.startswith(COVERED_PREFIXES):
                continue
            for method in getattr(route, "methods", None) or ():
                if method not in ("HEAD", "OPTIONS"):
                    found.add((method, path))

        uncovered = {
            (method, path)
            for method, path in found
            if (method, path) not in in_table
            and (method, path) not in EXEMPT
            and not path.startswith(tuple(EXEMPT_PREFIXES))
        }
        stale = in_table - found

        assert not uncovered, f"routes with no access test and no exempt reason: {sorted(uncovered)}"
        assert not stale, f"table rows for routes that no longer exist: {sorted(stale)}"
