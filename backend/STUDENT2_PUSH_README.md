# Student 2 — Chore API contribution

This package adds the Student 2 API layer to the existing `backend/` project.

## Included
- FastAPI entry point (`app/main.py`) and `/health`.
- Create/list/update/delete chore endpoints.
- Manager-only chore management and assignment.
- Room-membership checks for reading and assignment.
- Assignee-only completion.
- Status and assignee filters.
- Pydantic request/response schemas.
- API tests using an isolated in-memory SQLite database.

## Routes
- `POST /api/rooms/{room_id}/chores`
- `GET /api/rooms/{room_id}/chores?state=all|open|completed&assignee_id=ID`
- `PATCH /api/rooms/{room_id}/chores/{chore_id}`
- `DELETE /api/rooms/{room_id}/chores/{chore_id}`
- `POST /api/rooms/{room_id}/chores/{chore_id}/complete`
- `GET /health`

## Important integration note
`app/dependencies/auth.py` uses the `X-User-Id` header only as a temporary development adapter. It looks up a real user row but is not production authentication. Student 4 must replace it with the team's agreed JWT/session authentication dependency.

The API relies on the existing model fields in `app.models`: `User`, `Room`, `Membership`, `Chore`, `ROLE_MANAGER`, and `ROLE_MEMBER`. The repository's current `Chore` model includes a same-room membership foreign key, so assignment is also protected at the database layer.

## Test
From the `backend/` directory, install existing and test dependencies, then run:
`pytest -q tests/test_student2_chores.py`

Tests use in-memory SQLite. PostgreSQL migration/integration and frontend integration remain team tasks.
