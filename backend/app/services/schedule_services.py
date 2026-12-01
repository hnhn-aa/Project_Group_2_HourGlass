import re
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.job import Job
from app.models.profile import EmployerProfile, StudentProfile
from app.models.schedule import Availability, Schedule
from app.models.user import RoleEnum, User
from app.services.interview_utils import find_overlapping_interview
from app.schemas.schedules import (
    AvailabilityCreateSchema,
    ScheduleCreateSchema,
    ScheduleUpdateSchema,
)


def _ensure_student_exists(db: Session, student_id: int) -> StudentProfile:
    student = (
        db.query(StudentProfile).filter(StudentProfile.id == student_id).first()
    )
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy hồ sơ sinh viên (student_profiles.id = {student_id})",
        )
    return student


def get_availabilities(
    db: Session, student_id: int | None = None
) -> list[Availability]:
    q = db.query(Availability)
    if student_id is not None:
        q = q.filter(Availability.student_id == student_id)
    return q.order_by(
        Availability.day_of_week.asc(), Availability.start_time.asc()
    ).all()


def _ensure_availability_owner(student: StudentProfile, acting_user) -> None:
    """Sinh viên chỉ thao tác trên khung giờ rảnh của chính mình (Admin / gọi nội bộ: không giới hạn)."""
    from app.dependencies.middleware import ensure_self_or_admin

    ensure_self_or_admin(acting_user, student.user_id, "thao tác trên khung giờ rảnh")


def create_availability(
    db: Session, data: AvailabilityCreateSchema, acting_user=None
) -> Availability:
    student = _ensure_student_exists(db, data.student_id)
    _ensure_availability_owner(student, acting_user)
    now = datetime.now()
    avail = Availability(
        student_id=data.student_id,
        day_of_week=data.day_of_week,
        start_time=data.start_time,
        end_time=data.end_time,
        is_available=data.is_available,
        created_at=now,
        updated_at=now,
    )
    db.add(avail)
    db.commit()
    db.refresh(avail)
    return avail


def delete_availability(db: Session, availability_id: int, acting_user=None) -> None:
    avail = (
        db.query(Availability)
        .filter(Availability.id == availability_id)
        .first()
    )
    if not avail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy khung giờ rảnh (availabilities.id = {availability_id})",
        )
    _ensure_availability_owner(_ensure_student_exists(db, avail.student_id), acting_user)
    db.delete(avail)
    db.commit()


def get_schedules(
    db: Session, student_id: int | None = None
) -> list[Schedule]:
    q = db.query(Schedule)
    if student_id is not None:
        q = q.filter(Schedule.student_id == student_id)
    return q.order_by(Schedule.start_datetime.asc()).all()


# ═══════════════ TRẠNG THÁI XÁC NHẬN CA (lưu trong tiền tố của note) ═══════════════
# Không thêm cột DB: trạng thái được mã hóa ở đầu trường `note`:
#   "[STATUS:PENDING] <ghi chú>"            – NTD vừa phân công, chờ sinh viên xác nhận
#   "[STATUS:CONFIRMED] <ghi chú>"          – sinh viên đã nhận ca
#   "[STATUS:DECLINED:<lý do>] <ghi chú>"   – sinh viên từ chối ca
# Note KHÔNG có tiền tố (ca sinh viên tự tạo / dữ liệu cũ) được hiểu là đã xác nhận (accepted).
ACCEPTED_STATUS_ID = 4   # application_statuses.id = 4 -> "accepted" (trúng tuyển)

_STATUS_RE = re.compile(
    r"^\s*\[STATUS:(PENDING|CONFIRMED|DECLINED)(?::([^\]]*))?\]\s?", re.IGNORECASE
)
_CODE_TO_STATUS = {"PENDING": "pending", "CONFIRMED": "accepted", "DECLINED": "rejected"}
_STATUS_TO_CODE = {v: k for k, v in _CODE_TO_STATUS.items()}


def parse_schedule_note(note: str | None) -> dict:
    """Tách tiền tố trạng thái khỏi note -> {shift_status, decline_reason, clean_note, has_status}."""
    text = note or ""
    m = _STATUS_RE.match(text)
    if not m:
        return {"shift_status": "accepted", "decline_reason": "", "clean_note": text, "has_status": False}
    code = m.group(1).upper()
    return {
        "shift_status": _CODE_TO_STATUS[code],
        "decline_reason": (m.group(2) or "").strip() if code == "DECLINED" else "",
        "clean_note": text[m.end():],
        "has_status": True,
    }


