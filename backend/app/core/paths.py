"""Đường dẫn lưu trữ tập trung của Backend HourGlass.

Mọi dữ liệu runtime (database SQLite, file upload, trang static) đều được neo
tuyệt đối vào thư mục ``backend/``, KHÔNG phụ thuộc thư mục hiện hành (CWD)
khi chạy ``uvicorn``. Nhờ vậy dù khởi động từ thư mục gốc dự án hay từ
``backend/`` thì ứng dụng vẫn dùng đúng một bộ dữ liệu duy nhất:

    backend/hourglass.db
    backend/uploads/          (CV: /uploads/cv_*.pdf)
    backend/uploads/jobs/     (ảnh tin tuyển dụng: /uploads/jobs/*.jpg)
    backend/uploads/avatars/  (ảnh đại diện / logo: /uploads/avatars/<uuid>.png)
    backend/static/
"""

from pathlib import Path

BACKEND_DIR: Path = Path(__file__).resolve().parent.parent.parent
DB_PATH: Path = BACKEND_DIR / "hourglass.db"
UPLOAD_DIR: Path = BACKEND_DIR / "uploads"
JOB_UPLOAD_DIR: Path = UPLOAD_DIR / "jobs"
AVATAR_UPLOAD_DIR: Path = UPLOAD_DIR / "avatars"
STATIC_DIR: Path = BACKEND_DIR / "static"
ENV_FILE: Path = BACKEND_DIR / ".env"


def ensure_storage_dirs() -> None:
    """Tạo sẵn các thư mục lưu trữ bên trong backend/ nếu chưa có."""
    for folder in (UPLOAD_DIR, JOB_UPLOAD_DIR, AVATAR_UPLOAD_DIR, STATIC_DIR):
        folder.mkdir(parents=True, exist_ok=True)


def normalize_sqlite_url(url: str) -> str:
    """Chuyển ``sqlite:///./hourglass.db`` (đường dẫn tương đối) thành đường dẫn
    tuyệt đối bên trong backend/. URL MySQL, SQLite tuyệt đối hoặc :memory:
    được giữ nguyên.
    """
    prefix = "sqlite:///"
    if not url or not url.startswith(prefix):
        return url
    raw_path = url[len(prefix):]
    if not raw_path or raw_path.startswith(":memory:") or raw_path.startswith("file:"):
        return url
    # sqlite:////abs/path (Unix) hoặc sqlite:///C:/path (Windows) => đã tuyệt đối
    if raw_path.startswith("/") or (len(raw_path) > 1 and raw_path[1] == ":"):
        return url
    return f"{prefix}{(BACKEND_DIR / raw_path).resolve().as_posix()}"


UPLOAD_URL_PREFIX = "/uploads/"
_TUNNEL_SUFFIXES = (".trycloudflare.com", ".ngrok-free.app", ".ngrok-free.dev", ".ngrok.app", ".ngrok.io")


def normalize_upload_url(url: str | None) -> str | None:
    r"""Chuẩn hóa đường dẫn file upload để lưu DB / trả về Frontend.

    - Luôn dùng dấu ``/`` (đổi ``\`` của Windows), bỏ ``//`` thừa.
    - File nằm trong ``backend/uploads`` -> dạng tương đối ``/uploads/...`` (khớp StaticFiles mount
      ``/uploads`` trong main.py, không phụ thuộc host/port; Frontend tự ghép với API_BASE_URL).
      Áp dụng cho: ``uploads\cv.pdf``, ``C:\...\backend\uploads\cv.pdf``,
      ``http://127.0.0.1:8000/uploads/cv.pdf``, tên file trần ``cv.pdf``.
    - URL ngoài (https://drive.google.com/...) được giữ nguyên.
    """
    if url is None:
        return None
    u = str(url).strip().replace("\\", "/")
    if not u:
        return None
    lower = u.lower()
    if lower.startswith(("http://", "https://")):
        idx = lower.find(UPLOAD_URL_PREFIX, lower.find("//") + 2)
        host = lower.split("/")[2] if lower.count("/") >= 2 else ""
        hostname = host.split(":")[0]
        # Backend chạy local hoặc qua tunnel (link Cloudflare/ngrok đổi mỗi lần chạy) -> bỏ host, lưu "/uploads/..."
        local = hostname in ("127.0.0.1", "localhost", "0.0.0.0", "[::1]") or hostname.endswith(_TUNNEL_SUFFIXES)
        return u[idx:] if (idx != -1 and local) else u
    idx = lower.find(UPLOAD_URL_PREFIX)
    if idx != -1:
        u = u[idx:]
    elif lower.startswith("uploads/"):
        u = "/" + u
    elif "/" not in u.lstrip("/"):
        u = UPLOAD_URL_PREFIX + u.lstrip("/")
    while "//" in u:
        u = u.replace("//", "/")
    return u
