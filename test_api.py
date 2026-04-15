import os
import requests
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()

CORE_TRAINING_URL = os.getenv("CORE_TRAINING_API_URL", "http://localhost:8001")
GATEKEEPER_URL = os.getenv("GATEKEEPER_API_URL", "http://localhost:8002")
MIDDLEWARE_URL = "http://localhost:8003"
API_KEY = os.getenv("API_KEY", "secret-token")

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

def test_api():
    print("="*50)
    print("🚀 BẮT ĐẦU KIỂM TRA HỆ THỐNG INTEGRATION API")
    print("="*50)

    results = {
        "passed": 0,
        "failed": 0,
        "details": []
    }

    def log_result(name, success, detail=""):
        if success:
            print(f"✅ [PASS] {name} {detail}")
            results["passed"] += 1
            results["details"].append(f"PASS: {name}")
        else:
            print(f"❌ [FAIL] {name} - {detail}")
            results["failed"] += 1
            results["details"].append(f"FAIL: {name} ({detail})")

    # 1. Test CoreTraining: Get Trainees
    try:
        res = requests.get(f"{CORE_TRAINING_URL}/trainees", headers=headers, timeout=5)
        # time.sleep(10)
        if res.status_code == 200:
            data = res.json()
            log_result("CoreTraining API - Get Trainees", True, f"\nResponse: {data}")
        else:
            log_result("CoreTraining API - Get Trainees", False, f"HTTP {res.status_code}")
    except Exception as e:
        log_result("CoreTraining API - Get Trainees", False, str(e))

    # 2. Test CoreTraining: Get Sessions
    try:
        res = requests.get(f"{CORE_TRAINING_URL}/sessions", headers=headers, timeout=5)
        # time.sleep(10)
        if res.status_code == 200:
            count = len(res.json())
            log_result("CoreTraining API - Get Sessions", True, f"({count} sessions)")
        else:
            log_result("CoreTraining API - Get Sessions", False, f"HTTP {res.status_code}")
    except Exception as e:
        log_result("CoreTraining API - Get Sessions", False, str(e))

    # 3. Test GateKeeper: Post Logs Search
    try:
        payload = {"target_date": "2026-04-02"}
        res = requests.post(f"{GATEKEEPER_URL}/logs/search", json=payload, headers=headers, timeout=5)
        # time.sleep(10)
        if res.status_code == 200:
            count = len(res.json())
            log_result("GateKeeper API - Search Logs", True, f"({count} logs on 2026-04-02)")
        else:
            log_result("GateKeeper API - Search Logs", False, f"HTTP {res.status_code}")
    except Exception as e:
         log_result("GateKeeper API - Search Logs", False, str(e))

    # 4. Test Middleware: Sync Attendance
    try:
        target_date = "2026-04-02"
        payload = {"target_date": target_date}
        res = requests.post(f"{MIDDLEWARE_URL}/sync-attendance", json=payload, timeout=10)
        
        if res.status_code == 200:
            data = res.json()
            log_result("Middleware - Sync Attendance", True, f"Trạng thái: {data.get('status')}")
            
            # --- THỐNG KÊ CHI TIẾT ---
            print("\n" + "="*60)
            print(f"📊 BÁO CÁO ĐIỂM DANH CHI TIẾT (Ngày: {target_date})")
            print("="*60)
            
            # Lấy danh sách sessions của ngày đó
            sessions_res = requests.get(f"{CORE_TRAINING_URL}/sessions?target_date={target_date}", headers=headers)
            sessions = sessions_res.json()
            
            if sessions:
                # Lấy danh sách enrollments cho các session này bằng phương thức POST (Body)
                session_ids = [s["SessionID"] for s in sessions]
                payload = {"session_ids": session_ids}
                enroll_res = requests.post(f"{CORE_TRAINING_URL}/enrollments/search", json=payload, headers=headers)
                enrollments = enroll_res.json()
                
                for sess in sessions:
                    s_id = sess["SessionID"]
                    s_name = sess["SessionName"]
                    print(f"\n📘 Môn học: {s_name}")
                    print("-" * 30)
                    
                    # Lọc enrollments của session này
                    sess_enrolls = [e for e in enrollments if e["SessionID"] == s_id]
                    
                    categories = {"Present": "✅ Đúng giờ", "Late": "⚠️ Đi trễ  ", "Absent": "❌ Vắng mặt"}
                    
                    for status, label in categories.items():
                        students = [e["trainee"]["FullName"] for e in sess_enrolls if e["AttendanceStatus"] == status]
                        if students:
                            print(f"{label}: {', '.join(students)}")
                        else:
                            print(f"{label}: (Trống)")
            else:
                print("Không tìm thấy lịch học cho ngày này.")
            print("="*60 + "\n")
            
        else:
            log_result("Middleware - Sync Attendance", False, f"HTTP {res.status_code} - {res.text}")
    except Exception as e:
         log_result("Middleware - Sync Attendance", False, str(e))

    # Summary
    print("="*50)
    print("📈 TỔNG KẾT TEST (SUMMARY)")
    print("="*50)
    print(f"Tổng số bài Test : {results['passed'] + results['failed']}")
    print(f"Thành công (PASS): {results['passed']}")
    print(f"Thất bại (FAIL)  : {results['failed']}")
    
    if results["failed"] > 0:
        print("\n⚠️ VUI LÒNG KIỂM TRA LẠI:")
        print("1. Chắc chắn bạn đã chạy 'docker compose up -d'")
        print("2. Chắc chắn 'API_KEY' trong file .env chính xác.")
    else:
         print("\n🎉 Hệ thống Microservices đang hoạt động hoàn hảo!")

if __name__ == "__main__":
    test_api()
