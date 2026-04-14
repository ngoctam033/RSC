from typing import Optional
from pydantic import BaseModel

class SyncRequest(BaseModel):
    target_date: Optional[str] = None # YYYY-MM-DD
    
class SyncResponse(BaseModel):
    status: str
    processed_count: int
    present: int
    late: int
    absent: int
