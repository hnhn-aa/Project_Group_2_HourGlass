/* Đổi ảnh đại diện ngay trên thẻ hồ sơ (student.html: #prof-avatar · employer.html: #emp-avatar = logo).
   Luồng: chọn ảnh -> kiểm tra định dạng & dung lượng (≤ 2MB) -> xem trước tức thì -> POST /api/users/me/avatar
   -> cập nhật ảnh ở thẻ hồ sơ + avatar nhỏ trên header (không tải lại trang) -> HG.uploadAvatar (adapter.js)
   ghi lại bản sao localStorage để F5 / chuyển tab vẫn giữ ảnh mới.
   Đánh dấu HTML: <span data-avatar-upload="<id avatar>"> … <button data-avatar-pick> <input type="file" data-avatar-input hidden></span> */
(function () {
  'use strict';
  var HG = window.HG;
  if (!HG || typeof HG.user !== 'function' || !HG.user()) return;

  var MAX_BYTES = 2 * 1024 * 1024;
  var ALLOWED_TYPES = { 'image/jpeg': true, 'image/png': true, 'image/webp': true };
  var ALLOWED_EXT = /\.(jpe?g|png|webp)$/i;

  function tr(k, fb, p) {
    if (typeof window.t !== 'function') return fb;
    var v = window.t(k, p);
    return v && v !== k ? v : fb;
  }
  function me() { return HG.user(); }
  function isEmployer() { var u = me(); return !!u && u.role === 'employer'; }
  function myProfile() {
    var u = me(); if (!u) return null;
    var list = isEmployer() ? window.employer_profiles : window.student_profiles;
    return (list || []).filter(function (p) { return p && p.user_id === u.id; })[0] || null;
  }
  function field() { return isEmployer() ? 'logo_url' : 'avatar_url'; }
  function currentUrl() { var p = myProfile(); return p ? p[field()] || '' : ''; }
  /* Giống dashboard.js: nhà tuyển dụng hiển thị tên + logo doanh nghiệp, sinh viên hiển thị họ tên */
  function displayName() {
    var u = me() || {}, p = myProfile();
    return isEmployer() && p && p.company_name ? p.company_name : u.full_name;
  }
  function paint(el, url) {
    if (el) HG.setAvatar(el, displayName(), url, isEmployer() ? { type: 'company' } : undefined);
  }
  function paintHeader(url) { paint(document.querySelector('.dash-avatar'), url); }
  HG.refreshHeaderAvatar = function () { paintHeader(currentUrl()); };

  function fmtSize(bytes) { return (bytes / (1024 * 1024)).toFixed(1) + ' MB'; }
  function validate(file) {
    var typeOk = file.type ? !!ALLOWED_TYPES[file.type] : true;   /* vài trình duyệt để trống MIME -> dựa vào đuôi file */
    if (!typeOk || !ALLOWED_EXT.test(file.name || '')) {
      return tr('common.avatar_bad_type', 'Chỉ chấp nhận ảnh JPG, JPEG, PNG hoặc WEBP.');
    }
    if (file.size > MAX_BYTES) {
      var sz = fmtSize(file.size);
      return tr('common.avatar_too_big', 'Ảnh vượt quá dung lượng tối đa 2MB (ảnh đã chọn: ' + sz + ').', { size: sz });
    }
    if (!file.size) return tr('common.avatar_bad_type', 'Chỉ chấp nhận ảnh JPG, JPEG, PNG hoặc WEBP.');
    return '';
  }

  function upload(file, el, wrap) {
    var err = validate(file);
    if (err) { HG.toast(err, 'error'); return; }

    var previousUrl = currentUrl();
    var previewUrl = window.URL && URL.createObjectURL ? URL.createObjectURL(file) : '';
    if (previewUrl) paint(el, previewUrl);   /* xem trước ngay lập tức */
    wrap.classList.add('is-uploading');
    wrap.setAttribute('aria-busy', 'true');

    HG.uploadAvatar(file).then(function (res) {
      wrap.classList.remove('is-uploading');
      wrap.removeAttribute('aria-busy');
      if (res && res.ok) {
        paint(el, res.avatar_url);
        paintHeader(res.avatar_url);
        HG.toast(isEmployer() ? tr('common.logo_saved', 'Đã cập nhật logo doanh nghiệp.') : tr('common.avatar_saved', 'Đã cập nhật ảnh đại diện.'), 'success');
      } else {
        paint(el, previousUrl);   /* hoàn tác bản xem trước */
        HG.toast((res && res.error) || tr('common.avatar_failed', 'Không cập nhật được ảnh đại diện.'), 'error');
      }
      if (previewUrl) setTimeout(function () { URL.revokeObjectURL(previewUrl); }, 1000);
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll('[data-avatar-upload]'), function (wrap) {
    var el = document.getElementById(wrap.getAttribute('data-avatar-upload'));
    var input = wrap.querySelector('[data-avatar-input]');
    var btn = wrap.querySelector('[data-avatar-pick]');
    if (!el || !input) return;
    function openPicker() {
      if (wrap.classList.contains('is-uploading')) return;
      input.value = '';   /* cho phép chọn lại đúng file vừa chọn */
      input.click();
    }
    if (btn) btn.addEventListener('click', openPicker);
    el.addEventListener('click', openPicker);
    input.addEventListener('change', function () {
      var file = input.files && input.files[0];
      if (file) upload(file, el, wrap);
    });
  });

  /* dashboard.js chỉ vẽ avatar header 1 lần lúc tải trang -> vẽ lại sau mỗi lần đồng bộ /api/bootstrap */
  document.addEventListener('hg:synced', function () { HG.refreshHeaderAvatar(); });
})();
