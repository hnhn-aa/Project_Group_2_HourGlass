"""Lịch phỏng vấn của sinh viên (không có bảng riêng – lưu trong ghi chú log trạng thái "interview").

Ghi chú log trạng thái "interview" do NTD gửi (giờ địa phương, không kèm múi giờ):
  "YYYY-MM-DDTHH:MM"                          – giờ bắt đầu
  "YYYY-MM-DDTHH:MM-HH:MM"                    – kèm giờ kết thúc (khung giờ)
  "... | <địa điểm / link họp>"               – kèm địa điểm
Dùng chung cho /api/bootstrap (main.py) và kiểm tra trùng lịch ca làm việc (schedule_services.py).
"""
import re
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

INTERVIEW_STATUS_ID = 3                         # application_statuses.id = 3 -> "interview"
DEFAULT_INTERVIEW_MINUTES = 60                  # phỏng vấn không ghi giờ kết thúc -> mặc định 60 phút

INTERVIEW_AT_RE = re.compile(
    r"^\s*(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(?::\d{2})?(?:\s*[-–]\s*(\d{2}:\d{2}))?\s*(?:\|\s*(.*\S))?\s*$", re.S
)


def parse_interview_note(note: str | None) -> dict | None:
    """-> {"date", "start", "end" ('HH:MM' hoặc ''), "location"} hoặc None nếu ghi chú không phải lịch hẹn."""
    m = INTERVIEW_AT_RE.match((note or "").strip())
    if not m:
        return None
    end = m.group(3) if m.group(3) and m.group(3) > m.group(2) else ""
    return {"date": m.group(1), "start": m.group(2), "end": end, "location": (m.group(4) or "").strip()}


def interview_window(parsed: dict) -> tuple[datetime, datetime]:
    start = datetime.fromisoformat(f"{parsed['date']}T{parsed['start']}")
    if parsed["end"]:
        end = datetime.fromisoformat(f"{parsed['date']}T{parsed['end']}")
    else:
        end = start + timedelta(minutes=DEFAULT_INTERVIEW_MINUTES)
    return start, end


def find_overlapping_interview(db: Session, student_id: int, start: datetime, end: datetime) -> dict | None:
    """Lịch phỏng vấn đang có (đơn ở trạng thái "interview") giao với khoảng [start, end) của sinh viên.
    Trả về {"job_title", "start", "end", "location"} hoặc None."""
    from app.models.application import Application, ApplicationStatusLog
    from app.models.job import Job

    apps = (
        db.query(Application)
        .filter(Application.student_id == student_id, Application.status_id == INTERVIEW_STATUS_ID)
        .all()
    )
    for ap in apps:
        log = (
            db.query(ApplicationStatusLog)
            .filter(
                ApplicationStatusLog.application_id == ap.id,
                ApplicationStatusLog.status_id == INTERVIEW_STATUS_ID,
            )
            .order_by(ApplicationStatusLog.id.desc())
            .first()
        )
        parsed = parse_interview_note(log.note if log else None)
        if not parsed:
            continue
        i_start, i_end = interview_window(parsed)
        if i_start < end and i_end > start:
            job = db.query(Job).filter(Job.id == ap.job_id).first()
            return {
                "job_title": job.title if job else f"#{ap.job_id}",
                "start": i_start,
                "end": i_end,
                "location": parsed["location"],
            }
    return None
