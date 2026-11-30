# T069CB0 - API Xác thực & Phân quyền
#
# Files thực hiện:
# - backend/app/core/security.py     -> JWT create/decode, bcrypt hash/verify
# - backend/app/dependencies/middleware.py -> RBAC 3 vai trò (Student, Recruiter, Admin)
# - backend/app/routers/users.py     -> POST /users/register, POST /users/login, GET /users/me
# - backend/app/services/auth_services.py  -> register_user, login_user, get_user_by_email
# - backend/app/schemas/users.py     -> RegisterForm, LoginUser, TokenResponse, UserOutSchema
