# Integration Developer Test Project

Giải pháp này bao gồm 3 services độc lập (CoreTraining API, GateKeeper API, Middleware) được viết bằng **FastAPI** và **Python**, triển khai dễ dàng bằng **Docker Compose**.

## 1. Yêu cầu hệ thống
- Docker và Docker Compose.
- (Tùy chọn) Python 3.12+ nếu muốn chạy giả lập code không qua Docker.

## 2. Cài đặt và Khởi chạy

### Bước 1: Setup Biến môi trường
Copy mẫu cấu hình:
```bash
cp .env.example .env
```
Mặc định trong file `.env` sử dụng **SQLite** để dễ dàng chạy thử nghiệm mà không cần cài MSSQL Server.
Nếu bạn muốn trỏ vào CSDL MSSQL thật, hãy comment dòng SQLite và uncomment dòng `mssql+pyodbc` trong file `.env`.

### Bước 2: Chạy các Services
Mở terminal tại thư mục gốc của dự án và chạy:
```bash
docker-compose up --build -d
```
Hệ thống sẽ chạy 3 services tại 3 port:
- **CoreTraining API:** http://localhost:8001
- **GateKeeper API:** http://localhost:8002
- **Middleware API:** http://localhost:8003

### Bước 3: Generate Mock Data
Nếu bạn dùng SQLite (mặc định), hãy chạy script seed để tạo Database với data như trong đề bài:
```bash
# Chạy ở terminal local nếu có python:
pip install -r requirements.txt
python seed.py

# HOẶC chạy thông qua docker-compose
docker-compose exec core-training-api python seed.py
```

## 3. Cách Test Bằng Swagger UI Hoặc Postman

### A. Kiểm tra data gốc
- Truy cập CoreTraining Danh sách học viên: `http://localhost:8001/trainees`
- Truy cập GateKeeper để xem log ngày 02/04/2026: `http://localhost:8002/logs?target_date=2026-04-02`
- Truy cập để xem điểm danh ban đầu (Tất cả là `Pending`): `http://localhost:8001/enrollments`

### B. Kích hoạt tính điểm danh qua Middleware
Gọi POST Request đến Middleware qua Postman hoặc Swagger:
- **Swagger UI:** `http://localhost:8003/docs` -> Chạy endpoint `/sync-attendance`
- **Body JSON:**
```json
{
  "target_date": "2026-04-02"
}
```
*Ghi chú: Nếu truyền lên `"target_date"`, hệ thống chỉ quét log và cập nhật lịch học của ngày đó.*

### C. Xem kết quả
Truy cập lại API CoreTraining để xem trạng thái điểm danh đã được thay đổi từ `Pending` sang `Present`/`Late`/`Absent`.
- `http://localhost:8001/enrollments`

## 4. Kiến trúc và Cấu trúc thư mục
- `/services/core_training_api`: Chỉ kết nối `CoreTrainingDB`
- `/services/gatekeeper_api`: Chỉ kết nối `GateKeeperDB`
- `/services/middleware`: Dịch vụ điều phối, đóng vai trò Webhook trung gian. Gọi thông qua HTTP REST, nhận list JSON về tính toán logic và gửi lại qua FETCH. **Hoàn toàn độc lập** với DB.
