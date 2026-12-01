# T069DC0 - API Quản trị (Admin)
# Sprint 3 - Nguyễn Tuấn Việt (B25DTCN266)
#
# Các endpoint Admin-only được thực hiện:
#
# == Quản lý tin tuyển dụng (routers/reports.py) ==
# GET  /api/admin/jobs                     -> Xem tất cả tin theo trạng thái (pending/approved/rejected)
# PATCH /api/admin/jobs/{id}/review        -> Duyệt/từ chối tin (approved / rejected / closed)
# DELETE /api/admin/jobs/{id}/remove       -> Gỡ tin vi phạm (soft reject hoặc hard delete)
#
# == Xử lý khiếu nại (routers/reports.py) ==
# GET  /api/admin/reports                  -> Danh sách khiếu nại (lọc theo status/type)
# GET  /api/admin/reports/{id}             -> Chi tiết khiếu nại
# PATCH /api/admin/reports/{id}            -> Xử lý khiếu nại (resolved / rejected)
#
# == Thống kê hệ thống (routers/reports.py) ==
# GET  /api/admin/statistics               -> Thống kê: users theo vai trò, tin theo danh mục,
#                                             đơn theo trạng thái, đánh giá, khiếu nại
#
# == Quản lý tài khoản người dùng (routers/users.py) ==
# GET   /users/admin/users                 -> Danh sách toàn bộ người dùng
# GET   /users/admin/users/{id}            -> Chi tiết người dùng
# GET   /api/users                         -> Danh sách users (lọc theo vai trò)
# PATCH /api/users/{id}/status             -> Khóa / mở khóa tài khoản
# PATCH /api/users/{id}/role               -> Cấp / thu hồi quyền Admin
#
# == Services ==
# services/report_services.py:
#   get_reports(), get_report_by_id(), process_report(), get_system_statistics()
# services/user_services.py:
#   update_user_status(), update_user_role(), get_all_users()
# services/job_services.py:
#   get_all_jobs_admin(), approve_job(), reject_job(), remove_job_by_id()
