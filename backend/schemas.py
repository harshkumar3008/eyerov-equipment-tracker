from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

EquipmentStatus = Literal["Available", "Deployed", "Maintenance", "Faulty"]

class EquipmentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    type: str = Field(..., min_length=1, max_length=50)
    status: EquipmentStatus = "Available"

class EquipmentCreate(EquipmentBase):
    pass

class EquipmentUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    type: str | None = Field(None, min_length=1, max_length=50)
    status: EquipmentStatus | None = None

class EquipmentOut(EquipmentBase):
    id: int
    updated_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"