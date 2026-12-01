from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies.middleware import (
    verify_schedule_actor_or_internal,
    verify_student_or_internal,
)
from app.models.user import RoleEnum, User
from app.schemas.schedules import (
    AvailabilityCreateSchema,
    AvailabilityOutSchema,
    ScheduleCreateSchema,
    ScheduleOutSchema,
    ScheduleUpdateSchema,
)
from app.services.schedule_services import (
    check_availability_fit,
    create_availability,
    create_schedule,
    delete_availability,
    delete_schedule,
    get_availabilities,
    get_schedules,
    update_schedule,
)

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db)]


@router.get(
    "/api/availabilities",
    tags=["Schedules & Availabilities"],
    summary="Danh sách thời gian rảnh của sinh viên (availabilities)",
)
def list_availabilities(
    db: DbSession,
    student_id: int | None = Query(default=None, gt=0),
):
    items = get_availabilities(db, student_id=student_id)
    return {
        "success": True,
        "total": len(items),
        "availabilities": [
            AvailabilityOutSchema.model_validate(a) for a in items
        ],
    }


@router.post(
    "/api/availabilities",
    status_code=status.HTTP_201_CREATED,
    tags=["Schedules & Availabilities"],
    summary="Thêm khung giờ rảnh của sinh viên",
)
def add_availability(
    data: AvailabilityCreateSchema,
    db: DbSession,
    current_user: User | None = Depends(verify_student_or_internal),
):
    avail = create_availability(db, data, current_user)
    return {
        "success": True,
        "availability": AvailabilityOutSchema.model_validate(avail),
    }


@router.delete(
    "/api/availabilities/{availability_id}",
    tags=["Schedules & Availabilities"],
    summary="Xóa khung giờ rảnh",
)
def remove_availability(
    availability_id: int,
    db: DbSession,
    current_user: User | None = Depends(verify_student_or_internal),
):
    delete_availability(db, availability_id, current_user)
    return {"success": True, "message": "Đã xóa khung giờ rảnh thành công"}


@router.get(
    "/api/schedules",
    tags=["Schedules & Availabilities"],
    summary="Danh sách lịch làm việc / học tập của sinh viên (schedules)",
)
def list_schedules(
    db: DbSession,
    student_id: int | None = Query(default=None, gt=0),
):
    items = get_schedules(db, student_id=student_id)
    return {
        "success": True,
        "total": len(items),
        "schedules": [ScheduleOutSchema.model_validate(s) for s in items],
    }


# Sinh viên (chính chủ), Nhà tuyển dụng (tin của mình + SV đã trúng tuyển) hoặc Admin.
# Quyền chi tiết trên từng ca: schedule_services.ensure_schedule_owner.
ScheduleActor = Annotated[User | None, Depends(verify_schedule_actor_or_internal)]
StudentOrInternal = ScheduleActor   # tên cũ – giữ cho mã khác có thể đang import


def _availability_warning(db: Session, sched, current_user: User | None) -> dict:
    """Khi NTD phân công ca: đối chiếu với giờ rảnh của sinh viên để cảnh báo (không chặn)."""
    if current_user is None or current_user.role not in (RoleEnum.EMPLOYER, RoleEnum.RECRUITER):
        return {}
    warning = check_availability_fit(db, sched.student_id, sched.start_datetime, sched.end_datetime)
    return {"outside_availability": bool(warning), "warning": warning or ""}


@router.post(
    "/api/schedules",
    status_code=status.HTTP_201_CREATED,
    tags=["Schedules & Availabilities"],
    summary="Tạo lịch làm việc / học tập mới (409 nếu trùng giờ với ca khác)",
)
def add_schedule(data: ScheduleCreateSchema, db: DbSession, current_user: ScheduleActor):
    sched = create_schedule(db, data, current_user)
    return {
        "success": True,
        "schedule": ScheduleOutSchema.model_validate(sched),
        **_availability_warning(db, sched, current_user),
    }


@router.put(
    "/api/schedules/{schedule_id}",
    tags=["Schedules & Availabilities"],
    summary="Sửa lịch làm việc / học tập (409 nếu trùng giờ với ca khác)",
)
def edit_schedule(
    schedule_id: int,
    data: ScheduleUpdateSchema,
    db: DbSession,
    current_user: ScheduleActor,
):
    sched = update_schedule(db, schedule_id, data, current_user)
    return {
        "success": True,
        "schedule": ScheduleOutSchema.model_validate(sched),
        **_availability_warning(db, sched, current_user),
    }


@router.delete(
    "/api/schedules/{schedule_id}",
    tags=["Schedules & Availabilities"],
    summary="Xóa lịch làm việc / học tập",
)
def remove_schedule(schedule_id: int, db: DbSession, current_user: ScheduleActor):
    delete_schedule(db, schedule_id, current_user)
    return {"success": True, "message": "Đã xóa lịch thành công"}
