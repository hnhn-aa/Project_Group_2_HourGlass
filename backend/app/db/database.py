import os
from collections.abc import Generator
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.core.paths import BACKEND_DIR, DB_PATH, ENV_FILE, normalize_sqlite_url

# Giữ tên BASE_DIR để tương thích ngược với các module cũ (trỏ tới thư mục backend/)
BASE_DIR = BACKEND_DIR
load_dotenv(ENV_FILE)

# Mặc định & mọi URL SQLite tương đối (vd: sqlite:///./hourglass.db) đều được neo
# vào backend/hourglass.db -> không còn sinh thêm file DB ở thư mục gốc dự án
# khi chạy uvicorn từ một thư mục khác.
SQLITE_FALLBACK_URL = f"sqlite:///{DB_PATH.as_posix()}"
DEFAULT_DATABASE_URL = os.environ.get("DATABASE_URL") or SQLITE_FALLBACK_URL
DATABASE_URL = normalize_sqlite_url(DEFAULT_DATABASE_URL)

_engine_kwargs: dict = {}
if DATABASE_URL.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    _engine_kwargs["pool_pre_ping"] = True
    _engine_kwargs["pool_recycle"] = 3600

Base = declarative_base()
engine = create_engine(DATABASE_URL, **_engine_kwargs)
SessionLocal = sessionmaker(
    autoflush=False,
    bind=engine,
    autocommit=False,
    expire_on_commit=False,
)


def init_db() -> None:
    """Tạo tự động tất cả các bảng trong database và bổ sung cột mới nếu chưa tồn tại."""
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    try:
        inspector = inspect(engine)
        if "jobs" in inspector.get_table_names():
            cols = {c["name"] for c in inspector.get_columns("jobs")}
            if "image_url" not in cols:
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE jobs ADD COLUMN image_url VARCHAR(500) NULL"))
    except Exception:
        pass
    try:
        inspector = inspect(engine)
        if "student_profiles" in inspector.get_table_names():
            cols = {c["name"] for c in inspector.get_columns("student_profiles")}
            if "skills" not in cols:
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE student_profiles ADD COLUMN skills TEXT NULL"))
    except Exception:
        pass
    normalize_job_enum_values()
    normalize_stored_upload_urls()


def normalize_stored_upload_urls() -> None:
    r"""Chuẩn hóa đường dẫn file đã lưu (CV, ảnh tin, avatar, logo) về dạng "/uploads/..." với dấu "/".

    Dữ liệu tạo trên Windows / nhập tay có thể là "uploads\cv.pdf" hoặc "C:\...\uploads\cv.pdf"
    -> trình duyệt gọi sai URL (404). Chỉ UPDATE giá trị, không đổi cấu trúc bảng.
    """
    from app.core.paths import normalize_upload_url

    targets = (
        ("cvs", "file_url"),
        ("jobs", "image_url"),
        ("student_profiles", "avatar_url"),
        ("employer_profiles", "logo_url"),
    )
    try:
        tables = set(inspect(engine).get_table_names())
        with engine.begin() as conn:
            for table, col in targets:
                if table not in tables:
                    continue
                rows = conn.execute(
                    text(f"SELECT id, {col} FROM {table} WHERE {col} IS NOT NULL AND {col} <> ''")
                ).fetchall()
                for row_id, value in rows:
                    fixed = normalize_upload_url(value)
                    if fixed and fixed != value:
                        conn.execute(text(f"UPDATE {table} SET {col} = :v WHERE id = :id"), {"v": fixed, "id": row_id})
    except Exception:
        pass


def normalize_job_enum_values() -> None:
    """Chuẩn hóa dữ liệu cũ của bảng jobs về đúng giá trị enum chữ thường hệ thống đang dùng.

    VD: 'PENDING' -> 'pending', 'PART_TIME' -> 'part-time'. Chỉ UPDATE dữ liệu (không đổi cấu trúc,
    không xóa bản ghi). Dữ liệu lệch chữ hoa/thường làm bộ lọc status=pending (so khớp phân biệt
    hoa/thường trên SQLite) bỏ sót tin chờ duyệt.
    """
    from app.models.job import JobStatusEnum, JobTypeEnum

    columns = {"status": JobStatusEnum, "job_type": JobTypeEnum}
    try:
        if "jobs" not in inspect(engine).get_table_names():
            return
        with engine.begin() as conn:
            for col, enum_cls in columns.items():
                for member in enum_cls:
                    conn.execute(
                        text(
                            f"UPDATE jobs SET {col} = :value "
                            f"WHERE {col} <> :value AND LOWER({col}) IN (:value_lc, :name_lc)"
                        ),
                        {
                            "value": member.value,
                            "value_lc": member.value.lower(),
                            "name_lc": member.name.lower(),
                        },
                    )
    except Exception:
        pass


def get_db() -> Generator[Session, None, None]:
    """Dependency cung cấp SQLAlchemy Session cho mỗi request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
