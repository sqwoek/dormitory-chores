from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    Text,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Chore(Base):
    __tablename__ = "chores"
    __table_args__ = (
        # The assignee must be a member of the SAME room as the chore.
        # Not checked while assignee_id is NULL (unassigned chore).
        ForeignKeyConstraint(
            ["assignee_id", "room_id"],
            ["memberships.user_id", "memberships.room_id"],
            name="fk_chores_assignee_membership",
        ),
        CheckConstraint("length(trim(title)) > 0", name="title_not_blank"),
        CheckConstraint(
            "is_completed = (completed_at IS NOT NULL)", name="completed_at_matches"
        ),
        CheckConstraint(
            "NOT is_completed OR assignee_id IS NOT NULL",
            name="completed_has_assignee",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[int] = mapped_column(
        ForeignKey("rooms.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)
    assignee_id: Mapped[int | None] = mapped_column(index=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    is_completed: Mapped[bool] = mapped_column(default=False, server_default=false())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    room: Mapped["Room"] = relationship(back_populates="chores")
    assignee: Mapped["User | None"] = relationship(
        primaryjoin="foreign(Chore.assignee_id) == User.id"
    )
    creator: Mapped["User"] = relationship(foreign_keys=[created_by_id])

    @property
    def assignee_name(self) -> str | None:
        return self.assignee.name if self.assignee is not None else None
