from fastapi import FastAPI, HTTPException
import httpx
import os
from datetime import datetime, date, timedelta
from dotenv import load_dotenv
from typing import Dict, List, Any

from . import schemas

load_dotenv()

CORE_TRAINING_URL = os.getenv("CORE_TRAINING_API_URL", "http://localhost:8001")
GATEKEEPER_URL = os.getenv("GATEKEEPER_API_URL", "http://localhost:8002")

app = FastAPI(title="Integration Middleware", description="Middleware for syncing attendance")

async def fetch_data(url: str) -> Any:
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, timeout=10.0)
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")

async def patch_data(url: str, json_data: dict) -> Any:
    async with httpx.AsyncClient() as client:
        try:
            response = await client.patch(url, json=json_data, timeout=10.0)
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            print(f"Failed to patch {url}: {e}")
            return None

@app.post("/sync-attendance", response_model=schemas.SyncResponse)
async def sync_attendance(req: schemas.SyncRequest):
    t_date = req.target_date
    date_query = f"?target_date={t_date}" if t_date else ""
    
    # 1. Fetch data from APIs
    trainees = await fetch_data(f"{CORE_TRAINING_URL}/trainees")
    sessions = await fetch_data(f"{CORE_TRAINING_URL}/sessions")
    enrollments = await fetch_data(f"{CORE_TRAINING_URL}/enrollments")
    logs = await fetch_data(f"{GATEKEEPER_URL}/logs{date_query}")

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

        # If we passed a target_date, only process sessions on that date
        if t_date and s_time.date().isoformat() != t_date:
            continue

        card_code = trainee["CardCode"]
        arrival_time = card_logs.get(card_code)

        status = "Absent"
        if arrival_time:
             # Calculate difference
             # Note: we might have an issue if the log is on a different day,
             # but our Gatekeeper query should have filtered by target_date.
             # Let's check lateness against start time. 
             # Present: arrival <= start_time + 15m
             limit_time = s_time + timedelta(minutes=15)
             
             if arrival_time <= limit_time:
                 status = "Present"
             else:
                 status = "Late"

        # 3. Update the CoreTraining API via PATCH
        url = f"{CORE_TRAINING_URL}/enrollments/{entry['EnrollmentID']}"
        await patch_data(url, {"AttendanceStatus": status})

        stats[status.lower()] += 1
        stats["processed_count"] += 1

    return schemas.SyncResponse(
        status="Success",
        **stats
    )
