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

    def _boot(self, public=False):
        """Dữ liệu /api/bootstrap. Mặc định gửi token Admin (thấy cả tin chưa duyệt); public=True: góc nhìn khách."""
        if public:
            return self.c.get("/api/bootstrap").json()
        if not getattr(self, "_admin_h", None):
            self._admin_h, _ = self._login("admin@gmail.com")
        return self.c.get("/api/bootstrap", headers=self._admin_h).json()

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
        h_admin, _ = self._login("admin@gmail.com")
        pending = self.c.get("/api/jobs", params={"status": "pending", "limit": 200}, headers=h_admin).json()["jobs"]
        self.assertIn(job["id"], [j["id"] for j in pending])
        # Khách KHÔNG thấy tin chờ duyệt ở bất kỳ API công khai nào
        self.assertNotIn(job["id"], [j["id"] for j in self._boot(public=True)["jobs"]])
        self.assertEqual(self.c.get(f"/api/jobs/{job['id']}").status_code, 404)
        self.assertEqual(self.c.get("/api/jobs", params={"status": "pending"}).status_code, 403)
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

    def test_uppercase_status_in_db_does_not_hide_jobs(self):
        """Bản ghi cũ lưu status chữ hoa ('PENDING') không được làm /api/bootstrap lỗi 500,
        và vẫn phải xuất hiện trong danh sách chờ duyệt của Admin -> duyệt xong Sinh viên thấy."""
        from sqlalchemy import text

        from app.db.database import engine

        email = self._register_employer(f"Công ty Hoa Thường {uuid4().hex[:4]}")
        h_emp, _ = self._login(email, "matkhau123")
        r = self.c.post("/api/jobs", json=self._job_payload(f"Tin chữ hoa {uuid4().hex[:6]}"), headers=h_emp)
        self.assertEqual(r.status_code, 201, r.text)
        job_id = r.json()["job"]["id"]
        with engine.begin() as conn:   # mô phỏng dữ liệu cũ / nhập tay SQL
            conn.execute(text("UPDATE jobs SET status = 'PENDING' WHERE id = :id"), {"id": job_id})

        self._boot()   # khởi tạo token Admin (bootstrap đầy đủ, kể cả tin chưa duyệt)
        r = self.c.get("/api/bootstrap", headers=self._admin_h)
        self.assertEqual(r.status_code, 200, r.text)
        boot_job = next(j for j in r.json()["jobs"] if j["id"] == job_id)
        self.assertEqual(boot_job["status"], "pending")

        h_admin, _ = self._login("admin@gmail.com")
        for url in ("/api/admin/jobs", "/api/jobs"):
            pending = self.c.get(url, params={"status": "pending", "limit": 100}, headers=h_admin).json()["jobs"]
            self.assertIn(job_id, [j["id"] for j in pending], url)
        admin_all = self.c.get("/jobs/admin/all", params={"status_filter": "pending"}, headers=h_admin)
        self.assertEqual(admin_all.status_code, 200, admin_all.text)
        self.assertIn(job_id, [j["id"] for j in admin_all.json()])

        # approved_by trỏ tới hồ sơ Admin không tồn tại -> vẫn duyệt được (không 404)
        r = self.c.patch(f"/api/admin/jobs/{job_id}/review",
                         json={"status": "approved", "approved_by": 99999}, headers=h_admin)
        self.assertEqual(r.status_code, 200, r.text)
        public = self.c.get("/api/jobs", params={"limit": 200}).json()["jobs"]
        self.assertIn(job_id, [j["id"] for j in public])

    def test_interview_time_and_reject_reason_survive_sync(self):
        """NTD mời phỏng vấn (kèm giờ) / từ chối (kèm lý do) -> /api/bootstrap trả interview_at / status_reason
        để Sinh viên & NTD vẫn thấy sau khi tải lại trang."""
        h_emp, _ = self._login("employer1@gmail.com")
        h_st, st_user = self._login("student3@gmail.com")
        boot = self._boot()
        sp = next(s for s in boot["student_profiles"] if s["user_id"] == st_user["id"])
        my_job_ids = {j["id"] for j in self.c.get("/jobs/employer/my-jobs", headers=h_emp).json() if j["status"] == "approved"}
        applied = {a["job_id"] for a in boot["applications"] if a["student_id"] == sp["id"]}
        job_id = next(iter(sorted(my_job_ids - applied)))
        r = self.c.post("/api/applications/json", json={"student_id": sp["id"], "job_id": job_id,
                                                        "cv_url": "/uploads/sample_cv_tai.pdf"}, headers=h_st)
        self.assertEqual(r.status_code, 201, r.text)
        app_id = r.json()["application"]["id"]

        when = (date.today() + timedelta(days=3)).isoformat() + "T09:30"
        for st, note in (("reviewing", None), ("interview", when)):
            r = self.c.patch(f"/api/applications/{app_id}/status", json={"status": st, "note": note}, headers=h_emp)
            self.assertEqual(r.status_code, 200, r.text)
        ap = next(a for a in self._boot()["applications"] if a["id"] == app_id)
        self.assertEqual(ap["interview_at"], when)

        r = self.c.patch(f"/api/applications/{app_id}/status",
                         json={"status": "rejected", "note": "Chưa phù hợp ca làm việc"}, headers=h_emp)
        self.assertEqual(r.status_code, 200, r.text)
        ap = next(a for a in self._boot()["applications"] if a["id"] == app_id)
        self.assertEqual((ap["status_reason"], ap["interview_at"]), ("Chưa phù hợp ca làm việc", ""))

    def test_cv_paths_normalized_and_interview_location_reschedule(self):
        """CV gửi kèm đường dẫn kiểu Windows -> DB & API trả "/uploads/..." (mở được qua StaticFiles);
        NTD hẹn phỏng vấn kèm địa điểm/link rồi đổi lịch -> bootstrap trả lịch MỚI NHẤT."""
        h_emp, _ = self._login("employer1@gmail.com")
        h_st, st_user = self._login("student2@gmail.com")
        boot = self._boot()
        sp = next(s for s in boot["student_profiles"] if s["user_id"] == st_user["id"])
        my_job_ids = {j["id"] for j in self.c.get("/jobs/employer/my-jobs", headers=h_emp).json() if j["status"] == "approved"}
        applied = {a["job_id"] for a in boot["applications"] if a["student_id"] == sp["id"]}
        job_id = next(iter(sorted(my_job_ids - applied)))

        r = self.c.post("/api/applications/json", json={"student_id": sp["id"], "job_id": job_id,
                                                        "cv_url": "C:\\HourGlass\\backend\\uploads\\sample_cv_lananh.pdf"},
                        headers=h_st)
        self.assertEqual(r.status_code, 201, r.text)
        app = r.json()["application"]
        self.assertEqual(app["cv_url"], "/uploads/sample_cv_lananh.pdf")
        self.assertEqual(self.c.get(app["cv_url"]).status_code, 200, "CV phải tải được qua /uploads")
        boot_cv = next(c for c in self._boot()["cvs"] if c["id"] == app["cv_id"])
        self.assertEqual(boot_cv["file_url"], "/uploads/sample_cv_lananh.pdf")

        first = (date.today() + timedelta(days=4)).isoformat() + "T14:00"
        second = (date.today() + timedelta(days=5)).isoformat() + "T08:30"
        for note in (f"{first} | Tầng 3, 12 Cầu Giấy", f"{second} | https://meet.google.com/abc-defg-hij"):
            r = self.c.patch(f"/api/applications/{app['id']}/status", json={"status": "interview", "note": note}, headers=h_emp)
            self.assertEqual(r.status_code, 200, r.text)
        ap = next(a for a in self._boot()["applications"] if a["id"] == app["id"])
        self.assertEqual((ap["interview_at"], ap["interview_location"]), (second, "https://meet.google.com/abc-defg-hij"))
        self.assertEqual(ap["interview_end_at"], "")

        # Khung giờ "09:30 - 10:30": lưu & trả về đủ giờ bắt đầu + kết thúc (giờ địa phương, không lệch múi giờ)
        day = (date.today() + timedelta(days=6)).isoformat()
        r = self.c.patch(f"/api/applications/{app['id']}/status",
                         json={"status": "interview", "note": f"{day}T09:30-10:30 | Phòng họp tầng 2"}, headers=h_emp)
        self.assertEqual(r.status_code, 200, r.text)
        ap = next(a for a in self._boot()["applications"] if a["id"] == app["id"])
        self.assertEqual((ap["interview_at"], ap["interview_end_at"], ap["interview_location"]),
                         (f"{day}T09:30", f"{day}T10:30", "Phòng họp tầng 2"))
        # Mốc NTD xử lý hồ sơ (reviewed_at) là giờ địa phương – không bị lùi 7 tiếng
        from datetime import datetime as _dt
        reviewed = _dt.strptime(ap["reviewed_at"], "%Y-%m-%d %H:%M:%S")
        self.assertLess(abs((_dt.now() - reviewed).total_seconds()), 120)
        self.assertEqual(ap["cv_url"], "/uploads/sample_cv_lananh.pdf")

        # Không tải CV vào hồ sơ sinh viên khác
        other = next(s for s in boot["student_profiles"] if s["user_id"] != st_user["id"])
        r = self.c.post("/api/cvs", data={"student_id": str(other["id"]), "file_name": "sample_cv_tai.pdf"}, headers=h_st)
        self.assertEqual(r.status_code, 403, r.text)

    def test_profile_image_urls_normalized(self):
        """Ảnh đại diện lưu/đọc dạng tương đối "/uploads/avatars/..." (Frontend ghép API_BASE_URL) dù client gửi
        URL tuyệt đối của backend cục bộ hoặc đường dẫn kiểu Windows."""
        h_st, st_user = self._login("student3@gmail.com")
        sp = next(s for s in self._boot()["student_profiles"] if s["user_id"] == st_user["id"])
        for sent in ("http://127.0.0.1:8000/uploads/avatars/abc.png", "uploads\\avatars\\abc.png"):
            r = self.c.put(f"/api/students/{sp['id']}", json={"avatar_url": sent}, headers=h_st)
            self.assertEqual(r.status_code, 200, r.text)
            boot_sp = next(s for s in self._boot()["student_profiles"] if s["id"] == sp["id"])
            self.assertEqual(boot_sp["avatar_url"], "/uploads/avatars/abc.png", sent)
        self.c.put(f"/api/students/{sp['id']}", json={"avatar_url": ""}, headers=h_st)

    def test_admin_deletes_invalid_review_and_reports_are_private(self):
        """Admin xóa đánh giá không hợp lệ -> điểm uy tín tự tính lại; SV/khách không xóa được.
        Khiếu nại trong /api/bootstrap: Admin thấy tất cả, người gửi chỉ thấy của mình, khách không thấy."""
        boot = self._boot()
        review = boot["reviews"][0]
        target = review["target_id"]
        before = self.c.get(f"/api/users/{target}/reputation").json()["total_reviews"]
        h_st, st_user = self._login("student1@gmail.com")
        self.assertEqual(self.c.delete(f"/api/admin/reviews/{review['id']}").status_code, 401)
        self.assertEqual(self.c.delete(f"/api/admin/reviews/{review['id']}", headers=h_st).status_code, 403)
        r = self.c.delete(f"/api/admin/reviews/{review['id']}", headers=self._admin_h)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.c.get(f"/api/users/{target}/reputation").json()["total_reviews"], before - 1)
        self.assertNotIn(review["id"], [x["id"] for x in self._boot()["reviews"]])
        self.assertEqual(self.c.delete(f"/api/admin/reviews/{review['id']}", headers=self._admin_h).status_code, 404)

        all_reports = self._boot()["reports"]
        self.assertTrue(all_reports, "dữ liệu mẫu phải có khiếu nại")
        self.assertEqual(self._boot(public=True)["reports"], [])
        mine = self.c.get("/api/bootstrap", headers=h_st).json()["reports"]
        self.assertTrue(all(x["reporter_id"] == st_user["id"] for x in mine))

    def test_anonymous_and_wrong_role_are_blocked(self):
        """Mặc định STRICT_AUTH: không token -> 401 ở API ghi/quản trị; sai vai trò -> 403;
        trang công khai vẫn xem được khi chưa đăng nhập."""
        anon_calls = [
            ("patch", "/api/admin/jobs/1/review", {"status": "approved"}),
            ("get", "/api/admin/statistics", None),
            ("post", "/api/jobs", self._job_payload("Tin ẩn danh không token")),
            ("patch", "/api/recruiters/1/verify", {"verified": True}),
            ("post", "/api/categories", {"name": f"Danh mục ẩn danh {uuid4().hex[:4]}"}),
        ]
        for method, url, body in anon_calls:
            with self.subTest(url=url):
                r = getattr(self.c, method)(url, **({"json": body} if body is not None else {}))
                self.assertEqual(r.status_code, 401, r.text)
        h_st, _ = self._login("student1@gmail.com")
        self.assertEqual(self.c.get("/api/admin/statistics", headers=h_st).status_code, 403)
        self.assertEqual(self.c.post("/api/jobs", json=self._job_payload("Sinh viên đăng tin"), headers=h_st).status_code, 403)
        # Không nộp đơn / tạo khung giờ rảnh / đổi trạng thái đơn thay người khác
        boot = self._boot()
        st1 = next(u for u in boot["users"] if u["email"] == "student1@gmail.com")
        other_sp = next(s for s in boot["student_profiles"] if s["user_id"] != st1["id"])
        r = self.c.post("/api/applications/json", json={"student_id": other_sp["id"], "job_id": 1,
                                                        "cv_url": "/uploads/x.pdf"}, headers=h_st)
        self.assertEqual(r.status_code, 403, r.text)
        r = self.c.post("/api/availabilities", json={"student_id": other_sp["id"], "day_of_week": 1,
                                                    "start_time": "08:00:00", "end_time": "10:00:00"}, headers=h_st)
        self.assertEqual(r.status_code, 403, r.text)
        if boot["applications"]:
            r = self.c.patch(f"/api/applications/{boot['applications'][0]['id']}/status", json={"status": "reviewing"})
            self.assertEqual(r.status_code, 401, r.text)
        for url in ("/api/jobs", "/api/jobs/1", "/api/categories", "/api/locations", "/api/bootstrap"):
            with self.subTest(public=url):
                self.assertEqual(self.c.get(url).status_code, 200)


if __name__ == "__main__":
    unittest.main()
