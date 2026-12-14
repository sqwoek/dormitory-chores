"""In-memory stand-in for the FastAPI backend, following docs/API_CONTRACT.md.

FOR INTEGRATION CHECKS ONLY. It lets the frontend be tested before (or without)
the real backend. It stores everything in memory, keeps passwords in plain text
and has no real JWT. Never use it as the project backend.

    python integration/mock_api.py            # listens on http://localhost:8000
"""
import json
import secrets
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

users, rooms, memberships, chores, tokens = {}, {}, [], {}, {}
counter = {"user": 0, "room": 0, "chore": 0}
FAIL_NEXT = {"count": 0}  # POST /__fail/N makes the next N requests return 500


def now():
    return datetime.now(timezone.utc).isoformat()


def membership(user_id, room_id):
    return next((m for m in memberships if m["user_id"] == user_id and m["room_id"] == room_id), None)


def room_json(room, user_id):
    members = [m for m in memberships if m["room_id"] == room["id"]]
    mine = membership(user_id, room["id"])
    return {"id": room["id"], "name": room["name"], "join_code": room["join_code"],
            "role": mine["role"] if mine else None, "member_count": len(members)}


def chore_json(chore):
    assignee = users.get(chore["assignee_id"])
    return {**chore, "assignee_name": assignee["name"] if assignee else None}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    # ---- plumbing ----
    def send(self, status, body=None):
        payload = b"" if body is None else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        if body is not None:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def error(self, status, detail):
        self.send(status, {"detail": detail})

    def body(self):
        length = int(self.headers.get("Content-Length") or 0)
        try:
            return json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return {}

    def current_user(self):
        header = self.headers.get("Authorization", "")
        user_id = tokens.get(header.removeprefix("Bearer ").strip())
        if user_id is None:
            self.error(401, "Not authenticated")
        return users.get(user_id)

    def do_OPTIONS(self):
        self.send(204)

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")

    def do_PATCH(self):
        self.route("PATCH")

    def do_DELETE(self):
        self.route("DELETE")

    def route(self, method):
        parts = self.path.split("?")[0].strip("/").split("/")
        if parts[0] == "__reset":
            for store in (users, rooms, chores, tokens):
                store.clear()
            memberships.clear()
            counter.update(user=0, room=0, chore=0)
            return self.send(204)
        if parts[0] == "__fail":
            FAIL_NEXT["count"] = int(parts[1])
            return self.send(204)
        if FAIL_NEXT["count"] > 0:
            FAIL_NEXT["count"] -= 1
            return self.send(500, {"error": "Traceback: secret internal details"})  # no "detail": frontend must not show this

        # ---- authentication ----
        if (method, parts) == ("POST", ["auth", "register"]):
            data = self.body()
            errors = []
            if not str(data.get("name", "")).strip():
                errors.append({"loc": ["body", "name"], "msg": "String should have at least 1 character"})
            if "@" not in str(data.get("email", "")):
                errors.append({"loc": ["body", "email"], "msg": "value is not a valid email address"})
            if len(str(data.get("password", ""))) < 8:
                errors.append({"loc": ["body", "password"], "msg": "String should have at least 8 characters"})
            if errors:
                return self.error(422, errors)
            if any(u["email"] == data["email"].lower() for u in users.values()):
                return self.error(409, "Email already registered")
            counter["user"] += 1
            user = {"id": counter["user"], "name": data["name"].strip(), "email": data["email"].lower(),
                    "password": data["password"]}
            users[user["id"]] = user
            return self.send(201, {"id": user["id"], "name": user["name"], "email": user["email"]})

        if (method, parts) == ("POST", ["auth", "login"]):
            data = self.body()
            user = next((u for u in users.values() if u["email"] == str(data.get("email", "")).lower()), None)
            if not user or user["password"] != data.get("password"):
                return self.error(401, "Incorrect email or password")
            token = secrets.token_urlsafe(24)
            tokens[token] = user["id"]
            return self.send(200, {"access_token": token, "token_type": "bearer"})

        user = self.current_user()
        if user is None:
            return

        if (method, parts) == ("GET", ["users", "me"]):
            return self.send(200, {"id": user["id"], "name": user["name"], "email": user["email"]})

        # ---- rooms ----
        if (method, parts) == ("GET", ["rooms"]):
            mine = [r for r in rooms.values() if membership(user["id"], r["id"])]
            return self.send(200, [room_json(r, user["id"]) for r in mine])

        if (method, parts) == ("POST", ["rooms"]):
            name = str(self.body().get("name", "")).strip()
            if not name:
                return self.error(422, [{"loc": ["body", "name"], "msg": "String should have at least 1 character"}])
            counter["room"] += 1
            room = {"id": counter["room"], "name": name, "join_code": secrets.token_hex(4).upper()}
            rooms[room["id"]] = room
            memberships.append({"user_id": user["id"], "room_id": room["id"], "role": "manager"})
            return self.send(201, room_json(room, user["id"]))

        if (method, parts) == ("POST", ["rooms", "join"]):
            code = str(self.body().get("join_code", "")).upper()
            room = next((r for r in rooms.values() if r["join_code"] == code), None)
            if not room:
                return self.error(404, "No room with this invite code")
            if membership(user["id"], room["id"]):
                return self.error(409, "You are already a member of this room")
            memberships.append({"user_id": user["id"], "room_id": room["id"], "role": "member"})
            return self.send(200, room_json(room, user["id"]))

        if len(parts) >= 2 and parts[0] == "rooms" and parts[1].isdigit():
            room_id = int(parts[1])
            room = rooms.get(room_id)
            mine = membership(user["id"], room_id)
            if not room or not mine:  # hide rooms of other people
                return self.error(404, "Room not found")

            if (method, len(parts)) == ("GET", 2):
                members = [{"user_id": m["user_id"], "name": users[m["user_id"]]["name"], "role": m["role"]}
                           for m in memberships if m["room_id"] == room_id]
                return self.send(200, {**room_json(room, user["id"]), "members": members})

            if parts[2:] == ["chores"] and method == "GET":
                items = sorted((c for c in chores.values() if c["room_id"] == room_id), key=lambda c: -c["id"])
                return self.send(200, [chore_json(c) for c in items])

            if parts[2:] == ["chores"] and method == "POST":
                if mine["role"] != "manager":
                    return self.error(403, "Only a room manager can add chores")
                return self.save_chore(None, room_id, user)

        # ---- chores ----
        if len(parts) >= 2 and parts[0] == "chores" and parts[1].isdigit():
            chore = chores.get(int(parts[1]))
            mine = chore and membership(user["id"], chore["room_id"])
            if not chore or not mine:
                return self.error(404, "Chore not found")
            if method == "PATCH" and len(parts) == 2:
                if mine["role"] != "manager":
                    return self.error(403, "Only a room manager can edit chores")
                return self.save_chore(chore, chore["room_id"], user)
            if method == "DELETE" and len(parts) == 2:
                if mine["role"] != "manager":
                    return self.error(403, "Only a room manager can delete chores")
                del chores[chore["id"]]
                return self.send(204)
            if (method, parts[2:]) == ("POST", ["complete"]):
                if chore["assignee_id"] != user["id"]:
                    return self.error(403, "Only the assigned member can complete this chore")
                if chore["is_completed"]:
                    return self.error(409, "This chore is already completed")
                chore.update(is_completed=True, completed_at=now())
                return self.send(200, chore_json(chore))

        self.error(404, "Not found")

    def save_chore(self, chore, room_id, user):
        data = self.body()
        values = dict(chore or {"description": None, "assignee_id": None})
        if "title" in data or chore is None:
            title = str(data.get("title", "")).strip()
            if not title:
                return self.error(422, [{"loc": ["body", "title"], "msg": "Title cannot be blank"}])
            values["title"] = title
        for key in ("description", "assignee_id"):
            if key in data:
                values[key] = data[key]
        if values["assignee_id"] is not None and not membership(values["assignee_id"], room_id):
            return self.error(422, "Assignee must be a member of this room")
        if chore is None:
            counter["chore"] += 1
            chore = {"id": counter["chore"], "room_id": room_id, "created_by_id": user["id"],
                     "is_completed": False, "completed_at": None, "created_at": now()}
            chores[chore["id"]] = chore
        chore.update({k: values[k] for k in ("title", "description", "assignee_id")})
        return self.send(201 if self.command == "POST" else 200, chore_json(chore))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Mock API on http://localhost:{port} (integration checks only)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
