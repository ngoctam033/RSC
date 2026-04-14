from sqlalchemy import Column, Integer, String, DateTime
from .database import Base

class EntryLog(Base):
    __tablename__ = "EntryLog"

    LogID = Column(Integer, primary_key=True, index=True, autoincrement=True)
    CardCode = Column(String(50), index=True)
    TapTime = Column(DateTime)
    GateName = Column(String(50))
