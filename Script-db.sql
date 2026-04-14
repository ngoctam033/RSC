-- =================================================================
-- 1. TẠO DATABASE 1: CoreTrainingDB 
-- =================================================================

CREATE DATABASE CoreTrainingDB;
GO
USE CoreTrainingDB;
GO

-- Tạo bảng Học viên
CREATE TABLE Trainee (
    TraineeID INT IDENTITY(1,1) PRIMARY KEY,
    FullName NVARCHAR(100),
    CardCode VARCHAR(50) UNIQUE,
    Email VARCHAR(100)
);

-- Tạo bảng Lịch học
CREATE TABLE ClassSession (
    SessionID INT IDENTITY(1,1) PRIMARY KEY,
    SessionName NVARCHAR(200),
    StartTime DATETIME,
    EndTime DATETIME
);

-- Tạo bảng Đăng ký & Trạng thái điểm danh
CREATE TABLE Enrollment (
    EnrollmentID INT IDENTITY(1,1) PRIMARY KEY,
    TraineeID INT FOREIGN KEY REFERENCES Trainee(TraineeID),
    SessionID INT FOREIGN KEY REFERENCES ClassSession(SessionID),
    AttendanceStatus VARCHAR(20) DEFAULT 'Pending' -- Pending, Present, Late, Absent
);
GO

-- INSERT 10 HỌC VIÊN
INSERT INTO Trainee (FullName, CardCode, Email) VALUES 
('Nguyen Van A', 'RFID-001', 'a.nguyen@test.com'),
('Tran Thi B', 'RFID-002', 'b.tran@test.com'),
('Le Van C', 'RFID-003', 'c.le@test.com'),
('Pham Thi D', 'RFID-004', 'd.pham@test.com'),
('Hoang Van E', 'RFID-005', 'e.hoang@test.com'),
('Vu Thi F', 'RFID-006', 'f.vu@test.com'),
('Do Van G', 'RFID-007', 'g.do@test.com'),
('Ngo Thi H', 'RFID-008', 'h.ngo@test.com'),
('Dang Van I', 'RFID-009', 'i.dang@test.com'),
('Bui Thi K', 'RFID-010', 'k.bui@test.com');

-- INSERT 5 LỊCH HỌC (Ngày 02/04/2026)
INSERT INTO ClassSession (SessionName, StartTime, EndTime) VALUES
('Ky nang Lanh dao', '2026-04-02 08:00:00', '2026-04-02 11:00:00'),
('Ky nang Thuyet trinh', '2026-04-02 13:30:00', '2026-04-02 16:30:00'),
('Quan ly Thoi gian', '2026-04-03 08:00:00', '2026-04-03 11:00:00'),
('Tu duy Phan bien', '2026-04-03 13:30:00', '2026-04-03 16:30:00'),
('Lam viec Nhom', '2026-04-04 08:00:00', '2026-04-04 11:00:00');

-- INSERT 20 DÒNG ĐĂNG KÝ (Tất cả đang Pending)
INSERT INTO Enrollment (TraineeID, SessionID, AttendanceStatus) VALUES
(1, 1, 'Pending'), (2, 1, 'Pending'), (3, 1, 'Pending'), (4, 1, 'Pending'), (5, 1, 'Pending'),
(6, 2, 'Pending'), (7, 2, 'Pending'), (8, 2, 'Pending'), (9, 2, 'Pending'), (10, 2, 'Pending'),
(1, 3, 'Pending'), (3, 3, 'Pending'), (5, 3, 'Pending'), (7, 3, 'Pending'), (9, 3, 'Pending'),
(2, 4, 'Pending'), (4, 4, 'Pending'), (6, 4, 'Pending'), (8, 4, 'Pending'), (10, 4, 'Pending');
GO

-- =================================================================
-- 2. TẠO DATABASE 2: GateKeeperDB 
-- =================================================================
CREATE DATABASE GateKeeperDB;
GO
USE GateKeeperDB;
GO

-- Tạo bảng Lưu log quẹt thẻ
CREATE TABLE EntryLog (
    LogID INT IDENTITY(1,1) PRIMARY KEY,
    CardCode VARCHAR(50),
    TapTime DATETIME,
    GateName VARCHAR(50)
);
GO

-- INSERT 15 DÒNG LOG QUẸT THẺ (Trong ngày 02/04/2026)
INSERT INTO EntryLog (CardCode, TapTime, GateName) VALUES
('RFID-001', '2026-04-02 07:45:00', 'MainGate'),
('RFID-002', '2026-04-02 07:55:00', 'MainGate'),
('RFID-003', '2026-04-02 08:10:00', 'MainGate'),
('RFID-004', '2026-04-02 08:30:00', 'MainGate'), 
('RFID-006', '2026-04-02 13:15:00', 'MainGate'), 
('RFID-007', '2026-04-02 13:20:00', 'MainGate'),
('RFID-007', '2026-04-02 13:21:00', 'MainGate'),
('RFID-008', '2026-04-02 14:00:00', 'MainGate'), 
('RFID-009', '2026-04-02 13:25:00', 'MainGate'),
('RFID-001', '2026-04-02 12:00:00', 'CanteenGate'),
('RFID-002', '2026-04-02 12:05:00', 'CanteenGate'),
('RFID-004', '2026-04-02 12:10:00', 'CanteenGate'),
('RFID-006', '2026-04-02 12:15:00', 'CanteenGate');
GO