def build_schedule_note(shift_status: str, clean_note: str | None = None, reason: str | None = None) -> str:
    code = _STATUS_TO_CODE[shift_status]
    if shift_status == "rejected":
        # "]" kết thúc tiền tố -> thay trong lý do để parse lại không bị lệch
        reason = " ".join((reason or "").replace("]", ")").split())
        prefix = f"[STATUS:{code}:{reason}] "
    else:
        prefix = f"[STATUS:{code}] "
    return prefix + (clean_note or "")


def _strip_status(note: str | None) -> str | None:
    if note is None:
        return None
    return parse_schedule_note(note)["clean_note"]


def _is_employer(user: User | None) -> bool:
    return user is not None and user.role in (RoleEnum.EMPLOYER, RoleEnum.RECRUITER)


# ── Quyền sở hữu ──
# - Sinh viên đăng nhập: chỉ thao tác trên lịch của CHÍNH MÌNH.
# - Nhà tuyển dụng: chỉ với ca gắn tin tuyển dụng do mình đăng VÀ sinh viên đã trúng tuyển (status_id = 4).
# - Admin hoặc lời gọi nội bộ không kèm JWT: không giới hạn (giữ tương thích với Frontend hiện tại).
def _ensure_employer_can_schedule(db: Session, user: User, student_id: int, job_id: int | None) -> None:
    if job_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nhà tuyển dụng chỉ được phân công ca gắn với tin tuyển dụng của mình (thiếu job_id)",
        )
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy tin tuyển dụng (jobs.id = {job_id})",
        )
    prof = db.query(EmployerProfile).filter(EmployerProfile.user_id == user.id).first()
    if job.employer_id != user.id and not (prof and job.recruiter_id == prof.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn chỉ được phân công ca cho tin tuyển dụng do chính mình đăng",
        )
    hired = (
        db.query(Application.id)
        .filter(
            Application.job_id == job_id,
            Application.student_id == student_id,
            Application.status_id == ACCEPTED_STATUS_ID,
        )
        .first()
    )
    if not hired:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sinh viên này chưa trúng tuyển vào công việc của bạn nên không thể phân công ca",
        )


def ensure_schedule_owner(
    db: Session, current_user: User | None, student_id: int, job_id: int | None = None
) -> None:
    if current_user is None or current_user.role == RoleEnum.ADMIN:
        return
    if _is_employer(current_user):
        _ensure_employer_can_schedule(db, current_user, student_id, job_id)
        return
    if current_user.role != RoleEnum.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền thao tác trên lịch làm việc",
        )
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    if not profile or profile.id != student_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn chỉ được thao tác trên lịch làm việc của chính mình",
        )


def _ensure_job_exists(db: Session, job_id: int | None) -> None:
    if job_id is None:
        return
    if not db.query(Job).filter(Job.id == job_id).first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy tin tuyển dụng (jobs.id = {job_id})",
        )


def find_overlapping_schedule(
    db: Session,
    student_id: int,
    start: datetime,
    end: datetime,
    exclude_id: int | None = None,
) -> Schedule | None:
    """Ca bị trùng: khoảng [start, end) giao nhau với ca khác của cùng sinh viên.
    Hai ca nối tiếp nhau (ca trước kết thúc đúng lúc ca sau bắt đầu) KHÔNG tính là trùng.
    Ca sinh viên đã TỪ CHỐI không còn giữ chỗ nên không tính là trùng."""
    q = db.query(Schedule).filter(
        Schedule.student_id == student_id,
        Schedule.start_datetime < end,
        Schedule.end_datetime > start,
    )
    if exclude_id is not None:
        q = q.filter(Schedule.id != exclude_id)
    for other in q.order_by(Schedule.start_datetime.asc()).all():
        if parse_schedule_note(other.note)["shift_status"] != "rejected":
            return other
    return None


