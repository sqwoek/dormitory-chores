from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class ChoreCreate(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    description: str | None = None
    assignee_id: int | None = Field(default=None, gt=0)

class ChoreUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    assignee_id: int | None = Field(default=None, gt=0)

class ChoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    room_id: int
    title: str
    description: str | None
    assignee_id: int | None
    assignee_name: str | None
    created_by_id: int
    is_completed: bool
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
