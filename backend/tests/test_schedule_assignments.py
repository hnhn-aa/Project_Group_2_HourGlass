"""
Kiểm thử luồng phân công ca hai chiều Nhà tuyển dụng <-> Sinh viên.
Dữ liệu seed: employer1 (users.id = 4) sở hữu job 1; đơn #1 = student1 ứng tuyển job 1.
Test đặt đơn #1 sang "trúng tuyển" (status_id = 4) rồi kiểm tra:
  - NTD tạo / sửa / xóa ca cho SV đã trúng tuyển; ca mới ở trạng thái pending
  - NTD khác / SV chưa trúng tuyển -> 403
  - SV xác nhận / từ chối (kèm lý do) qua PUT; /api/bootstrap trả shift_status + clean_note
  - Cảnh báo ca nằm ngoài khung giờ rảnh
Chạy:  cd backend && python -m unittest tests.test_schedule_assignments -v
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

_TMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TMP.name) / 'assign.db'}"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.services.schedule_services import build_schedule_note, parse_schedule_note  # noqa: E402

DAY = "2031-03-17"   # Thứ 2 (day_of_week = 1)


def at(hhmm, day=DAY):
    return f"{day}T{hhmm}:00"


class NoteStatusPrefix(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(parse_schedule_note("Ghi chú cũ")["shift_status"], "accepted")
        self.assertEqual(parse_schedule_note(None)["clean_note"], "")
        n = build_schedule_note("pending", "Mang đồng phục")
        self.assertEqual(n, "[STATUS:PENDING] Mang đồng phục")
        p = parse_schedule_note(build_schedule_note("rejected", "Ca tối", "Trùng lịch thi [cuối kỳ]"))
        self.assertEqual(p["shift_status"], "rejected")
        self.assertEqual(p["decline_reason"], "Trùng lịch thi [cuối kỳ)")
        self.assertEqual(p["clean_note"], "Ca tối")
        self.assertEqual(parse_schedule_note("[STATUS:CONFIRMED] ")["shift_status"], "accepted")


class EmployerAssignsShift(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._ctx = TestClient(app)
        cls.c = cls._ctx.__enter__()
        from app.db.database import SessionLocal
        from app.models.application import Application

        db = SessionLocal()
        try:
            db.query(Application).filter(Application.id == 1).update({"status_id": 4})
            db.commit()
        finally:
            db.close()

    @classmethod
    def tearDownClass(cls):
        cls._ctx.__exit__(None, None, None)
        from app.db.database import engine

        engine.dispose()

    def _login(self, email):
        r = self.c.post("/api/auth/login", json={"email": email, "password": "123456"})
        self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        return {"Authorization": "Bearer " + d["access_token"]}, d["user"]

    def _sid(self, user_id):
        boot = self.c.get("/api/bootstrap").json()
        return next(s["id"] for s in boot["student_profiles"] if s["user_id"] == user_id)

    def _boot_sched(self, sched_id):
        boot = self.c.get("/api/bootstrap").json()
        return next(s for s in boot["schedules"] if s["id"] == sched_id)

    def test_two_way_flow(self):
        emp, _ = self._login("employer1@gmail.com")
        stu, stu_user = self._login("student1@gmail.com")
        sid = self._sid(stu_user["id"])

        # SV khai báo giờ rảnh Thứ 2 08:00–12:00
        r = self.c.post(
            "/api/availabilities",
            json={"student_id": sid, "day_of_week": 1, "start_time": "08:00", "end_time": "12:00"},
            headers=stu,
        )
        self.assertEqual(r.status_code, 201, r.text)

        body = {"student_id": sid, "job_id": 1, "title": "Ca phục vụ", "note": "Mang đồng phục"}

        # NTD tạo ca trong giờ rảnh -> 201, pending, không cảnh báo
        r = self.c.post("/api/schedules", json={**body, "start_datetime": at("08:00"), "end_datetime": at("11:00")}, headers=emp)
        self.assertEqual(r.status_code, 201, r.text)
        d = r.json()
        self.assertFalse(d["outside_availability"])
        s1 = d["schedule"]
        self.assertEqual(s1["shift_status"], "pending")
        self.assertEqual(s1["note"], "[STATUS:PENDING] Mang đồng phục")

        # Ca ngoài giờ rảnh -> vẫn tạo nhưng có cảnh báo
        r = self.c.post("/api/schedules", json={**body, "start_datetime": at("18:00"), "end_datetime": at("21:00")}, headers=emp)
        self.assertEqual(r.status_code, 201, r.text)
        self.assertTrue(r.json()["outside_availability"])
        self.assertIn("08:00–12:00", r.json()["warning"])
        s2 = r.json()["schedule"]

        # Trùng lịch -> 409
        r = self.c.post("/api/schedules", json={**body, "start_datetime": at("10:00"), "end_datetime": at("12:00")}, headers=emp)
        self.assertEqual(r.status_code, 409, r.text)

        # Thiếu job / NTD khác / job của NTD khác / SV chưa trúng tuyển -> 403
        r = self.c.post("/api/schedules", json={**body, "job_id": None, "start_datetime": at("13:00"), "end_datetime": at("14:00")}, headers=emp)
        self.assertEqual(r.status_code, 403, r.text)
        emp2, _ = self._login("employer2@gmail.com")
        r = self.c.post("/api/schedules", json={**body, "start_datetime": at("13:00"), "end_datetime": at("14:00")}, headers=emp2)
        self.assertEqual(r.status_code, 403, r.text)
        self.assertEqual(self.c.delete(f"/api/schedules/{s1['id']}", headers=emp2).status_code, 403)
        r = self.c.post("/api/schedules", json={**body, "job_id": 2, "start_datetime": at("13:00"), "end_datetime": at("14:00")}, headers=emp)
        self.assertEqual(r.status_code, 403, r.text)

        # NTD không được tự xác nhận thay SV
        r = self.c.put(f"/api/schedules/{s1['id']}", json={"shift_status": "accepted"}, headers=emp)
        self.assertEqual(r.status_code, 403, r.text)

        # Bootstrap: shift_status + clean_note, note cũ giữ nguyên
        b = self._boot_sched(s1["id"])
        self.assertEqual((b["shift_status"], b["clean_note"]), ("pending", "Mang đồng phục"))
        self.assertTrue(b["note"].startswith("[STATUS:PENDING]"))

        # SV xác nhận ca 1, từ chối ca 2 (thiếu lý do -> 422)
        r = self.c.put(f"/api/schedules/{s1['id']}", json={"shift_status": "accepted"}, headers=stu)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["schedule"]["shift_status"], "accepted")
        r = self.c.put(f"/api/schedules/{s2['id']}", json={"shift_status": "rejected"}, headers=stu)
        self.assertEqual(r.status_code, 422, r.text)
        r = self.c.put(f"/api/schedules/{s2['id']}", json={"shift_status": "rejected", "decline_reason": "Lịch học tối"}, headers=stu)
        self.assertEqual(r.status_code, 200, r.text)
        b = self._boot_sched(s2["id"])
        self.assertEqual((b["shift_status"], b["decline_reason"], b["clean_note"]), ("rejected", "Lịch học tối", "Mang đồng phục"))

        # Ca đã từ chối không chặn ca mới cùng giờ
        r = self.c.post("/api/schedules", json={**body, "start_datetime": at("18:00"), "end_datetime": at("20:00")}, headers=emp)
        self.assertEqual(r.status_code, 201, r.text)

        # NTD sửa ghi chú -> giữ "đã nhận"; NTD đổi giờ -> về "chờ xác nhận"
        r = self.c.put(f"/api/schedules/{s1['id']}", json={"note": "Đến sớm 10 phút"}, headers=emp)
        self.assertEqual(r.json()["schedule"]["shift_status"], "accepted")
        self.assertEqual(r.json()["schedule"]["clean_note"], "Đến sớm 10 phút")
        r = self.c.put(f"/api/schedules/{s1['id']}", json={"start_datetime": at("09:00")}, headers=emp)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["schedule"]["shift_status"], "pending")

        # SV tự tạo ca cá nhân -> accepted
        r = self.c.post(
            "/api/schedules",
            json={"student_id": sid, "title": "Học nhóm", "start_datetime": at("14:00"), "end_datetime": at("16:00")},
            headers=stu,
        )
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["schedule"]["shift_status"], "accepted")
        own = r.json()["schedule"]
        # NTD không được động vào ca cá nhân (không gắn job) của SV
        self.assertEqual(self.c.delete(f"/api/schedules/{own['id']}", headers=emp).status_code, 403)

        # NTD hủy ca đã giao
        self.assertEqual(self.c.delete(f"/api/schedules/{s1['id']}", headers=emp).status_code, 200)


class EmployerCreatesStudentResponds(unittest.TestCase):
    """Luồng chính, từng bước một: NTD tạo ca -> Sinh viên XÁC NHẬN hoặc TỪ CHỐI (kèm lý do)."""

    DAY = "2031-06-02"

    @classmethod
    def setUpClass(cls):
        cls._ctx = TestClient(app)
        cls.c = cls._ctx.__enter__()
        from app.db.database import SessionLocal
        from app.models.application import Application

        db = SessionLocal()
        try:   # đơn #1 = student1 -> job 1 (employer1): trúng tuyển
            db.query(Application).filter(Application.id == 1).update({"status_id": 4})
            db.commit()
        finally:
            db.close()
        cls.emp = cls._login(cls, "employer1@gmail.com")[0]
        cls.stu, stu_user = cls._login(cls, "student1@gmail.com")
        cls.other_stu = cls._login(cls, "student2@gmail.com")[0]
        boot = cls.c.get("/api/bootstrap").json()
        cls.sid = next(s["id"] for s in boot["student_profiles"] if s["user_id"] == stu_user["id"])

    @classmethod
    def tearDownClass(cls):
        cls._ctx.__exit__(None, None, None)
        from app.db.database import engine

        engine.dispose()

    def _login(self, email):
        r = self.c.post("/api/auth/login", json={"email": email, "password": "123456"})
        assert r.status_code == 200, r.text
        d = r.json()
        return {"Authorization": "Bearer " + d["access_token"]}, d["user"]

    def _assign(self, frm, to, note="Ca kiểm thử"):
        r = self.c.post(
            "/api/schedules",
            json={"student_id": self.sid, "job_id": 1, "title": f"Ca {frm}", "note": note,
                  "start_datetime": f"{self.DAY}T{frm}:00", "end_datetime": f"{self.DAY}T{to}:00"},
            headers=self.emp,
        )
        self.assertEqual(r.status_code, 201, r.text)
        s = r.json()["schedule"]
        self.assertEqual(s["shift_status"], "pending")
        return s

    def _boot(self, sched_id):
        return next(s for s in self.c.get("/api/bootstrap").json()["schedules"] if s["id"] == sched_id)

    def test_student_accepts_assigned_shift(self):
        s = self._assign("07:00", "09:00")
        r = self.c.put(f"/api/schedules/{s['id']}", json={"shift_status": "accepted"}, headers=self.stu)
        self.assertEqual(r.status_code, 200, r.text)
        b = self._boot(s["id"])
        self.assertEqual((b["shift_status"], b["clean_note"], b["decline_reason"]), ("accepted", "Ca kiểm thử", ""))
        self.assertEqual(b["note"], "[STATUS:CONFIRMED] Ca kiểm thử")
        self.assertTrue(b["assigned_by_employer"])

    def test_student_declines_with_reason(self):
        s = self._assign("10:00", "12:00")
        r = self.c.put(f"/api/schedules/{s['id']}", json={"shift_status": "rejected", "decline_reason": "  "}, headers=self.stu)
        self.assertEqual(r.status_code, 422, r.text)   # thiếu lý do
        r = self.c.put(f"/api/schedules/{s['id']}", json={"shift_status": "rejected", "decline_reason": "Lịch thi cuối kỳ"}, headers=self.stu)
        self.assertEqual(r.status_code, 200, r.text)
        b = self._boot(s["id"])
        self.assertEqual((b["shift_status"], b["decline_reason"], b["clean_note"]), ("rejected", "Lịch thi cuối kỳ", "Ca kiểm thử"))

        # NTD giao lại ca bị từ chối -> quay về chờ xác nhận, lý do cũ được xóa
        r = self.c.put(f"/api/schedules/{s['id']}", json={"shift_status": "pending"}, headers=self.emp)
        self.assertEqual(r.status_code, 200, r.text)
        b = self._boot(s["id"])
        self.assertEqual((b["shift_status"], b["decline_reason"]), ("pending", ""))

    def test_other_student_cannot_respond(self):
        s = self._assign("13:00", "15:00")
        for body in ({"shift_status": "accepted"}, {"shift_status": "rejected", "decline_reason": "Không phải ca của tôi"}):
            r = self.c.put(f"/api/schedules/{s['id']}", json=body, headers=self.other_stu)
            self.assertEqual(r.status_code, 403, r.text)
        self.assertEqual(self._boot(s["id"])["shift_status"], "pending")

    def test_anonymous_cannot_respond(self):
        s = self._assign("16:00", "17:00")
        r = self.c.put(f"/api/schedules/{s['id']}", json={"shift_status": "accepted"})
        self.assertEqual(r.status_code, 401, r.text)


class ShiftVsInterviewClash(unittest.TestCase):
    """Ca làm việc không được trùng giờ với lịch phỏng vấn (đơn status_id = 3) của cùng sinh viên.
    Seed: đơn #2 = student2 ứng tuyển job 2 (của employer1)."""

    IV_DAY = "2031-05-05"

    @classmethod
    def setUpClass(cls):
        cls._ctx = TestClient(app)
        cls.c = cls._ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls._ctx.__exit__(None, None, None)
        from app.db.database import engine

        engine.dispose()

    def _login(self, email):
        r = self.c.post("/api/auth/login", json={"email": email, "password": "123456"})
        self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        return {"Authorization": "Bearer " + d["access_token"]}, d["user"]

    def test_interview_blocks_overlapping_shift(self):
        emp, _ = self._login("employer1@gmail.com")
        stu, stu_user = self._login("student2@gmail.com")
        boot = self.c.get("/api/bootstrap").json()
        sid = next(s["id"] for s in boot["student_profiles"] if s["user_id"] == stu_user["id"])

        # NTD mời phỏng vấn 09:00–10:00 kèm địa điểm
        r = self.c.patch(
            "/api/applications/2/status",
            json={"status": "interview", "note": f"{self.IV_DAY}T09:00-10:00 | Phòng họp A"},
            headers=emp,
        )
        self.assertEqual(r.status_code, 200, r.text)
        app2 = next(a for a in self.c.get("/api/bootstrap").json()["applications"] if a["id"] == 2)
        self.assertEqual((app2["interview_at"], app2["interview_end_at"], app2["interview_location"]),
                         (f"{self.IV_DAY}T09:00", f"{self.IV_DAY}T10:00", "Phòng họp A"))

        def create(frm, to):
            return self.c.post(
                "/api/schedules",
                json={"student_id": sid, "title": "Ca cá nhân", "start_datetime": f"{self.IV_DAY}T{frm}:00",
                      "end_datetime": f"{self.IV_DAY}T{to}:00"},
                headers=stu,
            )

        # Ca chồng lên giờ phỏng vấn -> 409, thông báo nêu rõ là lịch PHỎNG VẤN
        r = create("09:30", "11:00")
        self.assertEqual(r.status_code, 409, r.text)
        self.assertIn("phỏng vấn", r.json()["detail"])
        self.assertIn("Phòng họp A", r.json()["detail"])

        # Nối tiếp ngay sau buổi phỏng vấn -> hợp lệ
        r = create("10:00", "12:00")
        self.assertEqual(r.status_code, 201, r.text)
        shift = r.json()["schedule"]

        # Sửa ca dời vào giờ phỏng vấn -> 409
        r = self.c.put(f"/api/schedules/{shift['id']}", json={"start_datetime": f"{self.IV_DAY}T08:30:00"}, headers=stu)
        self.assertEqual(r.status_code, 409, r.text)

        # Phỏng vấn không ghi giờ kết thúc -> tính 60 phút
        r = self.c.patch(
            "/api/applications/2/status",
            json={"status": "interview", "note": f"{self.IV_DAY}T14:00"},
            headers=emp,
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(create("14:30", "15:30").status_code, 409)
        self.assertEqual(create("15:00", "16:00").status_code, 201)


if __name__ == "__main__":
    unittest.main()