def _raise_overlap(other: Schedule) -> None:
    same_day = other.start_datetime.date() == other.end_datetime.date()
    end_fmt = "%H:%M" if same_day else "%H:%M %d/%m/%Y"
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=(
            f'Trùng lịch với ca "{other.title}" '
            f"({other.start_datetime:%H:%M %d/%m/%Y} – {other.end_datetime.strftime(end_fmt)}). "
            "Vui lòng chọn khung giờ khác."
        ),
    )


def _raise_interview_overlap(iv: dict) -> None:
    """Ca làm việc trùng lịch PHỎNG VẤN của sinh viên (đơn đang ở bước phỏng vấn) -> 409."""
    where = f" – {iv['location']}" if iv.get("location") else ""
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=(
            f'Trùng lịch phỏng vấn vị trí "{iv["job_title"]}" '
            f"({iv['start']:%H:%M %d/%m/%Y} – {iv['end']:%H:%M}){where}. "
            "Vui lòng chọn khung giờ khác cho ca làm việc."
        ),
    )


def _ensure_no_conflict(
    db: Session, student_id: int, start: datetime, end: datetime, exclude_id: int | None = None
) -> None:
    """Chặn trùng giờ với (1) ca khác trong bảng schedules và (2) lịch phỏng vấn đang có của sinh viên."""
    other = find_overlapping_schedule(db, student_id, start, end, exclude_id=exclude_id)
    if other:
        _raise_overlap(other)
    iv = find_overlapping_interview(db, student_id, start, end)
    if iv:
        _raise_interview_overlap(iv)


_WEEKDAY_VI = {1: "Thứ 2", 2: "Thứ 3", 3: "Thứ 4", 4: "Thứ 5", 5: "Thứ 6", 6: "Thứ 7", 7: "Chủ nhật"}


def check_availability_fit(db: Session, student_id: int, start: datetime, end: datetime) -> str | None:
    """Đối chiếu ca với khung giờ rảnh (availabilities) của sinh viên.
    Trả về câu cảnh báo nếu ca nằm ngoài giờ rảnh đã đăng ký; None nếu nằm gọn trong một khung rảnh.
    Chỉ cảnh báo, không chặn (NTD có thể đã thỏa thuận riêng với sinh viên)."""
    if start.date() != end.date():
        return "Ca kéo dài qua ngày hôm sau – nằm ngoài khung giờ rảnh sinh viên đã đăng ký."
    dow = start.isoweekday()   # 1 = T2 … 7 = CN – khớp availabilities.day_of_week
    day_label = _WEEKDAY_VI.get(dow, "")
    free = [
        a
        for a in db.query(Availability)
        .filter(Availability.student_id == student_id, Availability.day_of_week == dow)
        .all()
        if a.is_available
    ]
    if any(a.start_time <= start.time() and end.time() <= a.end_time for a in free):
        return None
    if not free:
        return f"Sinh viên chưa đăng ký giờ rảnh vào {day_label} – ca này nằm ngoài khung giờ rảnh."
    ranges = ", ".join(
        f"{a.start_time:%H:%M}–{a.end_time:%H:%M}" for a in sorted(free, key=lambda a: a.start_time)
    )
    return f"Ca nằm ngoài khung giờ rảnh của sinh viên vào {day_label} ({ranges})."


def create_schedule(
    db: Session, data: ScheduleCreateSchema, current_user: User | None = None
) -> Schedule:
    _ensure_student_exists(db, data.student_id)
    ensure_schedule_owner(db, current_user, data.student_id, data.job_id)
    _ensure_job_exists(db, data.job_id)
    _ensure_no_conflict(db, data.student_id, data.start_datetime, data.end_datetime)
    if _is_employer(current_user):
        # NTD phân công -> chờ sinh viên xác nhận (bỏ mọi tiền tố client tự gửi)
        note = build_schedule_note("pending", _strip_status(data.note))
    else:
        # Sinh viên tự tạo ca cá nhân -> mặc định đã xác nhận (note không tiền tố = accepted)
        note = data.note
    now = datetime.now()
    sched = Schedule(
        student_id=data.student_id,
        job_id=data.job_id,
        title=data.title,
        start_datetime=data.start_datetime,
        end_datetime=data.end_datetime,
        note=note,
        created_at=now,
        updated_at=now,
    )
    db.add(sched)
    db.commit()
    db.refresh(sched)
    return sched


