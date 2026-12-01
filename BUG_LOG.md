# 📋 Báo Cáo Kiểm Thử Quy Trình A–Z & Nhật Ký Lỗi (Bug Log)

- **Mã nhiệm vụ**: `T069823`
- **Người thực hiện kiểm thử**: Ngô Xuân Tài (`B25DTCN313`)
- **Sprint**: Sprint 3 (19/11/2026 – 25/11/2026)
- **Hệ thống**: HourGlass — Cổng việc làm thêm cho sinh viên

---

## 1. Mục tiêu kiểm thử

Chạy thử toàn bộ quy trình nghiệp vụ từ A–Z trên bản đã ghép nối API giữa Frontend và Backend, bao gồm cả 3 vai trò:
1. **Sinh viên**: Đăng ký, đăng nhập, tìm kiếm việc làm, lọc theo ca/khu vực, nộp đơn ứng tuyển kèm CV, theo dõi trạng thái đơn, đánh giá nhà tuyển dụng và gửi khiếu nại.
2. **Nhà tuyển dụng**: Đăng ký, đăng nhập, đăng tin tuyển dụng, xem danh sách ứng viên nộp hồ sơ, duyệt trạng thái hồ sơ (Chờ duyệt → Phỏng vấn → Trúng tuyển/Từ chối), theo dõi KPI tuyển dụng.
3. **Quản trị viên (Admin)**: Duyệt tin đăng, quản lý người dùng, tiếp nhận & xử lý khiếu nại, gỡ tin vi phạm và theo dõi số liệu thống kê hệ thống.

---

## 2. Kịch bản chạy thử toàn bộ quy trình (A–Z Flow)

| Bước | Vai trò | Thao tác thực hiện | Kết quả mong đợi | Trạng thái |
| :---: | :--- | :--- | :--- | :---: |
| **01** | Khách / Sinh viên | Đăng ký tài khoản Sinh viên mới tại `auth.html` | Tạo tài khoản thành công, tự động lưu token và chuyển đến `student.html` | **PASS** |
| **02** | Sinh viên | Cập nhật hồ sơ cá nhân: trường, ngành, tiểu sử, thêm chip kỹ năng | Thông tin lưu vào CSDL, tải lại trang không bị mất kỹ năng | **PASS** |
| **03** | NTD | Đăng ký tài khoản Nhà tuyển dụng & đăng tin tuyển dụng mới kèm ảnh | Tin tạo thành công ở trạng thái `pending` (chờ duyệt), chưa hiển thị ra ngoài | **PASS** |
| **04** | Admin | Đăng nhập tài khoản Admin, vào tab Kiểm duyệt tin, phê duyệt tin mới | Trạng thái tin chuyển sang `approved`, tin xuất hiện trên trang chủ và trang việc làm | **PASS** |
| **05** | Sinh viên | Vào `jobs.html`, tìm kiếm từ khóa, lọc theo ca làm việc, xem chi tiết tin | Bộ lọc hoạt động chính xác, hiển thị đầy đủ thông tin mô tả, quyền lợi, mức lương | **PASS** |
| **06** | Sinh viên | Mở modal Ứng tuyển, upload file CV (PDF) và bấm nộp đơn | Nộp đơn thành công, file CV lưu trên server và hiển thị trong danh sách đơn đã nộp | **PASS** |
| **07** | Sinh viên | Thử nộp đơn lại vào cùng một công việc vừa nộp | Hệ thống hiển thị cảnh báo chặn nộp trùng đơn | **PASS** |
| **08** | NTD | Vào `employer.html`, kiểm tra danh sách ứng viên của tin, tải file CV xem thử | Xem được thông tin ứng viên, mở xem/tải CV thành công từ URL Backend | **PASS** |
| **09** | NTD | Chuyển trạng thái ứng viên từ "Chờ duyệt" sang "Phỏng vấn" rồi "Trúng tuyển" | Cập nhật trạng thái thành công, KPI tuyển dụng tăng tương ứng | **PASS** |
| **10** | Sinh viên | Sau khi trúng tuyển, gửi đánh giá số sao kèm nhận xét về nhà tuyển dụng | Đánh giá lưu vào CSDL, điểm uy tín NTD được tính lại tự động | **PASS** |
| **11** | Sinh viên | Gửi khiếu nại phản ánh tin tuyển dụng vi phạm | Tạo khiếu nại thành công với trạng thái `pending` | **PASS** |
| **12** | Admin | Vào `admin.html`, xử lý khiếu nại: chọn "Giải quyết" + tích "Gỡ tin vi phạm" | Trạng thái khiếu nại chuyển sang `resolved`, tin bị gỡ khỏi danh sách công khai | **PASS** |

