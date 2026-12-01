from datetime import datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator


class AvailabilityCreateSchema(BaseModel):
    student_id: int = Field(..., gt=0, description="ID trong student_profiles")
    day_of_week: int = Field(..., ge=1, le=7, description="1 (Thứ 2) đến 7 (Chủ nhật)")
    start_time: time
    end_time: time
    is_available: bool = True

    @model_validator(mode="after")
    def validate_times(self) -> "AvailabilityCreateSchema":
        if self.end_time <= self.start_time:
            raise ValueError("end_time phải lớn hơn start_time")
        return self


class AvailabilityOutSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    day_of_week: int
    start_time: time
    end_time: time
    is_available: bool
    created_at: datetime
    updated_at: datetime | None = None


class ScheduleCreateSchema(BaseModel):
    student_id: int = Field(..., gt=0, description="ID trong student_profiles")
    job_id: int | None = Field(default=None, gt=0)
    title: str = Field(..., min_length=2, max_length=255)
    start_datetime: datetime
    end_datetime: datetime
    note: str | None = None

    @field_validator("job_id", mode="before")
    @classmethod
    def _blank_job_to_none(cls, v):
        return None if isinstance(v, str) and not v.strip() else v

    @model_validator(mode="after")
    def validate_datetimes(self) -> "ScheduleCreateSchema":
        if self.end_datetime <= self.start_datetime:
            raise ValueError("end_datetime phải lớn hơn start_datetime")
        return self


class ScheduleUpdateSchema(BaseModel):
    """Sửa ca làm việc: chỉ gửi các trường cần đổi (các trường bỏ trống giữ nguyên)."""

    job_id: int | None = Field(default=None, gt=0)
    title: str | None = Field(default=None, min_length=2, max_length=255)
    start_datetime: datetime | None = None
    end_datetime: datetime | None = None
    note: str | None = None
    # Xác nhận ca do NTD phân công (không thêm cột DB – lưu thành tiền tố [STATUS:...] trong note)
    shift_status: Literal["pending", "accepted", "rejected"] | None = None
    decline_reason: str | None = Field(default=None, max_length=500)

    @field_validator("start_datetime", "end_datetime", "job_id", mode="before")
    @classmethod
    def _blank_to_none(cls, v):
        # Ô datetime-local / select bỏ trống gửi "" -> hiểu là "không đổi" thay vì lỗi 422
        return None if isinstance(v, str) and not v.strip() else v

    @model_validator(mode="after")
    def validate_datetimes(self) -> "ScheduleUpdateSchema":
        if (
            self.start_datetime is not None
            and self.end_datetime is not None
            and self.end_datetime <= self.start_datetime
        ):
            raise ValueError("end_datetime phải lớn hơn start_datetime")
        return self


class ScheduleOutSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    job_id: int | None = None
    title: str
    start_datetime: datetime
    end_datetime: datetime
    note: str | None = None
    created_at: datetime
    updated_at: datetime | None = None

    # Trường suy ra từ tiền tố trạng thái trong note (tương thích ngược: note giữ nguyên)
    @computed_field
    @property
    def shift_status(self) -> str:
        from app.services.schedule_services import parse_schedule_note

        return parse_schedule_note(self.note)["shift_status"]

    @computed_field
    @property
    def clean_note(self) -> str:
        from app.services.schedule_services import parse_schedule_note

        return parse_schedule_note(self.note)["clean_note"]

    @computed_field
    @property
    def decline_reason(self) -> str:
        from app.services.schedule_services import parse_schedule_note

        return parse_schedule_note(self.note)["decline_reason"]
