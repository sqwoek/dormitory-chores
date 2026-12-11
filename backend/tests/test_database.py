from datetime import datetime, timezone

import pytest
from alembic import command
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.models import Chore, Membership, Room, User


def make_chore(data, **fields):
    values = {"room": data["a"], "title": "Wash floor", "creator": data["alice"]}
    return Chore(**(values | fields))


def assert_rejected(db, obj, constraint):
    db.add(obj)
    with pytest.raises(IntegrityError) as error:
        db.commit()
    assert error.value.orig.diag.constraint_name == constraint
    db.rollback()


def test_migrations_match_models(engine, alembic_config):
    command.check(alembic_config)  # fails if a model changed without a migration


def test_relationships_and_defaults(db, data):
    chore = make_chore(data, assignee=data["bob"])
    db.add(chore)
    db.commit()

    assert chore.assignee.name == "bob"
    assert chore.creator.name == "alice"
    assert chore.is_completed is False
    assert data["a"].chores == [chore]
    assert len(data["a"].memberships) == 2
    assert len(data["a"].join_code) == 8


def test_duplicate_email_rejected(db, data):
    user = User(name="x", email="alice@example.com", password_hash="h")
    assert_rejected(db, user, "uq_users_email")


def test_duplicate_join_code_rejected(db, data):
    room = Room(name="Copy", join_code=data["a"].join_code)
    assert_rejected(db, room, "uq_rooms_join_code")


def test_duplicate_membership_rejected(db, data):
    again = Membership(user_id=data["bob"].id, room_id=data["a"].id)
    assert_rejected(db, again, "uq_memberships_user_id_room_id")


def test_unknown_role_rejected(db, data):
    wrong = Membership(user_id=data["carol"].id, room_id=data["a"].id, role="boss")
    assert_rejected(db, wrong, "ck_memberships_role_valid")


def test_assignee_from_another_room_rejected(db, data):
    chore = make_chore(data, assignee_id=data["carol"].id)
    assert_rejected(db, chore, "fk_chores_assignee_membership")


def test_blank_title_rejected(db, data):
    assert_rejected(db, make_chore(data, title="   "), "ck_chores_title_not_blank")


def test_completed_without_assignee_rejected(db, data):
    chore = make_chore(
        data, is_completed=True, completed_at=datetime.now(timezone.utc)
    )
    assert_rejected(db, chore, "ck_chores_completed_has_assignee")


def test_completed_without_date_rejected(db, data):
    chore = make_chore(data, assignee=data["bob"], is_completed=True)
    assert_rejected(db, chore, "ck_chores_completed_at_matches")


def test_deleting_room_removes_its_chores_and_memberships(db, data):
    db.add(make_chore(data, assignee=data["bob"]))
    db.commit()
    room_id = data["a"].id

    db.execute(delete(Room).where(Room.id == room_id))
    db.commit()

    for model in (Chore, Membership):
        query = select(func.count()).select_from(model).where(model.room_id == room_id)
        assert db.scalar(query) == 0
