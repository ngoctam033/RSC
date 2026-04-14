# ĐỀ TEST ỨNG VIÊN: IT Application Integration

## Tiêu đề: Bài test Kỹ năng Lập trình Tích hợp & Middleware
**Thời gian hoàn thành:** 2 ngày.

---

### 1. BỐI CẢNH BÀI TOÁN
Công ty chúng tôi đang sử dụng 2 hệ thống phần mềm chạy trên 2 database MS SQL độc lập không liên thông với nhau:

*   **CoreTrainingDB**: Hệ thống quản lý đào tạo, chứa thông tin Học viên (Trainee), Lịch học (ClassSession), và Danh sách đăng ký lớp (Enrollment).
*   **GateKeeperDB**: Hệ thống an ninh tòa nhà, chuyên ghi nhận lịch sử quẹt thẻ từ (RFID) tại cửa ra vào của học viên (EntryLog).

*Gửi kèm là file `Script-db.sql` để tạo 2 database này.*

---

### 2. YÊU CẦU
Bạn hãy đóng vai trò là một **Integration Developer**, xây dựng một giải pháp tích hợp bao gồm 3 thành phần (Services) hoàn toàn độc lập:

#### Task 1: Xây dựng CoreTraining API
*   Viết một **RESTful API Service** chỉ kết nối với `CoreTrainingDB`.
*   Cung cấp các endpoint để:
    *   Lấy danh sách Lịch học/Học viên.
    *   Cập nhật trạng thái điểm danh (`AttendanceStatus`).

#### Task 2: Xây dựng GateKeeper API
*   Viết một **RESTful API Service** thứ hai chỉ kết nối với `GateKeeperDB`.
*   Cung cấp endpoint để lấy danh sách Log quẹt thẻ theo ngày.

#### Task 3: Xây dựng Middleware
*   Viết một **Web Middleware** đóng vai trò trung gian.
*   **Lưu ý:** Middleware này **KHÔNG ĐƯỢC PHÉP** kết nối trực tiếp vào bất kỳ Database nào.
*   **Luồng xử lý:**
    1. Middleware gọi API của Task 2 để lấy lịch sử quẹt thẻ.
    2. Middleware gọi API của Task 1 để lấy lịch học.
    3. Thực hiện logic tính toán:
        *   **Present:** Sớm/trễ <= 15p.
        *   **Late:** Trễ > 15p.
        *   **Absent:** Không có log.
    4. Middleware gọi API (phương thức `PUT`/`PATCH`) của Task 1 để update trạng thái điểm danh vào hệ thống gốc.

---

### 3. SẢN PHẨM CẦN NỘP
1.  **Source Code:** Chứa toàn bộ mã nguồn của Middleware và các Web API.
2.  **File Database Script (nếu có):** Script database "trạm trung chuyển" cho Middleware để lưu trữ log tạm và đối chiếu dữ liệu (nếu kiến trúc của bạn yêu cầu).
3.  **File README:** Hướng dẫn cách cài đặt và chạy code (setup biến môi trường, run server...).
4.  **Video Demo (Khuyến khích):** Một video quay màn hình. Ứng viên tự chạy các request bằng Postman và thuyết minh ngắn gọn luồng đi của dữ liệu.