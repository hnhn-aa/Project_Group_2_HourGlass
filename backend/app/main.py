import re
import logging
import os
from starlette.middleware import Middleware
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

# 1. Import Database Engine & Base
from app.db.database import Base, SessionLocal, engine, get_db, init_db

# 2. Import TẤT CẢ các Models (17 bảng đầy đủ)
import app.models as models  # noqa: F401

# 3. Import Routers
from app.routers import (
    ai_chat_router,
    applications_router,
    jobs_router,
    reports_router,
    reviews_router,
    schedules_router,
    users_router,
)

# Luôn dùng duy nhất backend/static và backend/uploads (đường dẫn tuyệt đối,
# không phụ thuộc thư mục chạy lệnh uvicorn) – xem app/core/paths.py
from app.core.paths import JOB_UPLOAD_DIR, STATIC_DIR, UPLOAD_DIR, ensure_storage_dirs, normalize_upload_url  # noqa: E402
from app.core.skills import load_skills  # noqa: E402
from app.dependencies.middleware import get_tolerant_user  # noqa: E402
from app.services.job_services import visible_job_ids_for  # noqa: E402
from app.services.schedule_services import parse_schedule_note  # noqa: E402

ensure_storage_dirs()

_DEFAULT_INDEX_HTML = STATIC_DIR / "index.html"
if not _DEFAULT_INDEX_HTML.exists():
    _DEFAULT_INDEX_HTML.write_text(
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Hourglass API</title></head>"
        "<body><h1>Hourglass API Portal</h1><p>Swagger UI: <a href='/docs'>/docs</a></p></body></html>",
        encoding="utf-8",
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Khởi tạo các bảng dữ liệu và tự động nạp seed data nếu database đang trống."""
    init_db()
    db = SessionLocal()
    try:
        if db.query(models.User).count() == 0:
            from seed_data import seed_database

            seed_database(db)
    except Exception:
        pass
    finally:
        db.close()
    yield


app = FastAPI(
    title="HourGlass API",
    description="Hệ thống Cổng việc làm thêm cho sinh viên — Tuyển dụng, Ứng tuyển, Đánh giá uy tín, Lịch làm việc & Quản trị",
    version="2.0.0",
    lifespan=lifespan,
)

# ── CORS: cho phép Frontend (Live Server / Vercel / tunnel) gọi API từ trình duyệt ──
# MẶC ĐỊNH (không cần cấu hình gì) đã chấp nhận:
#   - http(s)://localhost | 127.0.0.1 | [::1] | 0.0.0.0  ở MỌI cổng (Live Server :5500, Vite :5173, :3000, :8080…)
#   - IP mạng LAN (10.x, 192.168.x, 172.16–31.x) – thử trên điện thoại cùng Wi-Fi
#   - https://*.vercel.app            (bản Production & mọi bản Preview của Vercel)
#   - https://*.trycloudflare.com     (Cloudflare Quick Tunnel) · https://*.ngrok-free.app / *.ngrok.app / *.ngrok.io
#   - "null" (trang mở trực tiếp bằng file://)
# allow_credentials=True: dùng được cả cookie/credentials nếu sau này cần (Frontend hiện gửi Bearer token).
# Mở rộng thêm trong backend/.env (KHÔNG thay thế danh sách mặc định):
#   CORS_ORIGINS=https://hourglass.example.com,https://admin.example.com
#   CORS_ORIGIN_REGEX=https://.*\.mydomain\.com
#   CORS_ORIGINS=*   -> mở cho MỌI origin (chỉ dùng khi thử nghiệm; khi đó tắt allow_credentials theo chuẩn CORS)
_DEFAULT_ORIGIN_REGEXES = [
    r"https?://(localhost|127\.0\.0\.1|\[::1\]|0\.0\.0\.0)(:\d+)?",
    r"https?://(10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(:\d+)?",
    r"https://([a-z0-9-]+\.)*vercel\.app",
    r"https://([a-z0-9-]+\.)*trycloudflare\.com",
    r"https://([a-z0-9-]+\.)*(ngrok-free\.app|ngrok-free\.dev|ngrok\.app|ngrok\.io)",
]
_env_origins = [o.strip().rstrip("/") for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]
_allow_any_origin = "*" in _env_origins
_custom_regex = os.environ.get("CORS_ORIGIN_REGEX", "").strip()
_cors_regex = "|".join(f"(?:{r})" for r in _DEFAULT_ORIGIN_REGEXES + ([_custom_regex] if _custom_regex else []))
CORS_ALLOWED_ORIGINS = ["*"] if _allow_any_origin else (["null"] + [o for o in _env_origins if o != "null"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_origin_regex=_cors_regex,              # Starlette so khớp TOÀN BỘ chuỗi origin (re.fullmatch)
    allow_credentials=not _allow_any_origin,     # "*" + credentials bị trình duyệt từ chối theo chuẩn CORS
    allow_methods=["*"],
    allow_headers=["*"],                         # gồm Authorization, Content-Type, ngrok-skip-browser-warning…
    expose_headers=["Content-Disposition"],      # cho phép đọc tên file khi tải CV
    max_age=600,                                 # trình duyệt nhớ kết quả preflight 10 phút -> ít request OPTIONS
)

# ── Rate limiter (tùy chọn nếu cài đặt slowapi) ──────────
try:
    from slowapi import Limiter
    from slowapi.middleware import SlowAPIMiddleware
    from slowapi.util import get_remote_address

    limiter = Limiter(key_func=get_remote_address)
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)
except ImportError:
    pass


# ═══════════════════════ BỘ XỬ LÝ LỖI TẬP TRUNG (VIỆT HÓA 100%) ═══════════════════════
_EN_TO_VI_ERRORS = {
    "Not authenticated": "Bạn chưa đăng nhập hoặc thiếu thông tin xác thực (Bearer Token).",
    "Could not validate credentials": "Thông tin xác thực không hợp lệ hoặc đã hết hạn.",
    "Not Found": "Không tìm thấy đường dẫn hoặc tài nguyên yêu cầu.",
    "Method Not Allowed": "Phương thức HTTP không được phép cho đường dẫn này.",
    "Internal Server Error": "Lỗi máy chủ nội bộ, vui lòng thử lại sau.",
}


def _translate_validation_msg(msg: str) -> str:
    if msg.startswith("Value error, "):
        return msg.replace("Value error, ", "", 1)
    if "Field required" in msg:
        return "Trường thông tin bắt buộc không được để trống"
    if "Input should be a valid integer" in msg:
        return "Giá trị phải là một số nguyên hợp lệ"
    if "Input should be a valid number" in msg:
        return "Giá trị phải là một số hợp lệ"
    if "Input should be greater than 0" in msg:
        return "Giá trị phải lớn hơn 0"
    if "Input should be greater than or equal to" in msg:
        return "Giá trị nhỏ hơn mức tối thiểu cho phép"
    if "String should have at least" in msg:
        return "Chuỗi ký tự quá ngắn so với quy định"
    if "String should have at most" in msg:
        return "Chuỗi ký tự vượt quá độ dài tối đa cho phép"
    if "Input should be" in msg and "enum" in msg.lower():
        return "Giá trị lựa chọn không nằm trong danh mục hợp lệ"
    return msg


@app.exception_handler(StarletteHTTPException)
@app.exception_handler(HTTPException)
async def custom_http_exception_handler(
    _request: Request, exc: HTTPException
):
    """Chuẩn hóa mọi lỗi HTTPException về cấu trúc JSON thống nhất kèm tiếng Việt rõ ràng."""
    raw_detail = str(exc.detail) if exc.detail else "Yêu cầu không hợp lệ."
    vi_detail = _EN_TO_VI_ERRORS.get(raw_detail, raw_detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "status_code": exc.status_code,
            "detail": vi_detail,
            "message": vi_detail,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
):
    """Chuẩn hóa lỗi kiểm tra dữ liệu đầu vào (Pydantic) sang tiếng Việt."""
    messages = []
    for err in exc.errors():
        field = " -> ".join(
            [str(loc) for loc in err.get("loc", []) if loc != "body"]
        )
        raw_msg = err.get("msg", "Dữ liệu không hợp lệ")
        vi_msg = _translate_validation_msg(raw_msg)
        if field:
            messages.append(f"{field}: {vi_msg}")
        else:
            messages.append(vi_msg)
    error_detail = (
        "; ".join(messages) if messages else "Dữ liệu gửi lên không hợp lệ."
    )

    # Lỗi kiểm tra dữ liệu (Pydantic) luôn là 422 ở MỌI nhóm route (/api/..., /users/..., /jobs/...)
    # – trước đây route ngoài /api/ trả 400 làm Frontend & test không phân biệt được với lỗi nghiệp vụ.
    status_code = 422
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "status_code": status_code,
            "detail": error_detail,
            "message": error_detail,
            "errors": messages,
        },
    )


@app.exception_handler(IntegrityError)
async def sqlalchemy_integrity_error_handler(
    _request: Request, exc: IntegrityError
):
    """Bắt lỗi ràng buộc dữ liệu từ DB để trả về mã lỗi HTTP 409 chuẩn thay vì 500."""
    msg = "Dữ liệu bị trùng lặp hoặc vi phạm ràng buộc khóa ngoại trong cơ sở dữ liệu."
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "success": False,
            "status_code": status.HTTP_409_CONFLICT,
            "detail": msg,
            "message": msg,
            "error": str(exc.orig) if exc.orig else str(exc),
        },
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_general_error_handler(
    _request: Request, exc: SQLAlchemyError
):
    """Bắt mọi lỗi truy vấn SQLAlchemy để không bao giờ crash lỗi 500."""
    msg = "Không thể thực hiện thao tác cơ sở dữ liệu, vui lòng kiểm tra lại dữ liệu gửi lên."
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "success": False,
            "status_code": status.HTTP_400_BAD_REQUEST,
            "detail": msg,
            "message": msg,
            "error": str(exc),
        },
    )


@app.exception_handler(Exception)
async def global_unhandled_exception_handler(
    _request: Request, exc: Exception
):
    """Bộ chắn lỗi toàn cục đảm bảo API luôn trả về JSON tiếng Việt an toàn."""
    msg = "Hệ thống gặp sự cố ngoài ý muốn khi xử lý yêu cầu. Vui lòng thử lại sau."
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "detail": msg,
            "message": msg,
            "error": str(exc),
        },
    )


class _CatchUnhandledInsideCORS:
    """Lỗi chưa bắt (500) vốn được xử lý ở middleware NGOÀI CÙNG của Starlette -> phản hồi thiếu header CORS,
    trình duyệt (Frontend trên Vercel / tunnel) chỉ báo "CORS error" và che mất lỗi thật.
    Middleware này nằm BÊN TRONG CORSMiddleware, đổi lỗi thành JSON 500 nên luôn có header CORS."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def _send(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, receive, _send)
        except Exception as exc:  # noqa: BLE001
            if started:
                raise
            logging.getLogger("hourglass").exception("Lỗi chưa xử lý: %s %s", scope.get("method"), scope.get("path"))
            response = await global_unhandled_exception_handler(Request(scope), exc)
            await response(scope, receive, send)


# user_middleware[0] là lớp ngoài cùng -> thêm vào CUỐI để nằm trong CORSMiddleware
app.user_middleware.append(Middleware(_CatchUnhandledInsideCORS))


# ── Phục vụ giao diện kiểm thử tĩnh và các file CV đã upload ──
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

# ── Gắn toàn bộ Routers nghiệp vụ ─────────────────────────
app.include_router(users_router)
app.include_router(jobs_router)
app.include_router(applications_router)
app.include_router(reviews_router)
app.include_router(reports_router)
app.include_router(schedules_router)
app.include_router(ai_chat_router)


def _fmt_dt(val) -> str | None:
    if val is None:
        return None
    if hasattr(val, "strftime"):
        return val.strftime("%Y-%m-%d %H:%M:%S")
    return str(val)


def _fmt_date(val) -> str | None:
    if val is None:
        return None
    if hasattr(val, "strftime"):
        return val.strftime("%Y-%m-%d")
    return str(val)


def _fmt_time(val) -> str | None:
    if val is None:
        return None
    if hasattr(val, "strftime"):
        return val.strftime("%H:%M:%S")
    return str(val)


# Ghi chú log trạng thái "interview" do NTD gửi (giờ địa phương, không kèm múi giờ):
#   "YYYY-MM-DDTHH:MM"                          – giờ bắt đầu
#   "YYYY-MM-DDTHH:MM-HH:MM"                    – kèm giờ kết thúc (khung giờ)
#   "... | <địa điểm / link họp>"               – kèm địa điểm
# Parser dùng chung với kiểm tra trùng lịch ca làm việc (app/services/interview_utils.py)
from app.services.interview_utils import parse_interview_note  # noqa: E402
_AUTO_NOTE_PREFIXES = ("Cập nhật trạng thái",)   # ghi chú tự sinh của Frontend, không phải lý do


def _status_extras(ap, log) -> dict:
    """interview_at ('YYYY-MM-DDTHH:MM') + interview_location khi đơn ở bước phỏng vấn; status_reason khi bị từ chối."""
    status_name = ap.status.value if hasattr(ap.status, "value") else str(ap.status or "")
    note = (log.note or "").strip() if log is not None else ""
    extras = {"interview_at": "", "interview_end_at": "", "interview_location": "", "status_reason": ""}
    if status_name == "interview" and note:
        iv = parse_interview_note(note)
        if iv:
            extras["interview_at"] = f"{iv['date']}T{iv['start']}"
            if iv["end"]:
                extras["interview_end_at"] = f"{iv['date']}T{iv['end']}"
            extras["interview_location"] = iv["location"]
    elif status_name == "rejected" and note and not note.startswith(_AUTO_NOTE_PREFIXES):
        extras["status_reason"] = note
    return extras


@app.get(
    "/api/bootstrap",
    tags=["System"],
    summary="Đồng bộ toàn bộ dữ liệu hệ thống cho Frontend",
)
def bootstrap_frontend_data(
    db: Session = Depends(get_db),
    viewer: models.User | None = Depends(get_tolerant_user),
):
    """Trả về toàn bộ các bảng dữ liệu đã chuẩn hóa khớp 100% cấu trúc Frontend."""
    users_rows = db.query(models.User).order_by(models.User.id.asc()).all()
    student_rows = (
        db.query(models.StudentProfile)
        .order_by(models.StudentProfile.id.asc())
        .all()
    )
    employer_rows = (
        db.query(models.EmployerProfile)
        .order_by(models.EmployerProfile.id.asc())
        .all()
    )
    admin_rows = (
        db.query(models.AdminProfile)
        .order_by(models.AdminProfile.id.asc())
        .all()
    )
    cat_rows = (
        db.query(models.JobCategory)
        .order_by(models.JobCategory.id.asc())
        .all()
    )
    loc_rows = (
        db.query(models.JobLocation)
        .order_by(models.JobLocation.id.asc())
        .all()
    )
    job_rows = db.query(models.Job).order_by(models.Job.id.asc()).all()
    # Không lộ tin chưa duyệt / bị từ chối / bị khóa cho khách: khách chỉ nhận tin "approved";
    # NTD nhận thêm tin của mình, SV thêm tin đã ứng tuyển/đã lưu, Admin nhận tất cả.
    extra_ids = visible_job_ids_for(db, viewer)
    if extra_ids is not None:
        job_rows = [
            j for j in job_rows
            if j.status == models.JobStatusEnum.APPROVED or j.id in extra_ids
        ]
    save_rows = (
        db.query(models.JobSave).order_by(models.JobSave.id.asc()).all()
    )
    status_rows = (
        db.query(models.ApplicationStatusRef)
        .order_by(models.ApplicationStatusRef.display_order.asc())
        .all()
    )
    cv_rows = db.query(models.CV).order_by(models.CV.id.asc()).all()
    app_rows = (
        db.query(models.Application)
        .order_by(models.Application.id.asc())
        .all()
    )
    log_rows = (
        db.query(models.ApplicationStatusLog)
        .order_by(models.ApplicationStatusLog.id.asc())
        .all()
    )
    avail_rows = (
        db.query(models.Availability)
        .order_by(models.Availability.id.asc())
        .all()
    )
    sched_rows = (
        db.query(models.Schedule).order_by(models.Schedule.id.asc()).all()
    )
    report_rows = (
        db.query(models.Report).order_by(models.Report.id.asc()).all()
    )
    # Khiếu nại chứa lý do & người gửi: chỉ Admin thấy tất cả; người khác chỉ thấy khiếu nại của chính mình
    # (trước đây /api/bootstrap trả toàn bộ khiếu nại cho bất kỳ ai)
    if viewer is None:
        report_rows = []
    elif viewer.role != models.RoleEnum.ADMIN:
        report_rows = [r for r in report_rows if r.reporter_id == viewer.id]
    latest_logs: dict = {}
    for lg in log_rows:   # log_rows sắp xếp theo id tăng dần -> giữ log MỚI NHẤT của từng (đơn, trạng thái)
        latest_logs[(lg.application_id, lg.status_id)] = lg
    review_rows = (
        db.query(models.Review).order_by(models.Review.id.asc()).all()
    )

    return {
        "success": True,
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "password": "123456",
                "full_name": u.full_name,
                "phone": u.phone or "",
                "role": "employer"
                if u.role.value in ("employer", "recruiter")
                else u.role.value,
                "status": u.status.value,
                "created_at": _fmt_dt(u.created_at),
                "updated_at": _fmt_dt(u.updated_at),
            }
            for u in users_rows
        ],
        "student_profiles": [
            {
                "id": s.id,
                "user_id": s.user_id,
                "university": s.university or "",
                "major": s.major or "",
                "bio": s.bio or "",
                "address": s.address or "",
                "date_of_birth": _fmt_date(s.date_of_birth),
                "avatar_url": normalize_upload_url(s.avatar_url) or "",
                "skills": load_skills(s.skills),  # mảng chuỗi; null = chưa từng lưu
                "created_at": _fmt_dt(s.created_at),
                "updated_at": _fmt_dt(s.updated_at),
            }
            for s in student_rows
        ],
        "employer_profiles": [
            {
                "id": e.id,
                "user_id": e.user_id,
                "company_name": e.company_name,
                "representative_name": e.representative_name or "",
                "company_address": e.company_address or "",
                "company_phone": e.company_phone or "",
                "industry": e.industry or "",
                "description": e.description or "",
                "logo_url": normalize_upload_url(e.logo_url) or "",
                "verified": bool(e.verified),
                "created_at": _fmt_dt(e.created_at),
                "updated_at": _fmt_dt(e.updated_at),
            }
            for e in employer_rows
        ],
        "admin_profiles": [
            {
                "id": a.id,
                "user_id": a.user_id,
                "position": a.position or "",
                "created_at": _fmt_dt(a.created_at),
                "updated_at": _fmt_dt(a.updated_at),
            }
            for a in admin_rows
        ],
        "job_categories": [
            {
                "id": c.id,
                "name": c.name,
                "description": c.description or "",
                "created_at": _fmt_dt(c.created_at),
                "updated_at": _fmt_dt(c.updated_at),
            }
            for c in cat_rows
        ],
        "job_locations": [
            {
                "id": loc.id,
                "name": loc.name,
                "type": loc.type.value
                if hasattr(loc.type, "value")
                else str(loc.type),
                "parent_id": loc.parent_id,
                "created_at": _fmt_dt(loc.created_at),
                "updated_at": _fmt_dt(loc.updated_at),
            }
            for loc in loc_rows
        ],
        "jobs": [
            {
                "id": j.id,
                "employer_id": j.recruiter_id or j.employer_id or 1,
                "recruiter_id": j.recruiter_id or 1,
                "category_id": j.category_id,
                "location_id": j.location_id,
                "approved_by": j.approved_by,
                "title": j.title,
                "description": j.description,
                "requirements": j.requirements or "",
                "salary_min": float(j.salary_min)
                if j.salary_min is not None
                else 0,
                "salary_max": float(j.salary_max)
                if j.salary_max is not None
                else 0,
                "job_type": j.job_type.value
                if hasattr(j.job_type, "value")
                else str(j.job_type),
                "work_time": j.work_time or "",
                "quantity": j.quantity or 1,
                "experience_level": j.experience_level or "Không yêu cầu",
                "benefits": j.benefits or "",
                "start_date": _fmt_date(j.start_date),
                "end_date": _fmt_date(j.end_date),
                "image_url": normalize_upload_url(j.image_url) or "",
                "status": j.status.value
                if hasattr(j.status, "value")
                else str(j.status),
                "approved_at": _fmt_dt(j.approved_at),
                "rejected_reason": j.rejected_reason,
                "created_at": _fmt_dt(j.created_at),
                "updated_at": _fmt_dt(j.updated_at),
            }
            for j in job_rows
        ],
        "job_saves": [
            {
                "id": js.id,
                "student_id": js.student_id,
                "job_id": js.job_id,
                "created_at": _fmt_dt(js.created_at),
            }
            for js in save_rows
        ],
        "application_statuses": [
            {
                "id": st.id,
                "name": st.name,
                "description": st.description or "",
                "display_order": st.display_order,
                "created_at": _fmt_dt(st.created_at),
                "updated_at": _fmt_dt(st.updated_at),
            }
            for st in status_rows
        ],
        "cvs": [
            {
                "id": cv.id,
                "student_id": cv.student_id,
                "file_name": cv.file_name,
                "file_url": normalize_upload_url(cv.file_url) or "",
                "file_type": cv.file_type.value
                if hasattr(cv.file_type, "value")
                else str(cv.file_type),
                "is_default": bool(cv.is_default),
                "uploaded_at": _fmt_dt(cv.uploaded_at),
            }
            for cv in cv_rows
        ],
        "applications": [
            {
                "id": ap.id,
                "student_id": ap.student_id,
                "job_id": ap.job_id,
                "cv_id": ap.cv_id,
                # Đường dẫn CV chuẩn "/uploads/..." -> NTD mở được CV kể cả khi bản ghi cvs không còn trong danh sách
                "cv_url": normalize_upload_url(ap.cv.file_url) if ap.cv else "",
                "status_id": ap.status_id,
                # Lịch phỏng vấn / lý do từ chối không có cột riêng: lấy từ ghi chú của log trạng thái
                # hiện tại -> NTD & Sinh viên vẫn thấy sau khi tải lại trang (trước đây mất khi đồng bộ)
                **_status_extras(ap, latest_logs.get((ap.id, ap.status_id))),
                "cover_letter": ap.cover_letter or "",
                "applied_at": _fmt_dt(ap.applied_at),
                "reviewed_at": _fmt_dt(ap.reviewed_at),
                "created_at": _fmt_dt(ap.created_at),
                "updated_at": _fmt_dt(ap.updated_at),
            }
            for ap in app_rows
        ],
        "application_status_logs": [
            {
                "id": lg.id,
                "application_id": lg.application_id,
                "status_id": lg.status_id,
                "note": lg.note or "",
                "changed_by": lg.changed_by,
                "changed_at": _fmt_dt(lg.changed_at),
            }
            for lg in log_rows
        ],
        "availabilities": [
            {
                "id": av.id,
                "student_id": av.student_id,
                "day_of_week": av.day_of_week,
                "start_time": _fmt_time(av.start_time),
                "end_time": _fmt_time(av.end_time),
                "is_available": bool(av.is_available),
                "created_at": _fmt_dt(av.created_at),
                "updated_at": _fmt_dt(av.updated_at),
            }
            for av in avail_rows
        ],
        "schedules": [
            {
                "id": sc.id,
                "student_id": sc.student_id,
                "job_id": sc.job_id,
                "title": sc.title,
                "start_datetime": _fmt_dt(sc.start_datetime),
                "end_datetime": _fmt_dt(sc.end_datetime),
                "note": sc.note or "",
                "created_at": _fmt_dt(sc.created_at),
                "updated_at": _fmt_dt(sc.updated_at),
                # Trạng thái xác nhận ca tách từ tiền tố [STATUS:...] của note
                "shift_status": _sp["shift_status"],          # pending | accepted | rejected
                "clean_note": _sp["clean_note"],
                "decline_reason": _sp["decline_reason"],
                "assigned_by_employer": _sp["has_status"],    # ca do NTD phân công
            }
            for sc in sched_rows
            for _sp in (parse_schedule_note(sc.note),)
        ],
        "reports": [
            {
                "id": rp.id,
                "reporter_id": rp.reporter_id,
                "report_type": rp.report_type.value
                if hasattr(rp.report_type, "value")
                else str(rp.report_type),
                "target_id": rp.target_id,
                "reason": rp.reason,
                "status": rp.status.value
                if hasattr(rp.status, "value")
                else str(rp.status),
                "admin_note": rp.admin_note,
                "created_at": _fmt_dt(rp.created_at),
                "updated_at": _fmt_dt(rp.updated_at),
            }
            for rp in report_rows
        ],
        "reviews": [
            {
                "id": rv.id,
                "reviewer_id": rv.reviewer_id,
                "target_id": rv.target_id,
                "job_id": rv.job_id,
                "rating": rv.rating,
                "comment": rv.comment or "",
                "created_at": _fmt_dt(rv.created_at),
            }
            for rv in review_rows
        ],
    }


# ── Health check & Root ───────────────────────────────────
@app.get("/", tags=["System"])
def root():
    return {
        "success": True,
        "message": "HourGlass Student Job Portal API is running successfully!",
        "docs_url": "/docs",
        "test_ui_url": "/static/index.html",
    }


@app.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "success": True,
        "status": "ok",
        "message": "Database kết nối thành công",
    }
