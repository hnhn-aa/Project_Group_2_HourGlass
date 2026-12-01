# T069D9F - API Dashboard Nhà tuyển dụng (Employer KPI)
# Sprint 3 - Nguyễn Tuấn Việt (B25DTCN266)
# Phục vụ trang ST2-08 - Dashboard Nhà tuyển dụng
#
# == KPI endpoint chính ==
# GET /api/employer/{recruiter_id}/statistics
#   -> Trả về 4 chỉ số KPI:
#      1. Tin đang đăng          (jobs.approved)
#      2. Tổng lượt ứng tuyển   (applications.total)
#      3. Hồ sơ chờ duyệt       (applications.by_status.submitted)
#      4. Đã nhận / trúng tuyển (applications.by_status.accepted)
#   -> Dùng query thống kê từ services/report_services.py:
#      get_employer_statistics(db, recruiter_id)
#
# == Danh sách tin kèm số đơn ==
# GET /jobs/employer/my-jobs
#   -> Trả list tin của NTD (jobs.py -> get_employer_jobs)
#   -> Mỗi tin có thể join đếm số đơn ứng tuyển theo trạng thái
#
# == Files thực hiện ==
# - backend/app/routers/reports.py     -> GET /api/employer/{id}/statistics
# - backend/app/routers/jobs.py        -> GET /jobs/employer/my-jobs
# - backend/app/services/report_services.py -> get_employer_statistics()
#   (truy vấn thống kê jobs_by_status, apps_by_status, success_rate_percent)
# - backend/app/services/job_services.py    -> get_employer_jobs()
# - backend/app/schemas/jobs.py        -> JobResponse, JobOutSchema
