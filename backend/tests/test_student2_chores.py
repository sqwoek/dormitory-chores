import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.dependencies.auth import get_current_user
from app.main import app
from app.models import Membership, Room, User, ROLE_MANAGER, ROLE_MEMBER

@pytest.fixture
def client_and_ids():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)
    Base.metadata.create_all(engine)

    with TestingSession() as db:
        manager = User(name="Manager", email="manager@test.local", password_hash="hash")
        member = User(name="Member", email="member@test.local", password_hash="hash")
        outsider = User(name="Outsider", email="outsider@test.local", password_hash="hash")
        room = Room(name="Room A")
        db.add_all([manager, member, outsider, room])
        db.flush()
        db.add_all([
            Membership(user_id=manager.id, room_id=room.id, role=ROLE_MANAGER),
            Membership(user_id=member.id, room_id=room.id, role=ROLE_MEMBER),
        ])
        db.commit()
        ids = {"manager": manager.id, "member": member.id,
               "outsider": outsider.id, "room": room.id}

    selected = {"user_id": ids["manager"]}

    def override_db():
        with TestingSession() as db:
            yield db

    def override_user():
        with TestingSession() as db:
            return db.get(User, selected["user_id"])

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user
    with TestClient(app) as test_client:
        yield test_client, ids, selected

    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()

def test_chore_crud_and_filters(client_and_ids):
    client, ids, selected = client_and_ids
    url = f"/api/rooms/{ids['room']}/chores"
    response = client.post(url, json={"title": "  Clean kitchen  ",
                                      "assignee_id": ids["member"]})
    assert response.status_code == 201
    chore_id = response.json()["id"]
    assert response.json()["title"] == "Clean kitchen"
    assert len(client.get(url).json()) == 1
    assert response.json()["assignee_name"] == "Member"
    assert client.patch(f"/api/chores/{chore_id}", json={"title": "Clean floor"}).status_code == 200
    assert client.get(url, params={"status": "open"}).status_code == 200
    assert client.get(url, params={"assignee_id": ids["member"]}).json()[0]["id"] == chore_id
    assert client.delete(f"/api/chores/{chore_id}").status_code == 204
    assert client.get(url).json() == []

def test_manager_and_assignee_permissions(client_and_ids):
    client, ids, selected = client_and_ids
    url = f"/api/rooms/{ids['room']}/chores"
    selected["user_id"] = ids["member"]
    assert client.post(url, json={"title": "Clean"}).status_code == 403
    selected["user_id"] = ids["manager"]
    created = client.post(url, json={"title": "Take out trash",
                                     "assignee_id": ids["member"]})
    chore_id = created.json()["id"]
    assert client.post(f"/api/chores/{chore_id}/complete").status_code == 403
    selected["user_id"] = ids["member"]
    assert client.post(f"/api/chores/{chore_id}/complete").status_code == 200
    assert len(client.get(url, params={"status": "completed"}).json()) == 1
    assert client.post(f"/api/chores/{chore_id}/complete").status_code == 409

def test_nonmembers_cannot_access_room_or_be_assignees(client_and_ids):
    client, ids, selected = client_and_ids
    url = f"/api/rooms/{ids['room']}/chores"
    assert client.post(url, json={"title": "Clean",
                                  "assignee_id": ids["outsider"]}).status_code == 403
    selected["user_id"] = ids["outsider"]
    assert client.get(url).status_code == 403

def test_member_cannot_update_or_delete_and_invalid_ids_are_404(client_and_ids):
    client, ids, selected = client_and_ids
    room_url = f"/api/rooms/{ids['room']}/chores"
    created = client.post(room_url, json={"title": "Clean", "assignee_id": ids["member"]})
    chore_id = created.json()["id"]
    selected["user_id"] = ids["member"]
    assert client.patch(f"/api/chores/{chore_id}", json={"title": "Changed"}).status_code == 403
    assert client.delete(f"/api/chores/{chore_id}").status_code == 403
    selected["user_id"] = ids["manager"]
    assert client.patch("/api/chores/99999", json={"title": "Missing"}).status_code == 404
    assert client.delete("/api/chores/99999").status_code == 404
    assert client.post("/api/chores/99999/complete").status_code == 404

def test_invalid_payload_and_assignee_filter(client_and_ids):
    client, ids, selected = client_and_ids
    url = f"/api/rooms/{ids['room']}/chores"
    assert client.post(url, json={"title": "   "}).status_code == 422
    assert client.post(url, json={"title": ""}).status_code == 422
    assert client.post(url, json={"title": "x" * 151}).status_code == 422
    assert client.get(url, params={"status": "unknown"}).status_code == 422
    assert client.get(url, params={"assignee_id": 0}).status_code == 422
    selected["user_id"] = ids["outsider"]
    assert client.get(url, params={"assignee_id": ids["member"]}).status_code == 403
