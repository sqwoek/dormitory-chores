# Backend API status and local setup

## Run locally

From this directory, create a virtual environment, install `requirements.txt`, configure `.env` from `.env.example`, run `alembic upgrade head`, then start `uvicorn app.main:app --reload --port 8000`.

Set up PostgreSQL databases `chores` and `chores_test`. `TEST_DATABASE_URL` must reference the isolated database ending in `_test`; database tests migrate it up and down.

## Chore API (mounted under `/api`)

- `GET /rooms/{room_id}/chores?status=all|open|completed&assignee_id={id}` — room members only.
- `POST /rooms/{room_id}/chores` — manager only; `{title, description?, assignee_id?}`.
- `PATCH /chores/{id}` — manager only; partial `{title?, description?, assignee_id?}`; null assignee unassigns.
- `DELETE /chores/{id}` — manager only; returns 204.
- `POST /chores/{id}/complete` — assigned member only; repeated completion returns 409.

Responses include `assignee_name`; error bodies use FastAPI `detail`. CORS permits the frontend dev origin `http://localhost:5500`.

## Authentication integration blocker

The checked-in `student4-integration` branch contains frontend JWT handling but no backend JWT/auth implementation. The current `X-User-Id` dependency is a development-only adapter that resolves an existing database user; it is not secure and must not be used in production. Student 4 must provide the shared token verification dependency and login/register/user endpoints, then replace `app.dependencies.auth.get_current_user`. Until that integration is complete, requests do not accept the frontend's Bearer JWT and the site cannot provide a production sign-in flow.

## Tests

Run `python -m pytest -q tests/test_student2_chores.py` for isolated SQLite API tests. Run `python -m pytest -q` for all tests with PostgreSQL available at the configured test URL. Database tests cannot pass without PostgreSQL.
