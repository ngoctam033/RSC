from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from . import models, schemas
from .database import engine, get_db

# Create the database tables if they don't exist
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="CoreTraining API", description="API for managing trainees and sessions")

@app.get("/trainees", response_model=List[schemas.Trainee])
def read_trainees(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    trainees = db.query(models.Trainee).offset(skip).limit(limit).all()
    return trainees

@app.get("/sessions", response_model=List[schemas.ClassSession])
def read_sessions(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    sessions = db.query(models.ClassSession).offset(skip).limit(limit).all()
    return sessions

@app.get("/enrollments", response_model=List[schemas.EnrollmentResponse])
def read_enrollments(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    enrollments = db.query(models.Enrollment).offset(skip).limit(limit).all()
    return enrollments

@app.patch("/enrollments/{enrollment_id}", response_model=schemas.EnrollmentResponse)
def update_enrollment_status(
    enrollment_id: int, 
    enrollment_update: schemas.EnrollmentUpdate, 
    db: Session = Depends(get_db)
):
    db_enrollment = db.query(models.Enrollment).filter(models.Enrollment.EnrollmentID == enrollment_id).first()
    if not db_enrollment:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    
    db_enrollment.AttendanceStatus = enrollment_update.AttendanceStatus
    db.commit()
    db.refresh(db_enrollment)
    return db_enrollment
