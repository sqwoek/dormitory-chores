import secrets
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def generate_join_code() -> str:
    return secrets.token_hex(4).upper()  # 8 characters, e.g. "9F2A1C0B"


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    join_code: Mapped[str] = mapped_column(
        String(8), unique=True, default=generate_join_code
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    memberships: Mapped[list["Membership"]] = relationship(
        back_populates="room", cascade="all, delete-orphan", passive_deletes=True
    )
    chores: Mapped[list["Chore"]] = relationship(
        back_populates="room", cascade="all, delete-orphan", passive_deletes=True
    )
