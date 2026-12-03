"""Pytest configuration and fixtures."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh in-memory database for each test."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client with overridden database dependency."""
    from app.core.deps import sessions

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    # Clear sessions before each test
    sessions.clear()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    sessions.clear()


@pytest.fixture
def test_user(db_session):
    """Create a test user."""
    from app.database import User

    user = User(
        email="test@example.com",
        password="testpass123",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def authenticated_client(client, test_user):
    """Create an authenticated test client."""
    from app.core.deps import create_session

    session_id = create_session(test_user.id)
    client.cookies.set("session_id", session_id)
    return client


@pytest.fixture
def test_list(db_session, test_user):
    """Create a test todo list."""
    from app.database import TodoList

    todo_list = TodoList(
        user_id=test_user.id,
        name="Test List",
        description="A test list",
        color="#3b82f6",
        position=0,
    )
    db_session.add(todo_list)
    db_session.commit()
    db_session.refresh(todo_list)
    return todo_list


@pytest.fixture
def test_todo(db_session, test_list):
    """Create a test todo item."""
    from app.database import Todo

    todo = Todo(
        list_id=test_list.id,
        title="Test Todo",
        note="A test note",
        priority="medium",
        position=0,
    )
    db_session.add(todo)
    db_session.commit()
    db_session.refresh(todo)
    return todo


@pytest.fixture
def make_user(db_session):
    """Factory for registered users."""
    from app.database import User

    def _make_user(email):
        user = User(email=email, password="password123")
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    return _make_user


@pytest.fixture
def make_list(db_session):
    """Factory for a list with optional tasks given as titles (position = order given)."""
    from app.database import Todo, TodoList

    def _make_list(owner, name, description=None, todos=(), position=0):
        todo_list = TodoList(
            user_id=owner.id, name=name, description=description, position=position
        )
        db_session.add(todo_list)
        db_session.commit()
        for todo_position, title in enumerate(todos):
            db_session.add(
                Todo(list_id=todo_list.id, title=title, priority="low", position=todo_position)
            )
        db_session.commit()
        db_session.refresh(todo_list)
        return todo_list

    return _make_list


@pytest.fixture
def share_list(db_session):
    """Factory that shares a list with a recipient."""
    from app.database import ListShare

    def _share_list(todo_list, recipient):
        share = ListShare(list_id=todo_list.id, recipient_id=recipient.id)
        db_session.add(share)
        db_session.commit()
        return share

    return _share_list


@pytest.fixture
def login_as(client):
    """Switch the client's session cookie to the given user."""
    from app.core.deps import create_session

    def _login_as(user):
        client.cookies.set("session_id", create_session(user.id))

    return _login_as


@pytest.fixture
def count_statements(db_session):
    """Context manager counting the SQL statements issued on the test database."""
    from contextlib import contextmanager

    from sqlalchemy import event

    @contextmanager
    def _count():
        statements = []

        def listener(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)

        engine = db_session.get_bind()
        event.listen(engine, "before_cursor_execute", listener)
        try:
            yield statements
        finally:
            event.remove(engine, "before_cursor_execute", listener)

    return _count
