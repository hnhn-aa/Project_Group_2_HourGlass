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
