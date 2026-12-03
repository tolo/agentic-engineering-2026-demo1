"""List share routes: the owner's share dialog and share creation."""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import EmailStr
from sqlalchemy.orm import Session

from app.core.access import get_list_access, owner_refusal_status
from app.core.deps import get_current_user_id
from app.database import ListShare, TodoList, User, get_db

router = APIRouter(prefix="/api/lists/{list_id}/shares", tags=["shares"])
templates = Jinja2Templates(directory="src/app/templates")

ACCESS_ERRORS = {403: "Not authorized", 404: "List not found"}


def _access_refusal(request: Request, status: int):
    """Render the access refusal for a request that needs the owner."""
    return templates.TemplateResponse(
        request=request,
        name="partials/error.html",
        context={"error": ACCESS_ERRORS[status]},
        status_code=status,
    )


def _validation_refusal(request: Request, message: str):
    """Show a refusal in the dialog's error slot, leaving the email field and recipients alone."""
    response = templates.TemplateResponse(
        request=request,
        name="partials/error.html",
        context={"error": message},
    )
    # A 200 is a success to htmx, so the default target (the whole dialog) must be overridden.
    response.headers["HX-Retarget"] = "#share-error"
    response.headers["HX-Reswap"] = "innerHTML"
    return response


def _dialog_content(request: Request, db: Session, todo_list: TodoList):
    """Render the email field and the list's current recipients."""
    recipients = (
        db.query(User.email)
        .join(ListShare, ListShare.recipient_id == User.id)
        .filter(ListShare.list_id == todo_list.id)
        .order_by(User.email)
        .all()
    )
    return templates.TemplateResponse(
        request=request,
        name="partials/share_dialog_content.html",
        context={"list": todo_list, "recipients": [r.email for r in recipients]},
    )


@router.get("", response_class=HTMLResponse)
async def get_shares(
    request: Request,
    list_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    db: Session = Depends(get_db),
):
    """Get the share dialog contents for a list (owner only)."""
    todo_list, role = get_list_access(db, list_id, user_id)
    refusal = owner_refusal_status(role)
    if refusal:
        return _access_refusal(request, refusal)
    return _dialog_content(request, db, todo_list)


@router.post("", response_class=HTMLResponse)
async def create_share(
    request: Request,
    list_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    email: Annotated[str, Form()],
    db: Session = Depends(get_db),
):
    """Share a list with a registered user by exact email (owner only)."""
    todo_list, role = get_list_access(db, list_id, user_id)
    refusal = owner_refusal_status(role)
    if refusal:
        return _access_refusal(request, refusal)

    try:
        EmailStr._validate(email)
    except Exception:
        return _validation_refusal(request, "Invalid email format")

    recipient = db.query(User).filter(User.email == email).first()
    if not recipient:
        return _validation_refusal(request, "No user with that email")

    if recipient.id == todo_list.user_id:
        return _validation_refusal(request, "A list cannot be shared with its owner")

    existing = (
        db.query(ListShare.id)
        .filter(ListShare.list_id == list_id, ListShare.recipient_id == recipient.id)
        .first()
    )
    if existing:
        return _validation_refusal(request, f"Already shared with {recipient.email}")

    db.add(ListShare(list_id=list_id, recipient_id=recipient.id))
    db.commit()

    return _dialog_content(request, db, todo_list)
