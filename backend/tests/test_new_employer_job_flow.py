"""
Kiểm thử luồng nghiệp vụ trọn vẹn với tài khoản Nhà tuyển dụng MỚI (DB SQLite tạm + dữ liệu seed):
  Đăng ký employer -> đăng tin (không cần gửi recruiter_id) -> Admin thấy tin "pending" -> Admin duyệt
  -> tin "approved" xuất hiện ở API công khai & /api/bootstrap với ĐÚNG hồ sơ doanh nghiệp.
Kèm: không đăng tin được dưới tên công ty khác; đổi vai trò sang employer tự có hồ sơ doanh nghiệp.
Chạy:  cd backend && python -m pytest tests/test_new_employer_job_flow.py -v
"""
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

_TMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TMP.name) / 'new_employer_flow.db'}"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


class NewEmployerJobFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._ctx = TestClient(app)
        cls.c = cls._ctx.__enter__()  # chạy lifespan -> tạo bảng + seed

    @classmethod
    def tearDownClass(cls):
        cls._ctx.__exit__(None, None, None)
        from app.db.database import engine

        engine.dispose()

    # ── tiện ích ──
    def _login(self, email, password="123456"):
        r = self.c.post("/api/auth/login", json={"email": email, "password": password})
        self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        return {"Authorization": "Bearer " + d["access_token"]}, d["user"]

    def _register_employer(self, company):
        email = f"ntd.{uuid4().hex[:8]}@gmail.com"
        r = self.c.post("/api/users", json={
            "role": "employer", "full_name": "Chủ Doanh Nghiệp Mới", "email": email,
            "phone": "0912345678", "password": "matkhau123", "company_name": company,
        })
        self.assertEqual(r.status_code, 201, r.text)
        return email

    def _job_payload(self, title, **extra):
        payload = {
            "category_id": 1, "location_id": 1, "title": title,
            "description": "Pha chế đồ uống theo công thức, phục vụ khách tại quầy.",
            "requirements": "Nhanh nhẹn, trung thực.", "salary_min": 25000, "salary_max": 30000,
            "job_type": "part-time", "work_time": "Ca tối", "quantity": 2,
            "end_date": (date.today() + timedelta(days=30)).isoformat(), "status": "pending",
        }
        payload.update(extra)
        return payload

    def _boot(self):
        return self.c.get("/api/bootstrap").json()

    # ── kịch bản chính ──
    def test_new_employer_post_admin_approve_student_sees(self):
        company = f"Trà sữa Mới {uuid4().hex[:4]}"
        email = self._register_employer(company)

        # 1. Đăng ký xong đã có hồ sơ doanh nghiệp trong DB
        boot = self._boot()
        user = next(u for u in boot["users"] if u["email"] == email)
        profile = next(p for p in boot["employer_profiles"] if p["user_id"] == user["id"])
        self.assertEqual(profile["company_name"], company)

        # 2. Đăng tin KHÔNG gửi recruiter_id -> Backend tự lấy hồ sơ theo token, trạng thái "pending"
        h_emp, _ = self._login(email, "matkhau123")
        title = f"Nhân viên pha chế {uuid4().hex[:6]}"
        r = self.c.post("/api/jobs", json=self._job_payload(title), headers=h_emp)
        self.assertEqual(r.status_code, 201, r.text)
        body = r.json()
        job = body["job"]
        self.assertEqual(job["status"], "pending")
        self.assertEqual(job["recruiter_id"], profile["id"])
        self.assertEqual(body["company"]["company_name"], company)

        # 3. Admin thấy tin chờ duyệt (bootstrap & GET /api/jobs?status=pending) -> duyệt
        boot_job = next(j for j in self._boot()["jobs"] if j["id"] == job["id"])
        self.assertEqual(boot_job["status"], "pending")
        self.assertEqual(boot_job["employer_id"], profile["id"])   # frontend tra công ty theo employer_profiles.id
        pending = self.c.get("/api/jobs", params={"status": "pending", "limit": 200}).json()["jobs"]
        self.assertIn(job["id"], [j["id"] for j in pending])

        h_admin, _ = self._login("admin@gmail.com")
        r = self.c.patch(f"/api/admin/jobs/{job['id']}/review",
                         json={"status": "approved", "approved_by": 1}, headers=h_admin)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["job"]["status"], "approved")

        # 4. Sinh viên thấy tin ở API công khai (mặc định status=approved) và trong /api/bootstrap
        public = self.c.get("/api/jobs", params={"limit": 200}).json()["jobs"]
        self.assertIn(job["id"], [j["id"] for j in public])
        boot_job = next(j for j in self._boot()["jobs"] if j["id"] == job["id"])
        self.assertEqual(boot_job["status"], "approved")
        self.assertTrue(boot_job["approved_at"])

    def test_employer_cannot_post_under_another_company(self):
        email = self._register_employer(f"Công ty Thử {uuid4().hex[:4]}")
        h_emp, _ = self._login(email, "matkhau123")
        other_profile_id = self._boot()["employer_profiles"][0]["id"]   # Highlands Coffee (dữ liệu seed)
        r = self.c.post("/api/jobs", json=self._job_payload("Tin giả danh công ty khác", recruiter_id=other_profile_id),
                        headers=h_emp)
        self.assertEqual(r.status_code, 403, r.text)

    def test_role_change_to_employer_creates_profile_and_can_post(self):
        email = f"sv.{uuid4().hex[:8]}@gmail.com"
        r = self.c.post("/api/users", json={"role": "student", "full_name": "Sinh Viên Chuyển Vai Trò",
                                             "email": email, "phone": "0912345679", "password": "matkhau123"})
        self.assertEqual(r.status_code, 201, r.text)
        uid = r.json()["user"]["id"]
        h_admin, _ = self._login("admin@gmail.com")
        r = self.c.patch(f"/api/users/{uid}/role", json={"role": "employer"}, headers=h_admin)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(any(p["user_id"] == uid for p in self._boot()["employer_profiles"]),
                        "đổi vai trò sang employer phải tự tạo hồ sơ doanh nghiệp")
        h_emp, _ = self._login(email, "matkhau123")
        r = self.c.post("/api/jobs", json=self._job_payload(f"Tin sau đổi vai trò {uuid4().hex[:4]}"), headers=h_emp)
        self.assertEqual(r.status_code, 201, r.text)


if __name__ == "__main__":
    unittest.main()
