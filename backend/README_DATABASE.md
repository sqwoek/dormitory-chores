# Database setup

1. Install PostgreSQL and create two databases:
   `CREATE DATABASE chores;` and `CREATE DATABASE chores_test;`
2. In the `backend` folder:
   ```
   python -m venv .venv
   .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and put your PostgreSQL password in it.
4. Create the tables: `alembic upgrade head`
5. Run the database tests: `pytest -v`

After changing a model: `alembic revision --autogenerate -m "describe change"`,
check the new file, then run `alembic upgrade head`.

ER diagram: `docs/ERD.md`.

## Rules enforced by the database
- Unique email, unique join code, one membership per user and room.
- Role is `manager` or `member`.
- A chore can be assigned only to a member of its room.
- A completed chore has an assignee and a completion date.

## Rules the backend must check (not in the database)
- Only members see a room and its chores.
- Only a manager assigns or reassigns a chore.
- Only the assignee completes a chore.
