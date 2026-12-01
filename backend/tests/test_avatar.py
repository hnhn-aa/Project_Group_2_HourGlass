"""
Kiểm thử đổi ảnh đại diện: POST /api/users/me/avatar
- Sinh viên -> student_profiles.avatar_url · Nhà tuyển dụng -> employer_profiles.logo_url
- File lưu tại backend/uploads/avatars/<uuid>.<ext>, đọc lại được qua /uploads, ảnh cũ bị xóa khi đổi ảnh mới
- Chặn: chưa đăng nhập, sai định dạng, đổi đuôi giả mạo, vượt 2MB, tài khoản Admin
Dùng SQLite tạm + dữ liệu seed (mật khẩu 123456).
Chạy:  cd backend && python -m pytest tests/test_avatar.py -v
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
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TMP.name) / 'avatar.db'}"

from fastapi.testclient import TestClient  # noqa: E402

from app.core.paths import AVATAR_UPLOAD_DIR  # noqa: E402
from app.main import app  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 64


class AvatarUpload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._ctx = TestClient(app)
        cls.c = cls._ctx.__enter__()  # chạy lifespan -> tạo bảng + seed
        cls.created = []
        from app.db.database import SessionLocal
        from app.models.profile import EmployerProfile, StudentProfile

        db = SessionLocal()
        try:
            # Ghi nhớ giá trị gốc để trả lại sau khi test (DB có thể dùng chung với test khác trong cùng phiên pytest)
            cls._orig_student = {p.id: p.avatar_url for p in db.query(StudentProfile).all()}
            cls._orig_employer = {p.id: p.logo_url for p in db.query(EmployerProfile).all()}
        finally:
            db.close()

    @classmethod
    def tearDownClass(cls):
        from app.db.database import SessionLocal, engine
        from app.models.profile import EmployerProfile, StudentProfile

        db = SessionLocal()
        try:
            for p in db.query(StudentProfile).all():
                if p.id in cls._orig_student:
                    p.avatar_url = cls._orig_student[p.id]
            for p in db.query(EmployerProfile).all():
                if p.id in cls._orig_employer:
                    p.logo_url = cls._orig_employer[p.id]
            db.commit()
        finally:
            db.close()
        for name in cls.created:
            (AVATAR_UPLOAD_DIR / name).unlink(missing_ok=True)
        cls._ctx.__exit__(None, None, None)
        engine.dispose()

    def _login(self, email):
        r = self.c.post("/api/auth/login", json={"email": email, "password": "123456"})
        self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        return {"Authorization": "Bearer " + d["access_token"]}, d["user"]

    def _upload(self, headers, filename, content, mime="image/png"):
        return self.c.post("/api/users/me/avatar", files={"file": (filename, content, mime)}, headers=headers)

    def _remember(self, url):
        self.created.append(url.rsplit("/", 1)[-1])

    def _profile(self, table, user_id):
        boot = self.c.get("/api/bootstrap").json()
        return next(p for p in boot[table] if p["user_id"] == user_id)

    def test_student_upload_saves_file_and_db_and_replaces_old(self):
        headers, user = self._login("student1@gmail.com")
        r = self._upload(headers, "me.png", PNG)
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["field"], "avatar_url")
        url = body["avatar_url"]
        self._remember(url)
        self.assertRegex(url, r"^/uploads/avatars/[0-9a-f]{32}\.png$")
        self.assertTrue(body["url"].endswith(url))
        first_file = AVATAR_UPLOAD_DIR / url.rsplit("/", 1)[-1]
        self.assertTrue(first_file.is_file())
        self.assertEqual(self.c.get(url).content, PNG)                     # phục vụ qua StaticFiles /uploads
        self.assertEqual(self._profile("student_profiles", user["id"])["avatar_url"], url)

        r2 = self._upload(headers, "new.jpeg", JPG, "image/jpeg")            # đổi ảnh lần 2
        self.assertEqual(r2.status_code, 200, r2.text)
        url2 = r2.json()["avatar_url"]
        self._remember(url2)
        self.assertRegex(url2, r"^/uploads/avatars/[0-9a-f]{32}\.jpg$")
        self.assertNotEqual(url, url2)
        self.assertFalse(first_file.exists(), "ảnh cũ phải được xóa khi đổi ảnh mới")
        self.assertEqual(self._profile("student_profiles", user["id"])["avatar_url"], url2)

    def test_employer_upload_updates_logo(self):
        headers, user = self._login("employer1@gmail.com")
        r = self._upload(headers, "logo.webp", WEBP, "image/webp")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["field"], "logo_url")
        url = r.json()["avatar_url"]
        self._remember(url)
        self.assertEqual(self._profile("employer_profiles", user["id"])["logo_url"], url)

    def test_rejects_invalid_uploads(self):
        headers, user = self._login("student2@gmail.com")
        before = self._profile("student_profiles", user["id"])["avatar_url"]
        cases = [
            ("anim.gif", b"GIF89a" + b"\x00" * 32, "image/gif"),               # sai định dạng
            ("fake.png", b"<?php echo 1; ?>", "image/png"),                    # đổi đuôi giả mạo
            ("png-as.jpg", PNG, "image/jpeg"),                                  # đuôi .jpg nhưng nội dung PNG
            ("empty.png", b"", "image/png"),                                    # tệp rỗng
            ("big.png", PNG + b"\x00" * (2 * 1024 * 1024), "image/png"),        # > 2MB
        ]
        for name, content, mime in cases:
            with self.subTest(file=name):
                r = self._upload(headers, name, content, mime)
                self.assertEqual(r.status_code, 400, r.text)
        self.assertEqual(self._profile("student_profiles", user["id"])["avatar_url"], before)

    def test_requires_login_and_non_admin(self):
        r = self._upload({}, "me.png", PNG)
        self.assertIn(r.status_code, (401, 403), r.text)
        headers, _ = self._login("admin@gmail.com")
        r = self._upload(headers, "me.png", PNG)
        self.assertEqual(r.status_code, 400, r.text)


if __name__ == "__main__":
    unittest.main()
