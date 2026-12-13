from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models import Chore, Membership, ROLE_MANAGER, User
from app.schemas.chore import ChoreCreate, ChoreOut, ChoreUpdate

router = APIRouter(tags=["chores"])

def require_membership(db: Session, room_id: int, user_id: int) -> Membership:
    membership = db.scalar(select(Membership).where(
        Membership.room_id == room_id, Membership.user_id == user_id
    ))
    if membership is None:
        raise HTTPException(status_code=403, detail="You are not a member of this room")
    return membership

def require_manager(db: Session, room_id: int, user_id: int) -> None:
    if require_membership(db, room_id, user_id).role != ROLE_MANAGER:
        raise HTTPException(status_code=403, detail="Room manager permission required")

def get_room_chore(db: Session, room_id: int, chore_id: int) -> Chore:
    chore = db.scalar(select(Chore).where(
        Chore.id == chore_id, Chore.room_id == room_id
    ))
    if chore is None:
        raise HTTPException(status_code=404, detail="Chore not found")
    return chore

@router.post("/rooms/{room_id}/chores", response_model=ChoreOut,
             status_code=status.HTTP_201_CREATED)
def create_chore(room_id: int, payload: ChoreCreate,
                 db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    require_manager(db, room_id, user.id)
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=422, detail="Title cannot be blank")
    if payload.assignee_id is not None:
        require_membership(db, room_id, payload.assignee_id)
    chore = Chore(
        room_id=room_id, title=title, description=payload.description,
        assignee_id=payload.assignee_id, created_by_id=user.id,
    )
    db.add(chore)
    db.commit()
    db.refresh(chore)
    return chore

@router.get("/rooms/{room_id}/chores", response_model=list[ChoreOut])
def list_chores(room_id: int,
                state: Literal["all", "open", "completed"] = Query("all"),
                assignee_id: int | None = Query(None, gt=0),
                db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    require_membership(db, room_id, user.id)
    query = select(Chore).where(Chore.room_id == room_id)
    if state == "open":
        query = query.where(Chore.is_completed.is_(False))
    elif state == "completed":
        query = query.where(Chore.is_completed.is_(True))
    if assignee_id is not None:
        require_membership(db, room_id, assignee_id)
        query = query.where(Chore.assignee_id == assignee_id)
    return list(db.scalars(query.order_by(Chore.created_at.desc())).all())

@router.patch("/rooms/{room_id}/chores/{chore_id}", response_model=ChoreOut)
def update_chore(room_id: int, chore_id: int, payload: ChoreUpdate,
                 db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    require_manager(db, room_id, user.id)
    chore = get_room_chore(db, room_id, chore_id)
    changes = payload.model_dump(exclude_unset=True)
    if "title" in changes:
        title = (changes["title"] or "").strip()
        if not title:
            raise HTTPException(status_code=422, detail="Title cannot be blank")
        changes["title"] = title
    if changes.get("assignee_id") is not None:
        require_membership(db, room_id, changes["assignee_id"])
    for field, value in changes.items():
        setattr(chore, field, value)
    db.commit()
    db.refresh(chore)
    return chore

@router.delete("/rooms/{room_id}/chores/{chore_id}",
               status_code=status.HTTP_204_NO_CONTENT)
def delete_chore(room_id: int, chore_id: int,
                 db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    require_manager(db, room_id, user.id)
    db.delete(get_room_chore(db, room_id, chore_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.post("/rooms/{room_id}/chores/{chore_id}/complete",
             response_model=ChoreOut)
def complete_chore(room_id: int, chore_id: int,
                   db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    require_membership(db, room_id, user.id)
    chore = get_room_chore(db, room_id, chore_id)
    if chore.assignee_id != user.id:
        raise HTTPException(status_code=403,
                            detail="Only the assigned member can complete this chore")
    if chore.is_completed:
        raise HTTPException(status_code=409, detail="Chore is already completed")
    chore.is_completed = True
    chore.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(chore)
    return chore
