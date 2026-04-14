from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import List, Optional

class TraineeBase(BaseModel):
    FullName: str
    CardCode: str
    Email: str

class Trainee(TraineeBase):
    TraineeID: int
    model_config = ConfigDict(from_attributes=True)

class ClassSessionBase(BaseModel):
    SessionName: str
    StartTime: datetime
    EndTime: datetime

class ClassSession(ClassSessionBase):
    SessionID: int
    model_config = ConfigDict(from_attributes=True)

class EnrollmentBase(BaseModel):
    TraineeID: int
    SessionID: int
    AttendanceStatus: str

class Enrollment(EnrollmentBase):
    EnrollmentID: int
    model_config = ConfigDict(from_attributes=True)

class EnrollmentUpdate(BaseModel):
    AttendanceStatus: str

class EnrollmentResponse(Enrollment):
    trainee: Optional[Trainee] = None
    session: Optional[ClassSession] = None
    model_config = ConfigDict(from_attributes=True)
