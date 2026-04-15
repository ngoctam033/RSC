from pydantic import BaseModel, ConfigDict
from datetime import datetime, date
from typing import Optional

class EntryLogBase(BaseModel):
    CardCode: str
    TapTime: datetime
    GateName: str

class EntryLog(EntryLogBase):
    LogID: int
    model_config = ConfigDict(from_attributes=True)

class LogFilter(BaseModel):
    target_date: Optional[date] = None
    skip: int = 0
    limit: int = 100