---

## 3. Nhật ký lỗi phát hiện và xử lý (Bug Log)

| Mã Bug | Phân hệ | Mô tả lỗi phát sinh | Nguyên nhân gốc | Giải pháp khắc phục | Người sửa | Trạng thái |
| :---: | :--- | :--- | :--- | :--- | :---: | :---: |
| **BUG-01** | Mock Data | Giao diện còn hiển thị dữ liệu giả khi API trả về danh sách rỗng | `mock-data.js` nạp dữ liệu mẫu trước khi API phản hồi | Xóa hoàn toàn `mock-data.js`, cập nhật `adapter.js` dùng 100% dữ liệu từ Backend | Nhóm FE/BE | **Đã sửa** |
| **BUG-02** | Sinh viên | Kỹ năng sinh viên (`skills`) bị mất khi F5 hoặc lỗi 422 khi lưu | Cột DB lưu chuỗi JSON nhưng Frontend gửi mảng chưa chuẩn hóa | Bổ sung `parseSkills` và chuẩn hóa schema Pydantic nhận diện cả chuỗi JSON và mảng | Ngô Xuân Tài | **Đã sửa** |
| **BUG-03** | Ứng tuyển | Bấm "Xem CV" bị lỗi 404 trên cổng Frontend 5500 | Đường dẫn file CV ghép nhầm vào origin của Live Server thay vì cổng Backend 8000 | Chuẩn hóa `resolveUploadUrl()` luôn ghép URL tương đối với base URL Backend | Ngô Xuân Tài | **Đã sửa** |
| **BUG-04** | Hình ảnh | Ảnh đại diện và banner vỡ hình khi dữ liệu chứa chuỗi không hợp lệ | Thiếu kiểm tra định dạng URL trước khi gán `src` | Bổ sung hàm kiểm tra `avatarUrl()` và fallback tự động `IMG_PLACEHOLDER` | Ngô Xuân Tài | **Đã sửa** |
| **BUG-05** | Ứng tuyển | Modal ứng tuyển không nhận diện CV vừa upload ở tab Hồ sơ | Modal chỉ đọc danh sách CV cũ trong bộ nhớ lúc nạp trang | Bổ sung `fetchMyCvs()` gọi trực tiếp API lấy danh sách mới nhất khi mở modal | Ngô Xuân Tài | **Đã sửa** |
| **BUG-06** | Đánh giá | Bấm nút Đánh giá nhiều lần gây gửi trùng đơn hoặc lỗi 422 | Chưa vô hiệu hóa nút gửi trong lúc chờ API phản hồi | Thêm `HG.busyAsync` chống bấm nhiều lần và validate số sao trước khi gọi API | Ngô Xuân Tài | **Đã sửa** |
| **BUG-07** | Admin | Admin giải quyết khiếu nại gỡ tin nhưng trang ngoài vẫn còn hiển thị tin | Frontend chưa gọi đồng bộ lại mảng tin sau khi gỡ | Thêm bước gọi `HG.syncFromBackend()` ngay sau khi giải quyết khiếu nại | Ngô Xuân Tài | **Đã sửa** |
| **BUG-09** | Đăng tin → Duyệt → Hiển thị | (1) NTD đăng tin nhưng không thấy thông báo rõ "đang chờ Admin kiểm duyệt", tin không hiện trong "Tin đã đăng"; (2) Admin không thấy tin chờ duyệt; (3) Sinh viên không thấy tin đã duyệt | DB có bản ghi `jobs.status`/`job_type` lệch chữ hoa (`PENDING`, `PART_TIME` – dữ liệu tạo bởi phiên bản cũ/nhập tay SQL/cột MySQL ENUM cũ) → SQLAlchemy `LookupError` → `/api/bootstrap` (và `POST /api/jobs` khi DB lưu chữ hoa) trả 500 → Frontend rơi về cache cũ; bộ lọc `status=pending` so khớp phân biệt hoa/thường nên bỏ sót tin. Frontend chỉ nạp dữ liệu lúc mở trang, không có đường dự phòng khi bootstrap lỗi | `TolerantEnum` đọc enum không phân biệt hoa/thường (không đổi DDL); `init_db` chuẩn hóa dữ liệu cũ về chữ thường; lọc status không phân biệt hoa/thường; duyệt tin không 404 khi thiếu hồ sơ Admin. Frontend: chuẩn hóa status, ghép tin vừa đăng/duyệt ngay vào bộ nhớ, dự phòng `/api/jobs` & `/api/admin/jobs` khi bootstrap lỗi, đồng bộ lại khi quay lại tab (Admin tự làm mới 30 giây), chặn bấm đăng 2 lần, thông báo song ngữ rõ ràng. Test: `test_uppercase_status_in_db_does_not_hide_jobs` | Claude Code | **Đã sửa** |
| **BUG-10** | Phân quyền (RBAC) | Gọi API Admin/NTD/SV **không cần đăng nhập** (VD duyệt tin, xóa danh mục, xử lý khiếu nại, đổi trạng thái đơn) | `verify_*_or_internal` chỉ chặn ẩn danh khi đặt `STRICT_AUTH=1` (mặc định tắt); `PATCH /api/applications/{id}/status` dùng `get_optional_user` | `STRICT_AUTH` mặc định BẬT (đặt `0` để tắt có chủ đích); chặn ẩn danh ở endpoint đổi trạng thái đơn. Test: `test_anonymous_and_wrong_role_are_blocked` | Claude Code | **Đã sửa** |
| **BUG-11** | Phân quyền (IDOR) | SV nộp đơn / tạo-xóa khung giờ rảnh **thay sinh viên khác** | `POST /api/applications`, `/api/applications/json`, `/api/availabilities` chỉ kiểm tra vai trò, không kiểm tra chủ sở hữu `student_id` | Thêm `_ensure_own_student_profile` (applications) và `_ensure_availability_owner` (schedule_services) | Claude Code | **Đã sửa** |
| **BUG-12** | Admin | Admin xác minh/hủy xác minh doanh nghiệp bị 401 khi bật STRICT_AUTH | `PATCH /api/recruiters/{id}/verify` không truyền Admin đang thao tác xuống service kiểm tra "chính chủ hoặc Admin" | Truyền `acting_user` từ `verify_admin_or_internal` | Claude Code | **Đã sửa** |
| **BUG-13** | Đăng nhập | Khi Backend tắt, **ai cũng đăng nhập được mọi tài khoản (kể cả Admin)** bằng mật khẩu `123456` và xem dữ liệu cache | `auth.js` rơi về `localLogin()` so mật khẩu với dữ liệu `/api/bootstrap`, vốn gán `password: "123456"` cho mọi user | Bỏ đăng nhập dự phòng; luôn bắt buộc Backend xác thực, báo lỗi kết nối rõ ràng | Claude Code | **Đã sửa** |
| **BUG-14** | Ứng tuyển / Lịch PV | Lịch phỏng vấn và lý do từ chối **biến mất** ở cả NTD & SV sau khi tải lại trang | DB không có cột `interview_at`/`status_reason`; giá trị chỉ nằm trong `application_status_logs.note`, `/api/bootstrap` không trả về | Bootstrap suy ra `interview_at`/`status_reason` từ log của trạng thái hiện tại (không đổi DB). Test: `test_interview_time_and_reject_reason_survive_sync` | Claude Code | **Đã sửa** |
| **BUG-15** | NTD – Ứng viên | Báo "thành công" khi đổi trạng thái hồ sơ dù API từ chối (giao diện tự hoàn tác sau đó) | `HG.setAppStatus` cập nhật lạc quan và gọi API ở nền | Thêm `HG.setAppStatusAsync` chờ Database xác nhận; lỗi -> hoàn tác + hiện lý do | Claude Code | **Đã sửa** |
| **BUG-16** | i18n | 36 thông báo (toast/lỗi form) luôn hiện tiếng Việt khi chọn English; 1 key trùng; placeholder email chưa dịch | Chuỗi cứng không qua `tr()` trong `dashboard.js`, `schedule.js`, `reviews-reports.js` | Chuyển sang key i18n (vi/en) có tham số `{{...}}` | Claude Code | **Đã sửa** |
| **BUG-17** | Validation / Đăng ký | Lỗi 422 không tô đỏ đúng ô ở form đăng ký; route `/users/...` trả 400 cho lỗi Pydantic | Handler trả 400 ngoài `/api/`; `auth.js` chỉ đọc `detail` dạng mảng trong khi backend trả `errors: ["field: msg"]` | Luôn trả 422; `auth.js` đọc thêm `errors` | Claude Code | **Đã sửa** |
| **BUG-18** | Triển khai (tunnel) | Frontend trên Vercel gọi Backend qua ngrok nhận trang cảnh báo HTML -> dữ liệu rỗng, không báo lỗi | Thiếu header `ngrok-skip-browser-warning`; phản hồi HTML bị coi là thành công | Tự gửi header với tên miền ngrok (`api.js`, `ai-assistant.js`); phản hồi HTML -> lỗi 502 có thông báo rõ | Claude Code | **Đã sửa** |
| **BUG-19** | CV ứng tuyển | Đường dẫn CV gửi kèm đơn lưu nguyên văn (có thể là `uploads\cv.pdf`, `C:\...\uploads\cv.pdf`, `http://127.0.0.1:8000/uploads/...`) -> NTD bấm xem CV bị 404; bootstrap không trả `cv_url` của đơn | Thiếu chuẩn hóa đường dẫn ở `create_application` / schema / bootstrap; `toStoredUploadUrl` (adapter.js) không xử lý `\` | `normalize_upload_url()` (core/paths.py) dùng khi lưu, khi trả API (schema validator), trong bootstrap và chuẩn hóa dữ liệu cũ lúc khởi động; frontend đổi `\` -> `/`; modal NTD thêm nút "Tải xuống", URL luôn ghép API_BASE_URL. Test: `test_cv_paths_normalized_and_interview_location_reschedule` | Claude Code | **Đã sửa** |
| **BUG-20** | Upload CV (IDOR) | Sinh viên tải CV vào hồ sơ sinh viên khác qua `POST /api/cvs` | Chỉ kiểm tra vai trò, không kiểm tra `student_id` | Gọi `_ensure_own_student_profile` | Claude Code | **Đã sửa** |
| **BUG-21** | Lịch phỏng vấn | Lịch phỏng vấn thiếu địa điểm/link họp, không đổi lịch được; tab "Lịch làm việc" của SV (mô tả có "lịch phỏng vấn") không hiển thị phỏng vấn; giờ tối thiểu ở form tính theo UTC (lệch 7 tiếng) | Modal chỉ có ô thời gian; `NEXT.interview` không cho cập nhật; `schedule.js` chỉ đọc bảng `schedules`; dùng `toISOString()` | Ghi chú log `"YYYY-MM-DDTHH:MM \| địa điểm/link"` -> bootstrap trả `interview_at` + `interview_location` (không đổi DB); thêm ô địa điểm/link, nút "Đổi lịch", giờ địa phương; SV thấy lịch (giờ, link họp bấm được, trạng thái "Phỏng vấn") ở tab Đơn ứng tuyển, tab Lịch làm việc và thông báo; i18n vi/en đầy đủ, dịch lại khi đổi ngôn ngữ | Claude Code | **Đã sửa** |
| **BUG-22** | Lịch làm việc | Ô ngày giờ / công việc bỏ trống khi sửa ca gửi `""` -> lỗi 422 hoặc ghi NULL vào cột bắt buộc | Schema không đổi `""` -> `None`; service ghi đè giá trị None | Validator `_blank_to_none`; service bỏ qua `start/end_datetime` rỗng | Claude Code | **Đã sửa** |
| **BUG-23** | Hồ sơ SV – Kỹ năng | Thêm/xóa kỹ năng hiện "đang lưu" nhưng **không gửi lên DB** cho tới khi bấm "Lưu hồ sơ"; F5 chỉ thấy bản tạm trên máy, NTD/thiết bị khác thấy danh sách cũ | `saveSkills()` đánh dấu "chờ đồng bộ" nhưng không bao giờ gọi `scheduleSkillsSync()` (hàm hẹn giờ không có nơi gọi) | `saveSkills()` gọi `scheduleSkillsSync()` (gom thao tác trong 0,7 giây thành 1 `PUT /api/students/{id} {skills}`); gửi lại phần còn treo khi mở trang / khi máy chủ hoạt động lại | Claude Code | **Đã sửa** |
| **BUG-24** | Dashboard (3 vai trò) | F5 khi bản cache `/api/bootstrap` trong trình duyệt bị xóa / không ghi được (ẩn danh, localStorage đầy) -> **bị đá về trang đăng nhập dù token còn hạn** | `dashboard.js` kiểm tra `HG.user()` ngay khi nạp, trước lần đồng bộ đầu tiên | Còn phiên + token -> chờ `HG.ready()`, tải lại 1 lần để mọi module khởi tạo đủ (không ghi được cache thì dựng tại chỗ); thông báo chuyển hướng dùng i18n | Claude Code | **Đã sửa** |
| **BUG-25** | Ảnh đại diện / logo | Dữ liệu ảnh lưu dạng URL tuyệt đối (`http://127.0.0.1:8000/uploads/...`) hoặc `uploads\avatars\x.png` -> vỡ ảnh khi đổi host/tunnel | Bootstrap & schema trả nguyên văn | Chuẩn hóa `avatar_url` / `logo_url` / `image_url` về `/uploads/...` ở schema (vào & ra), bootstrap và dữ liệu cũ lúc khởi động; frontend luôn ghép `API_BASE_URL`. Test: `test_profile_image_urls_normalized` | Claude Code | **Đã sửa** |
| **BUG-26** | Lưu việc làm | Bấm lưu/bỏ lưu đôi khi bị **đảo ngược** trên DB; lưu/bỏ lưu từ trình duyệt khác không hiện; mọi tài khoản dùng chung 1 key localStorage | Backend chỉ có API toggle nhưng Frontend gọi "mù" và nuốt lỗi; `mergeBackendSaves()` chỉ chạy 1 lần/tài khoản/trình duyệt và chỉ thêm, không bớt | Key tách theo `user_id` (`hourglass_saved_jobs_<uid>`, tự chuyển dữ liệu cũ); đối chiếu với `job_saves` sau MỖI lần đồng bộ; gửi theo trạng thái mong muốn + hàng chờ (toggle lại khi DB ngược, hoàn tác + báo lỗi khi 4xx, gửi lại khi mất mạng) | Claude Code | **Đã sửa** |
| **BUG-27** | Lọc danh mục | `jobs.html?cat=Gia sư` (danh mục có trong DB nhưng không có checkbox) hiện TOÀN BỘ tin; không nhận `?category=` / id; `categories.html` hiện **số giả** (3/2) cho danh mục chưa có tin và đếm khác cách lọc | Checkbox danh mục viết cứng 4 mục; đếm theo tiêu đề/mô tả + giá trị giả | Nhận `?category=<tên|id>` (vẫn nhận `?cat=`); thêm ô cho mọi danh mục DB theo đúng mẫu có sẵn; `HG.jobInCategory()` dùng chung cho lọc & đếm; link danh mục chuyển sang `?category=` | Claude Code | **Đã sửa** |
| **BUG-28** | Bảo mật dữ liệu tin | Khách xem được tin **pending / rejected** qua `GET /api/jobs?status=...`, `GET /api/jobs/{id}`, `GET /jobs/{id}`, `/api/bootstrap` và `job-detail.html?id=` | Không có kiểm tra trạng thái theo người xem | `visible_job_ids_for()` / `get_visible_job_or_404()`: khách chỉ thấy tin đã duyệt; Admin thấy tất cả; NTD thêm tin của mình; SV thêm tin đã ứng tuyển/lưu. Áp cho API chi tiết, danh sách (trạng thái khác `approved` cần Admin/NTD), bootstrap và `detail.js` | Claude Code | **Đã sửa** |
| **BUG-29** | Admin – Đánh giá | Admin **không có cách xóa đánh giá không hợp lệ** (spam, xúc phạm, sai sự thật) | Không có endpoint & giao diện | `DELETE /api/admin/reviews/{id}` (chỉ Admin; điểm uy tín tự tính lại); panel "Đánh giá uy tín gần đây" ở tab Thống kê & báo cáo (dùng lại lưới 6 cột của bảng khiếu nại), xác nhận trước khi xóa, bảng làm mới ngay. Test: `test_admin_deletes_invalid_review_and_reports_are_private` | Claude Code | **Đã sửa** |
| **BUG-30** | Khiếu nại – quyền riêng tư | `/api/bootstrap` trả **toàn bộ khiếu nại** (người gửi, lý do) cho bất kỳ ai, kể cả khách | Bootstrap không lọc theo người xem | Admin thấy tất cả; người dùng khác chỉ thấy khiếu nại của chính mình; khách không thấy | Claude Code | **Đã sửa** |
| **BUG-31** | Triển khai – CORS | Frontend trên Vercel gọi Backend qua tunnel: mặc định CORS `*` nên `allow_credentials=False`; **lỗi 500 hiện thành "CORS error"** che mất lỗi thật | Mặc định mở `*`; lỗi chưa bắt được xử lý ở middleware ngoài cùng (không có header CORS) | Danh sách mặc định bằng regex: localhost/127.0.0.1/LAN/`*.vercel.app`/`*.trycloudflare.com`/ngrok/`null` + `allow_credentials=True` (CORS_ORIGINS / CORS_ORIGIN_REGEX cộng thêm); middleware bắt lỗi nằm BÊN TRONG CORS -> JSON 500 luôn có header CORS | Claude Code | **Đã sửa** |
| **BUG-32** | Triển khai – API base | Đổi link tunnel phải sửa code; `?api=` không nhận tên miền trần, `http://` tunnel gây Mixed Content, giá trị rác làm "chết" toàn bộ API; URL ảnh tuyệt đối từ link tunnel cũ bị vỡ | `config.js` chỉ nhận URL đầy đủ, kiểm tra lỏng; chuẩn hóa ảnh chỉ nhận host localhost | `?api=<tên miền | URL>` tự thêm/nâng https, cắt đường dẫn thừa, `?api=local`/`reset`, chỉ chấp nhận origin hợp lệ; helper chung `HG_CONFIG.assetUrl` / `toStoredUploadUrl` (adapter & `HGApi.assetUrl` dùng lại) và `normalize_upload_url` (backend) coi link tunnel là chính Backend | Claude Code | **Đã sửa** |
| **BUG-33** | Vercel | `/job-detail?id=3`, `/auth`, `/index` (thiếu `.html`) trả 404 khi chia sẻ link / reload | `vercel.json` chỉ có luật cho một số trang | Luật chung `/:page(...)` -> `/:page.html` cho mọi trang (giữ query string) | Claude Code | **Đã sửa** |
| **BUG-08** | Lịch làm việc | Thêm ca làm việc trùng giờ bị lỗi 409 nhưng không báo rõ ca nào | Backend trả lỗi chung nhưng Frontend chưa chỉ rõ khung giờ xung đột | Thêm hàm kiểm tra xung đột thời gian `findClash()` trước khi gửi request | Ngô Xuân Tài | **Đã sửa** |

---

## 4. Minh chứng kiểm thử tự động (Automated Test Suite)

Các kịch bản kiểm thử tự động được xây dựng tại thư mục `backend/tests/`:
- `tests/test_e2e_flow.py`: Kiểm thử luồng E2E từ NTD đăng tin → Admin duyệt → SV nộp CV → NTD duyệt hồ sơ → Cập nhật thống kê.
- `tests/test_regression_roles.py`: Kiểm thử hồi quy toàn diện 3 vai trò (Sinh viên, NTD, Admin) với đầy đủ các bước kiểm tra phân quyền.
- `tests/test_api.py`: Kiểm thử toàn bộ các endpoint REST API chính.

### Lệnh chạy kiểm thử:
```bash
cd backend
python -m unittest tests.test_e2e_flow -v
python tests/test_regression_roles.py
```
Kết quả kiểm thử: **100% Test Cases Passed**.
