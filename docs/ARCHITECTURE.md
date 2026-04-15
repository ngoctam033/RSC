# System Architecture

Tài liệu này mô tả kiến trúc của giải pháp Integration Developer Test. Toàn bộ hệ thống được thiết kế theo hướng **Microservices** để đảm bảo khả năng mở rộng, phân tách trách nhiệm rõ ràng, và đặc biệt tuân thủ yêu cầu về phân chia Database và giao tiếp Middleware.

## 1. Thành phần hệ thống

Hệ thống bao gồm 3 services độc lập:

1.  **CoreTraining API (Task 1)**
    *   **Nhiệm vụ:** Quản lý nghiệp vụ chính của Trung tâm đào tạo bao gồm quản lý Trainees (Học viên), ClassSessions (Lịch học), và Enrollments (Khóa học đăng ký / Điểm danh).
    *   **Database:** Độc quyền truy cập vào `CoreTrainingDB` (sử dụng SQLAlchemy ORM).
    *   **Port:** 8001
2.  **GateKeeper API (Task 2)**
    *   **Nhiệm vụ:** Quản lý nghiệp vụ ra vào cổng lưu trữ EntryLog (Lịch sử quẹt thẻ).
    *   **Database:** Độc quyền truy cập vào `GateKeeperDB`.
    *   **Port:** 8002
3.  **Middleware (Task 3)**
    *   **Nhiệm vụ:** Hoạt động như một trạm trung gian (Web API) làm nhiệm vụ đồng bộ điểm danh. Tách biệt hoàn toàn khỏi Database, Middleware này thuần túy nhận yêu cầu và làm cầu nối dữ liệu thông qua giao thức HTTP.
    *   **Port:** 8003

## 2. Luồng dữ liệu (Data Flow) - Đồng bộ điểm danh

Luồng dữ liệu đồng bộ diễn ra khi có một POST request được gọi đến Controller `/sync-attendance` của Middleware. Quá trình diễn ra như sau:

```mermaid
sequenceDiagram
    participant User/CRON Job
    participant Middleware
    participant GateKeeper_API
    participant CoreTraining_API
    
    User/CRON Job->>Middleware: POST /sync-attendance {target_date}
    
    Middleware->>CoreTraining_API: GET /trainees (X-API-Key)
    CoreTraining_API-->>Middleware: Trainees JSON
    
    Middleware->>CoreTraining_API: GET /sessions?target_date={target_date} (X-API-Key)
    CoreTraining_API-->>Middleware: Sessions JSON
    
    Middleware->>CoreTraining_API: POST /enrollments/search {session_ids: [...]} (X-API-Key)
    CoreTraining_API-->>Middleware: Enrollments JSON
    
    Middleware->>GateKeeper_API: POST /logs/search {target_date} (X-API-Key)
    GateKeeper_API-->>Middleware: EntryLogs JSON
    
    Note over Middleware: Tính toán AttendanceStatus theo Rule:<br/>Present (<= 15m)<br/>Late (> 15m)<br/>Absent (No log)<br/>Gom nhóm Updates thành Mảng
    
    Middleware->>CoreTraining_API: PATCH /enrollments/bulk {updates: [...]} (X-API-Key)
    CoreTraining_API-->>Middleware: 200 OK (Bulk Update Success)
    
    Middleware-->>User/CRON Job: {status: "Success", present, late, absent...}
```

## 3. Kiến trúc Triển khai (Docker)

Toàn bộ 3 ứng dụng FastAPI Python được cấu hình để biên dịch và chạy bằng Docker. Trong môi trường production, chúng sẽ giao tiếp nhau thông qua Docker Network. `docker compose.yml` định nghĩa service names để mapping network (VD. `http://core-training-api:8001`). 

### Lựa chọn Database (Cấu hình linh hoạt)

Để tạo thuận lợi cho quá trình review bài Test:
*   Mặc định hệ thống dùng driver `sqlite:///` để sinh ra hai file local database (`core_training.db`, `gatekeeper.db`). Giúp có thể chạy localhost mà không cần Database server riêng lẻ.
*   Để chạy với SQL Server gốc, chỉ cần thay đổi connection string thành driver `mssql+pyodbc` trong biến môi trường `.env`.

## 4. Tối ưu Hệ thống (System Design) & Bảo mật

### 4.1. Tối ưu hiệu năng
*   **Tối ưu N+1 Query & HTTP Call:** Middleware gom tất cả sự thay đổi của học viên lại và gọi **MỘT** request duy nhất tới `PATCH /enrollments/bulk` để update 1 lần cho hàng nghìn dòng, thay vì dùng vòng lặp gọi đơn lẻ.
*   **Tối ưu Băng thông (Query Filtering):** CoreTraining API thực hiện lọc dữ liệu ngay tại DB thông qua `target_date` và `session_ids`, tránh việc tải dữ liệu rác lên Middleware.

### 4.2. Cơ chế giảm thiểu tấn công & Bảo vệ tài nguyên
Hệ thống được trang bị các lớp bảo vệ để chống lại các lỗ hổng phổ biến:

*   **Chống DDoS/Resource Exhaustion (Safe Pagination):**
    *   Tất cả các API lấy danh sách đều được ép giới hạn `MAX_QUERY_LIMIT` (100 đối với Training và 500 đối với Logs). 
    *   Ngay cả khi client gửi tham số `limit` cực lớn, server sẽ tự động hạ về mức an toàn để bảo vệ RAM và CPU.
*   **Chống treo Database (Query Throttling):**
    *   Giới hạn danh sách `session_ids` tối đa 50 phần tử trong một câu lệnh truy vấn.
    *   Giới hạn `Bulk Update` tối đa 500 bản ghi/request để tránh việc khóa bảng (Table Lock) quá lâu.
*   **Bảo vệ quyền riêng tư (Data Masking):**
    *   Sử dụng `TraineePublic` schema để ẩn các thông tin nhạy cảm như `Email` trong các truy vấn thông thường. Chỉ trả về thông tin định danh (`TraineeID`, `FullName`, `CardCode`) phục vụ tích hợp.
*   **Bảo mật Internal API:**
    *   Xác thực qua **X-API-Key Header**.
    *   Cấu hình **CORS Middleware** để kiểm soát nguồn truy cập.
*   **Cô lập môi trường (Docker Build Context):**
    *   Mỗi API service được cấu hình build context riêng biệt, chỉ truy cập đúng thư mục của service đó, giảm thiểu rủi ro lộ lọt source code chéo giữa các container.

## 5. Công nghệ sử dụng

*   **Python 3.12** / **FastAPI**: Dùng cho toàn bộ Web Frameworks.
*   **SQLAlchemy / Pyodbc**: Kết nối cơ sở dữ liệu và ORM (Hỗ trợ Bulk Update).
*   **Httpx**: Dùng trong Middleware để tối ưu hóa requests chạy bất đồng bộ đa luồng.
*   **Pydantic**: Ràng buộc dữ liệu schema để đảm bảo tính an toàn dữ liệu trên Middleware.
