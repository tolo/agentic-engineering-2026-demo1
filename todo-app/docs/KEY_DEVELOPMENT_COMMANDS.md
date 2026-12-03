# Key Development Commands

All commands run from the project root (`todo-app/`).

## Setup
| Command | Description |
|---------|-------------|
| `uv sync` | Install dependencies |

## Running the Application
| Command | Description |
|---------|-------------|
| `uv run uvicorn app.main:app --reload` | Start the dev server with reload |
| `./run.sh` | Sync, then serve on 0.0.0.0:8000 (bash script; on Windows use the uvicorn row) |

Application URL: `http://localhost:8000`

## Code Quality (Formatting, Linting, Type Checking)
No linter, formatter, or type checker is configured (none in `pyproject.toml`). Tests are the only automated check.

## Testing
| Tier | Command | Description |
|------|---------|-------------|
| fast | `uv run pytest -x -q` | Whole suite, stops at first failure. It runs in about a second, so no narrower selector is needed |
| full | `uv run pytest` | End of run on the integrated tree |
| run one test | `uv run pytest tests/{file}.py::{test}` | One test. Tests live in classes, so `{test}` is `Class::test_name`, e.g. `tests/test_utils.py::TestDueDates::test_yesterday_is_overdue`. By name: `uv run pytest -k <name>` |
