from fastapi import FastAPI, HTTPException
import httpx
import os
from datetime import datetime, date, timedelta
from dotenv import load_dotenv
from typing import Dict, List, Any
import logging
import json

from . import schemas

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: [MIDDLEWARE] %(message)s")

CORE_TRAINING_URL = os.getenv("CORE_TRAINING_API_URL")
GATEKEEPER_URL = os.getenv("GATEKEEPER_API_URL")
API_KEY = os.getenv("API_KEY", "secret-token")

headers = {"X-API-Key": API_KEY}

app = FastAPI(title="Integration Middleware", description="Middleware for syncing attendance")

async def fetch_data(url: str) -> Any:
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=10.0)
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")

async def post_data(url: str, json_data: dict) -> Any:
    """
    Gửi dữ liệu qua phương thức POST tới một API khác.

    Args:
        url (str): Địa chỉ API đích.
        json_data (dict): Dữ liệu JSON cần gửi.

    Returns:
        Any: Kết quả trả về từ API (thường là list hoặc dict).

    Raises:
        HTTPException (503): Nếu không thể kết nối tới service hoặc xảy ra lỗi mạng.
    """
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, json=json_data, headers=headers, timeout=10.0)
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")

async def patch_data(url: str, json_data: dict) -> Any:
    """
    Cập nhật dữ liệu qua phương thức PATCH.

    Sử dụng để gửi các bản cập nhật trạng thái đã tính toán về Core API.

    Args:
        url (str): Địa chỉ API đích.
        json_data (dict): Dữ liệu JSON chứa các trường cần cập nhật.

    Returns:
        Any: Kết quả JSON từ API hoặc None nếu xảy ra lỗi.
    """
    async with httpx.AsyncClient() as client:
        try:
            response = await client.patch(url, json=json_data, headers=headers, timeout=10.0)
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            print(f"Failed to patch {url}: {e}")
            return None

@app.post("/sync-attendance", response_model=schemas.SyncResponse)
async def sync_attendance(req: schemas.SyncRequest):
    """
    Quy trình điều phối (Orchestrator) thực hiện đồng bộ dữ liệu điểm danh giữa các hệ thống.

    Quy trình thực hiện theo 3 giai đoạn:
    1. **Thu thập dữ liệu (Aggregation)**: Gọi CoreTraining API để lấy danh sách học viên, 
       lịch học, đăng ký lớp và gọi GateKeeper API để lấy nhật ký quẹt thẻ.
    2. **Xử lý Logic (Processing)**: So sánh thời gian quẹt thẻ đầu tiên của học viên 
       với thời gian bắt đầu lớp học để xác định trạng thái (Present/Late/Absent).
    3. **Đồng bộ hóa (Synchronization)**: Thực hiện Bulk Update các trạng thái đã tính toán 
       vào cơ sở dữ liệu gốc thông qua CoreTraining API.

    Args:
        req (schemas.SyncRequest): Chứa thông tin ngày (`target_date`) cần thực hiện đồng bộ.

    Returns:
        schemas.SyncResponse: Thống kê kết quả đồng bộ thành công.
    """
    logging.info("="*50)
    logging.info(f"🚀 BẮT ĐẦU QUY TRÌNH ĐỒNG BỘ ĐIỂM DANH (Target Date: {req.target_date})")
    
    t_date = req.target_date
    date_query = f"?target_date={t_date}" if t_date else ""
    
    # 1. Fetch data from APIs
    logging.info("⏳ Bước 1: Fetch dữ liệu từ API 1 và API 2...")
    
    logging.info(f"   -> Gọi CoreTraining_API để lấy danh sách Học viên...")
    trainees = await fetch_data(f"{CORE_TRAINING_URL}/trainees")
    
    logging.info(f"   -> Gọi CoreTraining_API để lấy danh sách Lịch học...")
    sessions = await fetch_data(f"{CORE_TRAINING_URL}/sessions{date_query}")
    
    session_ids = [s["SessionID"] for s in sessions]
    if not session_ids:
        logging.info("   -> Không tìm thấy lịch học nào. Kết thúc quá trình.")
        return schemas.SyncResponse(status="No sessions found", processed_count=0, present=0, late=0, absent=0)
        
    logging.info(f"   -> Gọi CoreTraining_API để lấy danh sách Lớp đăng ký (Enrollment)...")
    enroll_filter = {"session_ids": session_ids}
    enrollments = await post_data(f"{CORE_TRAINING_URL}/enrollments/search", enroll_filter)
    
    logging.info(f"   -> Gọi GateKeeper_API để lấy lịch sử quẹt thẻ (EntryLogs)...")
    log_filter = {"target_date": t_date} if t_date else {}
    logs = await post_data(f"{GATEKEEPER_URL}/logs/search", log_filter)

    # Build lookups
    trainee_dict = {t["TraineeID"]: t for t in trainees}
    session_dict = {s["SessionID"]: s for s in sessions}

    # Group logs by CardCode to find the earliest tap for each CardCode
    # (Assuming the first tap of the day is the arrival tap)
    card_logs: Dict[str, datetime] = {}
    for log in logs:
        tap_time_str = log["TapTime"]
        # Handle string parsing
        try:
           tap_time = datetime.fromisoformat(tap_time_str)
        except ValueError:
           # fallback for other date formats
           tap_time = datetime.strptime(tap_time_str, "%Y-%m-%dT%H:%M:%S")

        card_code = log["CardCode"]
        if card_code not in card_logs or tap_time < card_logs[card_code]:
            card_logs[card_code] = tap_time

    stats = {"present": 0, "late": 0, "absent": 0, "processed_count": 0}

    # 2. Process enrollments and calculate attendance
    logging.info("⚙️ Bước 2: Thực hiện logic tính toán trạng thái (Present, Late, Absent)...")
    bulk_updates = []
    
    for entry in enrollments:
        if entry["AttendanceStatus"] != "Pending":
            continue # Skip already processed
            
        trainee = trainee_dict.get(entry["TraineeID"])
        session = session_dict.get(entry["SessionID"])
        
        if not trainee or not session:
            continue
            
        # Parse session start time
        try:
            s_time = datetime.fromisoformat(session["StartTime"])
        except ValueError:
            s_time = datetime.strptime(session["StartTime"], "%Y-%m-%dT%H:%M:%S")

        card_code = trainee["CardCode"]
        arrival_time = card_logs.get(card_code)

        status = "Absent"
        if arrival_time:
             # Present: arrival <= start_time + 15m
             limit_time = s_time + timedelta(minutes=15)
             if arrival_time <= limit_time:
                 status = "Present"
             else:
                 status = "Late"

        bulk_updates.append({
            "EnrollmentID": entry['EnrollmentID'],
            "AttendanceStatus": status
        })
        logging.info(f"   - Học viên {trainee['FullName']} (Thẻ: {card_code}) -> State: {status} (Thời gian quẹt thẻ: {arrival_time})")

        stats[status.lower()] += 1
        stats["processed_count"] += 1

    # 3. Update the CoreTraining API via Bulk PATCH
    if bulk_updates:
        logging.info(f"📤 Bước 3: Gửi {len(bulk_updates)} thay đổi điểm danh (Bulk Update) về CoreTraining API...")
        url = f"{CORE_TRAINING_URL}/enrollments/bulk"
        await patch_data(url, {"updates": bulk_updates})
    
    logging.info(f"✅ HOÀN TẤT ĐỒNG BỘ: {json.dumps(stats)}")
    logging.info("="*50)

    return schemas.SyncResponse(
        status="Success",
        **stats
    )
