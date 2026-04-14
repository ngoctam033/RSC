from pydantic import BaseModel, ConfigDict
from datetime import datetime

class EntryLogBase(BaseModel):
    CardCode: str
    TapTime: datetime
    GateName: str

class EntryLog(EntryLogBase):
    LogID: int
    model_config = ConfigDict(from_attributes=True)