def _get_schedule_or_404(db: Session, schedule_id: int) -> Schedule:
    sched = db.query(Schedule).filter(Schedule.id == schedule_id).first()
    if not sched:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy lịch làm việc/học tập (schedules.id = {schedule_id})",
        )
    return sched


def _next_note(sched: Schedule, fields: dict, current_user: User | None, time_changed: bool) -> str | None:
    """Tính note mới (kèm tiền tố trạng thái) theo vai trò người sửa."""
    cur = parse_schedule_note(sched.note)
    clean = _strip_status(fields["note"]) if "note" in fields else cur["clean_note"]
    wanted = fields.get("shift_status")
    reason = fields.get("decline_reason")

    if _is_employer(current_user):
        if wanted in ("accepted", "rejected"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Chỉ sinh viên mới được xác nhận hoặc từ chối ca làm việc",
            )
        # NTD đổi giờ / giao lại ca bị từ chối -> sinh viên phải xác nhận lại
        if time_changed or wanted == "pending" or not cur["has_status"] or cur["shift_status"] == "rejected":
            return build_schedule_note("pending", clean)
        return build_schedule_note(cur["shift_status"], clean, cur["decline_reason"])

    if wanted:
        if wanted == "rejected" and not (reason or "").strip():
            raise HTTPException(status_code=422, detail="Vui lòng nhập lý do từ chối ca")
        return build_schedule_note(wanted, clean, reason)

    if "note" not in fields:
        return sched.note
    if cur["has_status"]:
        # Sửa ghi chú nhưng giữ nguyên trạng thái xác nhận hiện có
        return build_schedule_note(cur["shift_status"], clean, cur["decline_reason"])
    return fields["note"]


def update_schedule(
    db: Session,
    schedule_id: int,
    data: ScheduleUpdateSchema,
    current_user: User | None = None,
) -> Schedule:
    sched = _get_schedule_or_404(db, schedule_id)
    fields = data.model_dump(exclude_unset=True)
    ensure_schedule_owner(db, current_user, sched.student_id, sched.job_id)
    if _is_employer(current_user) and fields.get("job_id") not in (None, sched.job_id):
        # Chuyển ca sang tin khác: tin mới cũng phải của NTD và SV đã trúng tuyển ở tin đó
        ensure_schedule_owner(db, current_user, sched.student_id, fields["job_id"])
    start = fields.get("start_datetime") or sched.start_datetime
    end = fields.get("end_datetime") or sched.end_datetime
    if end <= start:
        raise HTTPException(
            status_code=422,
            detail="Giờ kết thúc phải sau giờ bắt đầu",
        )
    if "job_id" in fields:
        _ensure_job_exists(db, fields["job_id"])
    time_changed = start != sched.start_datetime or end != sched.end_datetime
    # Từ chối ca thì không cần so trùng (ca bị bỏ); còn lại vẫn so trùng như cũ
    # Chỉ so trùng khi giờ thay đổi hoặc ca được nhận lại (xác nhận / sửa ghi chú không đổi giờ thì bỏ qua,
    # tránh chặn sinh viên xác nhận ca vì một lịch phỏng vấn được hẹn SAU khi ca đã giao)
    if fields.get("shift_status") != "rejected" and (time_changed or parse_schedule_note(sched.note)["shift_status"] == "rejected"):
        _ensure_no_conflict(db, sched.student_id, start, end, exclude_id=sched.id)
    new_note = _next_note(sched, fields, current_user, time_changed)
    for key, value in fields.items():
        if key in ("shift_status", "decline_reason", "note"):
            continue
        if key in ("title", "start_datetime", "end_datetime") and value is None:
            continue   # cột bắt buộc: gửi rỗng = giữ nguyên giá trị cũ
        if key == "job_id" and value is None and _is_employer(current_user):
            continue   # NTD không được gỡ ca khỏi tin tuyển dụng
        setattr(sched, key, value)
    sched.note = new_note
    sched.updated_at = datetime.now()
    db.commit()
    db.refresh(sched)
    return sched


def delete_schedule(
    db: Session, schedule_id: int, current_user: User | None = None
) -> None:
    sched = _get_schedule_or_404(db, schedule_id)
    ensure_schedule_owner(db, current_user, sched.student_id, sched.job_id)
    db.delete(sched)
    db.commit()
