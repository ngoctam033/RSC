# API Specification

Toàn bộ ứng dụng sử dụng chuẩn OpenAPI. Do đó, người dùng có thể trải nghiệm trực tiếp thông qua Swagger UI bằng cách vào đường dẫn `/docs` của mỗi service (VD. `http://localhost:8001/docs`).

Dưới đây là đặc tả chung cho các Endpoints.

---

## 1. CoreTraining API (Port: 8001)

> [!IMPORTANT]
> Tất cả các endpoint của **CoreTraining API** đều yêu cầu Header xác thực `X-API-Key`.

### 1.1. Lấy danh sách Học viên
*   **Endpoint:** `GET /trainees`
*   **Description:** Lấy danh sách học viên hiện có trong toàn trung tâm.
*   **Response (200 OK):** (Thông tin riêng tư như Email đã được ẩn)
    ```json
    [
      {
        "TraineeID": 1,
        "FullName": "Nguyen Van A",
        "CardCode": "RFID-001"
      }
    ]
    ```

### 1.2. Lấy danh sách Lịch Học
*   **Endpoint:** `GET /sessions?target_date=YYYY-MM-DD`
*   **Description:** Lấy các buổi học hệ thống đang thiết lập. Nếu truyền `target_date`, API sẽ chỉ lọc trả về ngày mong muốn để giảm băng thông.
*   **Parameters:** 
    * `skip` (int): Mặc định 0.
    * `limit` (int): Tối đa 100.
*   **Response (200 OK):**
    ```json
    [
      {
        "SessionName": "Ky nang Lanh dao",
        "StartTime": "2026-04-02T08:00:00",
        "EndTime": "2026-04-02T11:00:00",
        "SessionID": 1
      }
    ]
    ```

### 1.3. Lấy danh sách Đăng ký / Điểm danh (Search)
*   **Endpoint:** `POST /enrollments/search`
*   **Description:** Liệt kê các quan hệ lớp học đang được đăng ký (Học viên & Lịch học) kèm Status.
*   **Request Body:**
    ```json
    {
      "session_ids": [1, 2],
      "skip": 0,
      "limit": 100
    }
    ```
*   **Constraints:** 
    * `session_ids` (List[int]): Tối đa 50 ID/request.
    * `skip` (int), `limit` (int): Phân trang an toàn (max 100).
*   **Response (200 OK):**
    ```json
    [
      {
        "TraineeID": 1,
        "SessionID": 1,
        "AttendanceStatus": "Pending",
        "EnrollmentID": 1, 
        "trainee": { "FullName": "Nguyen Van A", ... },
        "session": { "SessionName": "Ky nang Lanh dao", ... }
      }
    ]
    ```

### 1.4. Update trạng thái Điểm danh (Từng Record)
*   **Endpoint:** `PATCH /enrollments/{enrollment_id}`
*   **Description:** Partial update trường AttendanceStatus. Middleware sử dụng endpoint này để ghi kết quả cuối cùng.
*   **Request Body:**
    ```json
    {
      "AttendanceStatus": "Present"
    }
    ```

### 1.5. Update trạng thái Điểm danh (Hàng loạt / Bulk)
*   **Endpoint:** `PATCH /enrollments/bulk`
*   **Description:** Update trạng thái cho nhiều Enrollment cùng một lúc nhằm giải quyết N+1 query. Hệ thống khống chế tối đa **500 bản ghi** cho mỗi lần Bulk Update để đảm bảo hiệu năng DB.
*   **Request Body:**
    ```json
    {
      "updates": [
        { "EnrollmentID": 1, "AttendanceStatus": "Present" },
        { "EnrollmentID": 2, "AttendanceStatus": "Late" }
      ]
    }
    ```
*   **Response (200 OK):**
    ```json
    {
      "message": "Bulk update successful",
      "updated_count": 2
    }
    ```

---

## 2. GateKeeper API (Port: 8002)

> [!IMPORTANT]
> Tất cả các endpoint của **GateKeeper API** đều yêu cầu Header xác thực `X-API-Key`.

### 2.1. Lấy dữ liệu Logs theo ngày
*   **Endpoint:** `POST /logs/search`
*   **Description:** Lấy tất cả lịch sử quẹt cổng. API nhận filter ngay tại request body (`target_date`) để lấy log của ngày hôm đó.
*   **Constraints:** Phân trang an toàn với `skip` và `limit` (tối đa **500 bản ghi** mỗi trang).
*   **Request Body:**
    ```json
    {
      "target_date": "2026-04-02"
    }
    ```
*   **Response (200 OK):**
    ```json
    [
      {
        "CardCode": "RFID-001",
        "TapTime": "2026-04-02T07:45:00",
        "GateName": "MainGate",
        "LogID": 1
      }
    ]
    ```

---

## 3. Middleware Service (Port: 8003)

### 3.1. Đồng bộ điểm danh
*   **Endpoint:** `POST /sync-attendance`
*   **Description:** Endpoint webhook trung tâm. Khi được Trigger, Webhook sẽ thực hiện tính toán Fetch & Patch đến 2 API ở trên.
*   **Request Body:**
    ```json
    {
      "target_date": "2026-04-02" 
    }
    ```
    *Lưu ý: Parameter `target_date` dùng để ép hệ thống chỉ đối soát data của riêng một ngày (Optional).*
*   **Response (200 OK):**
    ```json
    {
      "status": "Success",
      "processed_count": 20,
      "present": 8,
      "late": 2,
      "absent": 10
    }
    ```
