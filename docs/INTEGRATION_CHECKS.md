# Integration checks

Run these against the **real** backend and PostgreSQL before submission.
Use at least two browser profiles (or one normal and one private window) for two users.
`integration/smoke_test.py` automates most of this against the mock API.

## A. Authentication
- [ ] Register a new user: lands on "My rooms" and the nav shows the name.
- [ ] Register with the same email again: clear "already exists" message.
- [ ] Register with a short password or mismatching confirmation: blocked with a message.
- [ ] Log in with a wrong password: "Incorrect email or password." and no token is stored.
- [ ] Open `index.html` / `room.html?id=1` while logged out: redirected to `login.html`.
- [ ] In DevTools set `dormchores_token` to `abc` and reload: redirected to login with "session has expired".
- [ ] Log out: token removed; the Back button does not show data (page reloads and redirects).
- [ ] In the database, `users.password_hash` starts with `$argon2` (no plain passwords).

## B. Rooms (User A creates, User B joins)
- [ ] A creates "Room 101": card appears, role "Manager", invite code shown on the room page.
- [ ] B joins with the code (also in lower case): room appears with role "Member".
- [ ] B joins again: "already a member" message. Wrong code: "no room" message.
- [ ] User C (not a member) opens `room.html?id=<A's room>`: "Room not found" and no data.

## C. Chores (full CRUD and workflow)
- [ ] A adds a chore (assigned to B, then another unassigned): both appear, counters update.
- [ ] Blank title is rejected with a message.
- [ ] A edits the title and reassigns it: change visible after reload.
- [ ] B sees no Add / Edit / Delete buttons; B sees "Mark as done" only on chores assigned to B.
- [ ] In DevTools console as B: `API.createChore(<room>, {title:'x'})`, `API.updateChore(<id>, {title:'x'})`,
      `API.deleteChore(<id>)` all fail with 403.
- [ ] In DevTools console as A: `API.completeChore(<chore assigned to B>)` fails with 403.
- [ ] B marks a chore as done: it moves to "Completed", counters change, success message appears.
- [ ] Completing it again (console) fails with 409.
- [ ] Assigning a chore to a user of another room (console, `assignee_id` of C) fails with 422.
- [ ] Filters (Open / Completed / Assigned to me / Unassigned) and search work; empty result shows "No matching results."
- [ ] A deletes a chore after confirming: it is gone after reload.

## D. Persistence and states
- [ ] Reload every page: all data comes back (it is in PostgreSQL).
- [ ] Stop and restart the backend, reload: data still there.
- [ ] Stop the backend and reload: error state "Cannot reach the server" with "Try again"; start it and click "Try again": data loads.
- [ ] Slow request (DevTools throttling): "Loading…" is shown, then the data.
- [ ] A brand-new user sees the empty state on "My rooms"; a new room shows the empty chores state.
- [ ] A chore titled `<img src=x onerror=alert(1)>` is shown as plain text and nothing runs.

## E. Responsive and accessibility (with Student 3)
- [ ] 375 px width: no horizontal scrolling on all four pages.
- [ ] Tab key reaches every control; dialogs close with Escape; error messages are announced (`role="alert"`).

## F. Repository
- [ ] `.env` is not committed; `.env.example` has placeholders only.
- [ ] `alembic upgrade head` works on an empty database; `pytest` passes on `chores_test`.
- [ ] README setup steps work on a clean clone.
