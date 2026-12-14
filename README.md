# DormChores: Dormitory Shared Chores

CSS 225 Web Programming Fundamentals, final project, group 14.

Students of one dorm room share the cleaning. A user creates a **room** (and becomes its manager)
or joins one with an **invite code**. Managers create chores and assign them to room members.
Only the assignee can mark a chore as done.

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, vanilla JavaScript, Fetch API with async/await |
| Backend | Python, FastAPI, Pydantic v2 |
| Database | PostgreSQL, SQLAlchemy 2.x, Alembic migrations |
| Security | Argon2 password hashes, JWT, backend ownership and role checks |

## Repository layout

```
backend/              database models, migrations, tests (see backend/README_DATABASE.md)
  app/models/         users, rooms, memberships, chores
  alembic/            migrations
  docs/ERD.md         ER diagram
frontend/             static pages, no build step
  index.html          "My rooms": list, create, join
  room.html           chores (filters, create/edit/delete/complete) and members
  login.html, register.html
  js/config.js        backend address (the only setting)
  js/api.js           every fetch call, JWT handling, error messages
  js/auth.js          login, register, logout, "must be signed in" guard
  js/common.js        DOM helpers, loading/empty/error/success states, toasts
  js/dashboard.js, js/room.js   page logic
  js/ui.js            dialogs, tabs, password toggle (Student 3)
docs/API_CONTRACT.md  endpoints the frontend expects from the backend
docs/INTEGRATION_CHECKS.md  manual and automated check lists
integration/          mock API + browser smoke test (checks only, not part of the product)
```

## Setup

You need Python 3.11+, PostgreSQL 14+ and (for the browser checks only) Chromium via Playwright.

1. **Databases**: create two, `chores` and `chores_test` (the test database must end in `_test`).
   ```sql
   CREATE DATABASE chores;
   CREATE DATABASE chores_test;
   ```
2. **Backend environment**
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   cp .env.example .env             # then put your PostgreSQL password and a JWT secret into .env
   alembic upgrade head             # create the tables
   ```
   `.env` is ignored by Git. Never commit real passwords or the JWT secret.
3. **Start the backend** (from `backend/`)
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   The API must allow CORS from `http://localhost:5500`; see `docs/API_CONTRACT.md`.
4. **Start the frontend** (from the repository root)
   ```bash
   python -m http.server 5500 --directory frontend
   ```
   Open <http://localhost:5500/register.html>. If the API runs elsewhere, edit
   `frontend/js/config.js`.

## Tests

* **Backend automated tests** (separate PostgreSQL test database): `cd backend && pytest -v`.
  The database tests are in `backend/tests/test_database.py`. Student 2's API tests go next to them.
* **Frontend integration checks** (real browser, 35 checks: registration, login, 401/403/404/409,
  rooms, chores, filters, XSS, loading/empty/error states, persistence, mobile width):
  ```bash
  pip install playwright && playwright install chromium
  python integration/mock_api.py &                   # or start the real backend on an EMPTY database
  python -m http.server 5500 --directory frontend &
  python integration/smoke_test.py
  ```
  The mock lets the frontend be tested without the backend. Against the real backend, the
  `/__reset` and `/__fail` helper endpoints do not exist, so the checks for server errors
  need the mock.
* **Manual checks** before submission: `docs/INTEGRATION_CHECKS.md`.

## How the frontend talks to the backend

1. `login.html` posts the credentials to `POST /auth/login` and stores the returned JWT in `localStorage`.
   No chore or room data is stored in the browser; every page loads it from the API.
2. Each request sends `Authorization: Bearer <JWT>`. The backend decides what the user may do.
   Hidden buttons (for example "Add chore" for members) are only a convenience.
3. `401` on a protected request clears the token and returns the user to the login page.
   `403`, `404`, `409` and `422` show the backend's message in the dialog or as a toast.
   Network failures and `5xx` show a fixed, safe message, never a stack trace.
4. All server text is inserted with `textContent`, so names and titles cannot inject HTML.
5. Every list has loading, empty, error (with "Try again") and success states.

## Business rules

* A chore can only be assigned to a member of its own room (also enforced by the database).
* Only a room manager creates, edits, assigns and deletes chores.
* Only the assignee marks a chore as done; a chore cannot be completed twice.
* Only members see a room and its chores; other users get `404`.

## Team and contributions

| Student      | Responsibility                                                            |
|--------------|---------------------------------------------------------------------------|
| Student 1:   | Database models, migrations, ERD, database tests                               |
| Student 2:   | Backend CRUD, business rules, ownership checks, API tests                 |
| Student 3:   | Frontend pages, forms, responsive styling, accessibility                  |
| Student 4:   | Frontend API/authentication integration, UI states, integration checks, README |

