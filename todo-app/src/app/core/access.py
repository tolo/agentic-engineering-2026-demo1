"""List access: who may see a list, and which lists are shared with a user (ADR-002)."""

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.database import ListShare, Todo, TodoList, User


def get_list_access(
    db: Session, list_id: str, user_id: str
) -> tuple[TodoList | None, str | None]:
    """Return the list and the user's role on it: "owner", "recipient", or (None, None).

    The list is loaded here rather than trusted from a share row, so a share
    pointing at a missing list grants nothing.
    """
    todo_list = db.query(TodoList).filter(TodoList.id == list_id).first()
    if not todo_list:
        return None, None
    if todo_list.user_id == user_id:
        return todo_list, "owner"
    share = (
        db.query(ListShare.id)
        .filter(ListShare.list_id == list_id, ListShare.recipient_id == user_id)
        .first()
    )
    if share:
        return todo_list, "recipient"
    return None, None


def owner_refusal_status(role: str | None) -> int | None:
    """Status for a request that needs the owner: None for the owner, 403 for a recipient, else 404."""
    if role == "owner":
        return None
    return 403 if role == "recipient" else 404


def refusal_message(status: int, missing: str) -> str:
    """Error text for an owner_refusal_status: `missing` for 404, "Not authorized" for a recipient."""
    return missing if status == 404 else "Not authorized"


def get_shared_lists(db: Session, user_id: str):
    """Lists shared with the user, with owner email and open count, in one statement.

    Rows carry id, name, color, owner_email and open_count, ordered by list name
    then owner email. The count is joined in so templates never touch TodoList.todos.
    """
    return (
        db.query(
            TodoList.id,
            TodoList.name,
            TodoList.color,
            User.email.label("owner_email"),
            func.count(Todo.id).label("open_count"),
        )
        .select_from(ListShare)
        .join(TodoList, TodoList.id == ListShare.list_id)
        .join(User, User.id == TodoList.user_id)
        .outerjoin(Todo, and_(Todo.list_id == TodoList.id, Todo.is_completed == False))
        .filter(ListShare.recipient_id == user_id)
        .group_by(TodoList.id, TodoList.name, TodoList.color, User.email)
        .order_by(TodoList.name, User.email)
        .all()
    )
