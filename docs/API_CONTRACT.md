# API contract (frontend ⇄ backend)

The frontend (`frontend/js/api.js`) is written against this contract.
Student 2 (backend) should implement these endpoints, or tell Student 4 what
differs. Every difference is a one-line change in `frontend/js/api.js`.

Base URL: `http://localhost:8000` (set in `frontend/js/config.js`).
All bodies are JSON. Protected endpoints need `Authorization: Bearer <JWT>`.
The frontend never sends a user ID or role as proof of permission: the backend
reads both from the token and the `memberships` table.

## Authentication

| Method | Path | Body | Success | Errors |
|---|---|---|---|---|
| POST | `/auth/register` | `{name, email, password}` | `201` `{id, name, email}` | `409` email exists, `422` invalid |
| POST | `/auth/login` | `{email, password}` | `200` `{access_token, token_type}` | `401` wrong credentials, `422` |
| GET | `/users/me` | – | `200` `{id, name, email}` | `401` |

## Rooms

| Method | Path | Body | Success | Errors |
|---|---|---|---|---|
| GET | `/rooms` | – | `200` `[Room]` (only rooms of the current user) | `401` |
| POST | `/rooms` | `{name}` | `201` `Room` (creator becomes `manager`) | `422` |
| POST | `/rooms/join` | `{join_code}` | `200` `Room` (caller becomes `member`) | `404` unknown code, `409` already a member |
| GET | `/rooms/{id}` | – | `200` `RoomDetail` | `403`/`404` if not a member |

```
Room        = {id, name, join_code, role: "manager"|"member", member_count}
RoomDetail  = Room + {members: [{user_id, name, role}]}
```

## Chores

| Method | Path | Body | Success | Errors |
|---|---|---|---|---|
| GET | `/rooms/{id}/chores` | – | `200` `[Chore]` (all chores of the room, newest first) | `403`/`404` not a member |
| POST | `/rooms/{id}/chores` | `{title, description?, assignee_id?}` | `201` `Chore` (manager only) | `403` not manager, `422` blank title / assignee not in room |
| PATCH | `/chores/{id}` | any of `{title, description, assignee_id}` (`null` = unassign) | `200` `Chore` (manager only) | `403`, `404`, `422` |
| DELETE | `/chores/{id}` | – | `204` (manager only) | `403`, `404` |
| POST | `/chores/{id}/complete` | – | `200` `Chore` (assignee only) | `403` not the assignee, `404`, `409` already completed |

```
Chore = {id, room_id, title, description|null, assignee_id|null, assignee_name|null,
         created_by_id, is_completed, completed_at|null, created_at}
```

## Errors

Use FastAPI's default shape: `{"detail": "text"}` or, for Pydantic validation
(`422`), `{"detail": [{"loc": [...], "msg": "..."}]}`. The frontend shows
`detail` to the user, so never put stack traces or SQL in it.

## Also required on the backend

* **CORS**: allow the frontend origin (`http://localhost:5500`), methods
  `GET, POST, PATCH, DELETE`, headers `Authorization, Content-Type`.
* Return `401` for a missing, expired or invalid token. The frontend then
  clears the token and sends the user to the login page.
