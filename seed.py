import os
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# Import models
from services.core_training_api import models as core_models
from services.gatekeeper_api import models as gate_models

load_dotenv()

CORE_TRAINING_DB_URL = os.getenv("CORE_TRAINING_DB_URL", "sqlite:///./core_training.db")
GATEKEEPER_DB_URL = os.getenv("GATEKEEPER_DB_URL", "sqlite:///./gatekeeper.db")

print("Initializing CoreTrainingDB...")
core_engine = create_engine(CORE_TRAINING_DB_URL, connect_args={"check_same_thread": False} if "sqlite" in CORE_TRAINING_DB_URL else {})
core_models.Base.metadata.create_all(bind=core_engine)
CoreSession = sessionmaker(bind=core_engine)

print("Initializing GateKeeperDB...")
gate_engine = create_engine(GATEKEEPER_DB_URL, connect_args={"check_same_thread": False} if "sqlite" in GATEKEEPER_DB_URL else {})
gate_models.Base.metadata.create_all(bind=gate_engine)
GateSession = sessionmaker(bind=gate_engine)

def seed_data():
    db_core = CoreSession()
    db_gate = GateSession()

    # Seed Trainees
    if db_core.query(core_models.Trainee).count() == 0:
        trainees = [
            ("Nguyen Van A", "RFID-001", "a.nguyen@test.com"),
            ("Tran Thi B", "RFID-002", "b.tran@test.com"),
            ("Le Van C", "RFID-003", "c.le@test.com"),
            ("Pham Thi D", "RFID-004", "d.pham@test.com"),
            ("Hoang Van E", "RFID-005", "e.hoang@test.com"),
            ("Vu Thi F", "RFID-006", "f.vu@test.com"),
            ("Do Van G", "RFID-007", "g.do@test.com"),
            ("Ngo Thi H", "RFID-008", "h.ngo@test.com"),
            ("Dang Van I", "RFID-009", "i.dang@test.com"),
            ("Bui Thi K", "RFID-010", "k.bui@test.com")
        ]
        for name, code, email in trainees:
            db_core.add(core_models.Trainee(FullName=name, CardCode=code, Email=email))
        
        db_core.commit()
        print("Seeded trainees.")

    # Seed Sessions
    if db_core.query(core_models.ClassSession).count() == 0:
        sessions = [
            ("Ky nang Lanh dao", "2026-04-02 08:00:00", "2026-04-02 11:00:00"),
            ("Ky nang Thuyet trinh", "2026-04-02 13:30:00", "2026-04-02 16:30:00"),
            ("Quan ly Thoi gian", "2026-04-03 08:00:00", "2026-04-03 11:00:00"),
            ("Tu duy Phan bien", "2026-04-03 13:30:00", "2026-04-03 16:30:00"),
            ("Lam viec Nhom", "2026-04-04 08:00:00", "2026-04-04 11:00:00")
        ]
        for name, start, end in sessions:
            db_core.add(core_models.ClassSession(
                SessionName=name, 
                StartTime=datetime.fromisoformat(start.replace(" ", "T")), 
                EndTime=datetime.fromisoformat(end.replace(" ", "T"))
            ))
        db_core.commit()
        print("Seeded sessions.")

    # Seed Enrollments
    if db_core.query(core_models.Enrollment).count() == 0:
        enrollments = [
            (1, 1), (2, 1), (3, 1), (4, 1), (5, 1),
            (6, 2), (7, 2), (8, 2), (9, 2), (10, 2),
            (1, 3), (3, 3), (5, 3), (7, 3), (9, 3),
            (2, 4), (4, 4), (6, 4), (8, 4), (10, 4)
        ]
        for t_id, s_id in enrollments:
            db_core.add(core_models.Enrollment(TraineeID=t_id, SessionID=s_id, AttendanceStatus="Pending"))
        db_core.commit()
        print("Seeded enrollments.")

    # Seed GateKeeper Logs
    if db_gate.query(gate_models.EntryLog).count() == 0:
        logs = [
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
            ('RFID-006', '2026-04-02 12:15:00', 'CanteenGate')
        ]
        for code, time_str, gate in logs:
            db_gate.add(gate_models.EntryLog(
                CardCode=code,
                TapTime=datetime.fromisoformat(time_str.replace(" ", "T")),
                GateName=gate
            ))
        db_gate.commit()
        print("Seeded gatekeeper logs.")

    db_core.close()
    db_gate.close()
    print("Seeding complete.")

if __name__ == "__main__":
    seed_data()
