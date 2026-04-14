from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import date, datetime

from . import models, schemas
from .database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="GateKeeper API", description="API for retrieving tap logs")

@app.get("/logs", response_model=List[schemas.EntryLog])
def read_logs(
    target_date: Optional[date] = None, 
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db)
):
    query = db.query(models.EntryLog)
    
    if target_date:
        # For simplicity, filtering by extracting date part
        # Note: func.date is sqlite/postgres specific, but SQLAlchemy handles common functions 
        # Check if python datetime filtering is safer across dbs
        start_datetime = datetime(target_date.year, target_date.month, target_date.day)
        end_datetime = datetime(target_date.year, target_date.month, target_date.day, 23, 59, 59)
        query = query.filter(models.EntryLog.TapTime >= start_datetime, models.EntryLog.TapTime <= end_datetime)
        
    return query.offset(skip).limit(limit).all()
