from fastapi import FastAPI, Depends, HTTPException, Security, Query
from fastapi.security.api_key import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, datetime
import os
import logging
import json

from . import models, schemas
from .database import engine, get_db

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: [CORE_TRAINING] %(message)s")

# Security constants
MAX_QUERY_LIMIT = 100

API_KEY = os.getenv("API_KEY", "secret-token")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=True)

async def get_api_key(api_key_header: str = Security(api_key_header)):
    if api_key_header == API_KEY:
        return api_key_header
    raise HTTPException(status_code=403, detail="Could not validate API key")

# Create the database tables if they don't exist
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="CoreTraining API", description="API for managing trainees and sessions")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/trainees", response_model=List[schemas.TraineePublic], dependencies=[Depends(get_api_key)])
def read_trainees(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Lấy danh sách học viên (chỉ ID và CardCode) với tính năng phân trang an toàn.
    
    Lưu ý: api_key được dùng để xác thực và định danh người gửi yêu cầu. 
    Trong endpoint này, chỉ trả về TraineeID và CardCode cho mục đích định danh.

    Args:
        skip (int): Số lượng bản ghi cần bỏ qua.
        limit (int): Số lượng bản ghi tối đa trả về (tối đa `MAX_QUERY_LIMIT`).
        db (Session): Phiên làm việc với cơ sở dữ liệu.
    """
    # 1. Validation: Đảm bảo skip và limit không âm
    if skip < 0 or limit < 0:
        raise HTTPException(status_code=400, detail="Skip and limit must be non-negative integers")

    # 2. Hard limit: Ép limit không vượt quả MAX_QUERY_LIMIT
    safe_limit = min(limit, MAX_QUERY_LIMIT)

    logging.info(f"🗄️ [CoreTrainingDB] Đang truy vấn danh sách Học viên - ID & CardCode (skip={skip}, limit={safe_limit})...")
    
    # Truy vấn và trả về danh sách Trainee (FastAPI sẽ lọc theo schema TraineePublic)
    trainees = db.query(models.Trainee).offset(skip).limit(safe_limit).all()
    
    logging.info(f"📤 Trả về kết quả: {len(trainees)} Học viên")
    return trainees

@app.get("/sessions", response_model=List[schemas.ClassSession], dependencies=[Depends(get_api_key)])
def read_sessions(
    target_date: Optional[date] = None, 
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db)
):
    """
    Truy vấn danh sách lịch học (sessions) từ cơ sở dữ liệu với tính năng phân trang an toàn.
    
    Hàm này hỗ trợ lấy toàn bộ lịch học hoặc lọc theo một ngày cụ thể. Dữ liệu được 
    trả về dưới dạng danh sách các đối tượng ClassSession.

    Args:
        target_date (Optional[date]): Ngày cụ thể muốn lấy lịch học (định dạng YYYY-MM-DD). 
        skip (int): Số lượng bản ghi muốn bỏ qua ban đầu (tối thiểu 0).
        limit (int): Số lượng bản ghi tối đa muốn lấy (tối đa `MAX_QUERY_LIMIT`).
        db (Session): Phiên làm việc với cơ sở dữ liệu SQLAlchemy.
    """
    # 1. Validation: Đảm bảo skip và limit không âm
    if skip < 0 or limit < 0:
        raise HTTPException(status_code=400, detail="Skip and limit must be non-negative integers")

    # 2. Hard limit: Ép limit không vượt quả MAX_QUERY_LIMIT
    safe_limit = min(limit, MAX_QUERY_LIMIT)

    query = db.query(models.ClassSession)
    if target_date:
        logging.info(f"🗄️ [CoreTrainingDB] Đang truy vấn Danh sách Lịch học (Filter: target_date={target_date}, skip={skip}, limit={safe_limit})...")
        start_datetime = datetime(target_date.year, target_date.month, target_date.day)
        end_datetime = datetime(target_date.year, target_date.month, target_date.day, 23, 59, 59)
        query = query.filter(models.ClassSession.StartTime >= start_datetime, models.ClassSession.StartTime <= end_datetime)
    else:
        logging.info(f"🗄️ [CoreTrainingDB] Đang truy vấn Danh sách Lịch học (Tất cả ngày, skip={skip}, limit={safe_limit})...")
        
    sessions = query.offset(skip).limit(safe_limit).all()
    # Log response
    logging.info(f"📤 Trả về kết quả: {len(sessions)} Lịch học")
    return sessions

@app.post("/enrollments/search", response_model=List[schemas.EnrollmentPublicResponse], dependencies=[Depends(get_api_key)])
def read_enrollments(
    filter_data: schemas.EnrollmentFilter,
    db: Session = Depends(get_db)
):
    """
    Truy vấn danh sách lớp đăng ký (Enrollments) kèm thông tin học viên và lịch học qua Request Body.

    Args:
        filter_data (schemas.EnrollmentFilter): Đối tượng chứa các bộ lọc:
            - session_ids (Optional[List[int]]): Tối đa 50 IDs.
            - skip (int): Mặc định 0.
            - limit (int): Tối đa `MAX_QUERY_LIMIT`.
        db (Session): Phiên làm việc với cơ sở dữ liệu.
    """
    # 1. Validation
    if filter_data.skip < 0 or filter_data.limit < 0:
        raise HTTPException(status_code=400, detail="Skip and limit must be non-negative integers")

    # 2. Security: Giới hạn session_ids
    if filter_data.session_ids and len(filter_data.session_ids) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 session_ids allowed per request")

    # 3. Hard limit cho phân trang
    safe_limit = min(filter_data.limit, MAX_QUERY_LIMIT)

    query = db.query(models.Enrollment)
    if filter_data.session_ids:
        logging.info(f"🗄️ [CoreTrainingDB] Đang truy vấn Enrollment cho {len(filter_data.session_ids)} sessions (skip={filter_data.skip}, limit={safe_limit})...")
        query = query.filter(models.Enrollment.SessionID.in_(filter_data.session_ids))
    else:
        logging.info(f"🗄️ [CoreTrainingDB] Đang truy vấn toàn bộ Enrollments (skip={filter_data.skip}, limit={safe_limit})...")
        
    enrollments = query.offset(filter_data.skip).limit(safe_limit).all()
    
    logging.info(f"📤 Trả về kết quả: {len(enrollments)} Enrollments")
    return enrollments

@app.patch("/enrollments/bulk", response_model=dict, dependencies=[Depends(get_api_key)])
def bulk_update_enrollments(
    bulk_update: schemas.EnrollmentBulkUpdate,
    db: Session = Depends(get_db)
):
    """
    Cập nhật hàng loạt (Bulk Update) trạng thái điểm danh cho nhiều học viên cùng lúc.

    Hàm này sử dụng phương thức `bulk_update_mappings` của SQLAlchemy để thực thi một 
    lệnh cập nhật duy nhất cho toàn bộ danh sách, giúp tối ưu hóa hiệu suất vượt trội 
    so với việc lặp qua từng bản ghi (giảm thiểu số lượng Round-trip tới Database).

    Args:
        bulk_update (schemas.EnrollmentBulkUpdate): Đối tượng chứa danh sách các 
            cặp (EnrollmentID, AttendanceStatus) cần cập nhật.
        db (Session): Phiên làm việc với cơ sở dữ liệu.

    Returns:
        dict: Thông báo trạng thái thành công và số lượng bản ghi đã được cập nhật.

    Workflow:
        1. Chuyển đổi dữ liệu từ Pydantic model sang danh sách các dictionary.
        2. Thực thi giao dịch (transaction) cập nhật hàng loạt vào DB.
        3. Commit dữ liệu và trả về phản hồi cho client.
    """
    # Log request body
    logging.info(f"📥 Nhận yêu cầu Bulk Update: {len(bulk_update.updates)} học viên sẽ được lưu...")
    
    # Security: Giới hạn số lượng bản ghi để tránh làm treo Database
    if len(bulk_update.updates) > 500:
        logging.error(f"Bulk update rejected: {len(bulk_update.updates)} exceeds limit of 500")
        raise HTTPException(status_code=400, detail="Maximum 500 records allowed per bulk update request")
    
    # Optimized bulk update
    update_data = [{"EnrollmentID": item.EnrollmentID, "AttendanceStatus": item.AttendanceStatus} for item in bulk_update.updates]
    
    logging.info(f"🗄️ [CoreTrainingDB] Thực thi Bulk Update TRANSACTION...")
    db.bulk_update_mappings(models.Enrollment, update_data)
    db.commit()
    
    response = {"message": "Bulk update successful", "updated_count": len(update_data)}
    # Log response
    logging.info(f"✅ Hoàn tất lưu dữ liệu! OK.")
    return response

@app.patch("/enrollments/{enrollment_id}", response_model=schemas.EnrollmentResponse, dependencies=[Depends(get_api_key)])
def update_enrollment_status(
    enrollment_id: int, 
    enrollment_update: schemas.EnrollmentUpdate, 
    db: Session = Depends(get_db)
):
    """
    Cập nhật trạng thái điểm danh cho một bản ghi đăng ký (Enrollment) cụ thể.

    Args:
        enrollment_id (int): ID của bản ghi đăng ký cần cập nhật.
        enrollment_update (schemas.EnrollmentUpdate): Đối tượng chứa trạng thái mới 
            (ví dụ: 'Present', 'Late', 'Absent').
        db (Session): Phiên làm việc với cơ sở dữ liệu.

    Returns:
        models.Enrollment: Bản ghi đã được cập nhật thông tin mới nhất từ cơ sở dữ liệu.

    Raises:
        HTTPException (404): Nếu không tìm thấy enrollment_id tương ứng trong hệ thống.
    """
    # Log request body
    logging.info(f"Request to /enrollments/{enrollment_id}: {enrollment_update.model_dump_json()}")
    
    db_enrollment = db.query(models.Enrollment).filter(models.Enrollment.EnrollmentID == enrollment_id).first()
    if not db_enrollment:
        logging.error(f"Enrollment {enrollment_id} not found")
        raise HTTPException(status_code=404, detail="Enrollment not found")
    
    db_enrollment.AttendanceStatus = enrollment_update.AttendanceStatus
    db.commit()
    db.refresh(db_enrollment)
    
    # Log response
    logging.info(f"Response from /enrollments/{enrollment_id}: Status updated to {db_enrollment.AttendanceStatus}")
    return db_enrollment
