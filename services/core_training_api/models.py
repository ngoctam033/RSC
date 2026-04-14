from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from .database import Base

class Trainee(Base):
    __tablename__ = "Trainee"

    TraineeID = Column(Integer, primary_key=True, index=True, autoincrement=True)
    FullName = Column(String(100))
    CardCode = Column(String(50), unique=True, index=True)
    Email = Column(String(100))

    enrollments = relationship("Enrollment", back_populates="trainee")

class ClassSession(Base):
    __tablename__ = "ClassSession"

    SessionID = Column(Integer, primary_key=True, index=True, autoincrement=True)
    SessionName = Column(String(200))
    StartTime = Column(DateTime)
    EndTime = Column(DateTime)

    enrollments = relationship("Enrollment", back_populates="session")

class Enrollment(Base):
    __tablename__ = "Enrollment"

    EnrollmentID = Column(Integer, primary_key=True, index=True, autoincrement=True)
    TraineeID = Column(Integer, ForeignKey("Trainee.TraineeID"))
    SessionID = Column(Integer, ForeignKey("ClassSession.SessionID"))
    AttendanceStatus = Column(String(20), default="Pending") # Pending, Present, Late, Absent

    trainee = relationship("Trainee", back_populates="enrollments")
    session = relationship("ClassSession", back_populates="enrollments")
