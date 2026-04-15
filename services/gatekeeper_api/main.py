from fastapi import FastAPI, Depends, HTTPException, Security
from fastapi.security.api_key import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import date, datetime
import os
import logging

from . import models, schemas
from .database import engine, get_db

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: [GATEKEEPER] %(message)s")

API_KEY = os.getenv("API_KEY", "secret-token")
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=True)

async def get_api_key(api_key_header: str = Security(api_key_header)):
    if api_key_header == API_KEY:
        return api_key_header
    raise HTTPException(status_code=403, detail="Could not validate API key")

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="GateKeeper API", description="API for retrieving tap logs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security constants
MAX_QUERY_LIMIT = 500

@app.post("/logs/search", response_model=List[schemas.EntryLog], dependencies=[Depends(get_api_key)])
def read_logs(
    filter_data: schemas.LogFilter,
    db: Session = Depends(get_db)
):
    """
    Tìm kiếm và truy vấn lịch sử quẹt thẻ từ GateKeeper Database.

    Hàm này cho phép lọc bản ghi theo một ngày cụ thể hoặc lấy danh sách tổng quát 
    kèm theo tính năng phân trang (pagination) an toàn.

    Args:
        filter_data (schemas.LogFilter): Đối tượng chứa các bộ lọc:
            - target_date (Optional[date]): Ngày muốn tra cứu log (YYYY-MM-DD).
            - skip (int): Số lượng bản ghi bỏ qua (tối thiểu 0).
            - limit (int): Số lượng bản ghi tối đa trả về (tối đa `MAX_QUERY_LIMIT`).
        db (Session): Phiên làm việc với cơ sở dữ liệu.

    Returns:
        List[models.EntryLog]: Danh sách các lượt quẹt thẻ tìm thấy.
    """
    # 1. Validation: Đảm bảo không âm
    if filter_data.skip < 0 or filter_data.limit < 0:
        raise HTTPException(status_code=400, detail="Skip and limit must be non-negative integers")

    # 2. Security: Ép limit không vượt quả MAX_QUERY_LIMIT
    safe_limit = min(filter_data.limit, MAX_QUERY_LIMIT)

    # Log request body
    logging.info(f"📥 Nhận yêu cầu quét Log (Target Date: {filter_data.target_date}, skip={filter_data.skip}, limit={safe_limit})")
    
    query = db.query(models.EntryLog)
    
    if filter_data.target_date:
        logging.info(f"🗄️ [GateKeeperDB] Đang truy vấn EntryLogs trong CSDL theo ngày {filter_data.target_date}...")
        start_datetime = datetime(filter_data.target_date.year, filter_data.target_date.month, filter_data.target_date.day)
        end_datetime = datetime(filter_data.target_date.year, filter_data.target_date.month, filter_data.target_date.day, 23, 59, 59)
        query = query.filter(models.EntryLog.TapTime >= start_datetime, models.EntryLog.TapTime <= end_datetime)
    else:
        logging.info(f"🗄️ [GateKeeperDB] Đang truy vấn tất cả EntryLogs...")
    
    logs = query.offset(filter_data.skip).limit(safe_limit).all()
    # Log response
    logging.info(f"📤 Trả về kết quả: Tìm thấy {len(logs)} lượt quét thẻ.")
    return logs
