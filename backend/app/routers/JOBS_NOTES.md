# T069D67 - API Danh mục ngành nghề & Tin tuyển dụng
#
# Files thực hiện:
# - backend/app/routers/jobs.py        -> GET /jobs (tìm kiếm, lọc, phân trang), GET /jobs/{id}
#                                         GET /categories, POST/PUT/DELETE /categories (Admin CRUD)
#                                         GET /locations (danh sách địa điểm)
# - backend/app/services/job_services.py -> get_jobs(), get_job_by_id(), get_categories(),
#                                           create_category(), update_category(), delete_category()
# - backend/app/schemas/jobs.py        -> JobCreate, JobOutSchema, PaginatedJobs,
#                                         JobCategoryCreate, JobCategoryOutSchema
# - backend/app/models/job.py          -> JobPost, JobCategory, JobLocation models
#
# Bộ lọc hỗ trợ:
#   keyword, category_id, location_id, job_type, salary_min, salary_max, page, page_size
