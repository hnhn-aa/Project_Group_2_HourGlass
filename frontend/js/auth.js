/* =========================================================
   auth.js – Trang Đăng nhập / Đăng ký (auth.html)
   Kết nối trực tiếp với Backend FastAPI qua HGApi & adapter.js
   ========================================================= */
(function () {
  'use strict';
  var V = window.HGValidate, qs = new URLSearchParams(location.search);
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /* Đã đăng nhập sẵn thì vào thẳng dashboard */
  var me = HG.user();
  if (me && !qs.get('stay')) { location.replace(HG.dashUrl[me.role]); return; }

  function tr(k, fb, p) { return typeof window.t === 'function' ? window.t(k, p) : fb; }

  /* ---------- 1. Nội dung theo vai trò ---------- */
  function getCopy(role) {
    if (role === 'employer') {
      return {
        title: tr('auth.aside.emp.title_html', 'Tiếp cận tài năng trẻ<br>nhanh hơn mỗi ngày.'),
        text: tr('auth.aside.emp.text', 'Đăng tin, quản lý ứng viên và tuyển dụng sinh viên năng động ngay trên HourGlass.'),
        points: [
          tr('auth.aside.emp.p1', 'Đăng tin tuyển dụng trong vài phút'),
          tr('auth.aside.emp.p2', 'Quản lý hồ sơ ứng viên tập trung'),
          tr('auth.aside.emp.p3', 'Cộng đồng 12.000+ sinh viên')
        ]
      };
    }
    if (role === 'admin') {
      return {
        title: tr('auth.aside.adm.title_html', 'Cổng quản trị<br>HourGlass.'),
        text: tr('auth.aside.adm.text', 'Khu vực dành riêng cho quản trị viên: kiểm duyệt tin, theo dõi hoạt động nền tảng.'),
        points: [
          tr('auth.aside.adm.p1', 'Kiểm duyệt tin tuyển dụng'),
          tr('auth.aside.adm.p2', 'Quản lý người dùng'),
          tr('auth.aside.adm.p3', 'Theo dõi báo cáo hệ thống')
        ]
      };
    }
    return {
      title: tr('auth.aside.stu.title_html', 'Tìm việc phù hợp,<br>làm chủ thời gian của bạn.'),
      text: tr('auth.aside.stu.text', 'Hàng ngàn công việc làm thêm linh hoạt, uy tín và phù hợp với lịch học.'),
      points: [
        tr('auth.aside.stu.p1', 'Việc làm đã được xác minh'),
        tr('auth.aside.stu.p2', 'Lịch làm linh hoạt theo thời khoá biểu'),
        tr('auth.aside.stu.p3', 'Ứng tuyển nhanh chỉ với một CV')
      ]
    };
  }

  /* ---------- 2. Trạng thái ---------- */
  var state = {
    mode: qs.get('mode') === 'signup' ? 'signup' : 'signin',
    role: ['student', 'employer', 'admin'].indexOf(qs.get('role')) !== -1 ? qs.get('role') : 'student',
    notice: '',  /* thông báo hiển thị trên form Đăng nhập (VD: vừa đăng ký thành công) – ưu tiên hơn ?notice= */
    signupDone: null  /* { msg, email, timer, toast } – đang chờ 2.5s để chuyển sang tab Đăng nhập sau khi đăng ký */
  };
  if (state.role === 'admin') state.mode = 'signin';

  function safeNext() {
    var n = qs.get('next') || '';
    return /^[\w-]+\.html(\?[\w=&%.-]*)?$/.test(n) ? n : '';
  }
  function afterAuthUrl(user) {
    var n = safeNext(), dash = HG.dashUrl[user.role];
    var isDash = /^(student|employer|admin)\.html/.test(n);
    return n && (!isDash || n.indexOf(dash) === 0) ? n : dash;
  }

  /* ---------- 3. Vẽ giao diện theo trạng thái ---------- */
  function render() {
    var signup = state.mode === 'signup', c = getCopy(state.role), admin = state.role === 'admin';

    $('#form-signin').hidden = signup;
    $('#form-signup').hidden = !signup;
    $('#auth-success').hidden = true;
    $('#mode-tabs').hidden = admin;
    $('#role-seg').hidden = admin;
    $$('#mode-tabs button').forEach(function (b) {
      var on = b.dataset.mode === state.mode;
      b.classList.toggle('active', on); b.setAttribute('aria-selected', String(on));
    });
    $$('#role-seg input').forEach(function (r) { r.checked = r.value === state.role; });

    var tr = function (k, fb) { return typeof window.t === 'function' ? window.t(k) : fb; };
    $('#auth-title').textContent = admin
      ? tr('auth.admin_login', 'Đăng nhập quản trị')
      : signup
        ? tr('auth.create_new', 'Tạo tài khoản mới')
        : tr('auth.welcome_back', 'Chào mừng trở lại');
    $('#auth-sub').textContent = signup
      ? (state.role === 'employer'
          ? tr('auth.sub_signup_emp', 'Đăng ký tài khoản nhà tuyển dụng để đăng tin và tìm ứng viên.')
          : tr('auth.sub_signup_stu', 'Đăng ký tài khoản ứng viên / sinh viên để bắt đầu ứng tuyển.'))
      : (admin
          ? tr('auth.sub_admin', 'Dành cho quản trị viên hệ thống.')
          : tr('auth.sub_signin', 'Đăng nhập để vào không gian của bạn.'));

    $('#aside-title').innerHTML = c.title;
    $('#aside-text').textContent = c.text;
    $('#aside-points').innerHTML = c.points.map(function (p) { return '<li>' + HG.icon('check', 18) + '<span>' + p + '</span></li>'; }).join('');

    $$('#form-signup [data-for]').forEach(function (f) { f.hidden = f.dataset.for !== state.role; });


    var noticeEl = $('#auth-notice');
    if (signup && state.signupDone) {
      /* Banner đăng ký thành công ngay trên tab Đăng ký, kèm nút OK để chuyển tab ngay */
      noticeEl.hidden = false;
      noticeEl.innerHTML = '<span>' + HG.esc(state.signupDone.msg) + '</span>' +
        '<button type="button" class="auth-notice-ok" data-signup-ok>OK</button>';
    } else {
      var notice = state.notice || qs.get('notice');
      noticeEl.hidden = !notice || signup;
      noticeEl.textContent = notice || '';
    }

    clearErrors();
    var pwInp = $('#su-password');
    if (pwInp && pwInp.value) meter(pwInp.value);
    var u = new URLSearchParams(location.search); u.set('mode', state.mode); u.set('role', state.role);
    history.replaceState(null, '', '?' + u.toString());
  }

  /* ---------- 4. Hiển thị lỗi theo từng ô ---------- */
  function fieldOf(input) { return input.closest('.field'); }
  function setError(input, msg) {
    var f = fieldOf(input), p = $('.field-error', f);
    f.classList.toggle('has-error', !!msg);
    p.textContent = msg || '';
    if (msg) { input.setAttribute('aria-invalid', 'true'); input.setAttribute('aria-describedby', (p.id = p.id || input.id + '-err')); }
    else { input.removeAttribute('aria-invalid'); input.removeAttribute('aria-describedby'); }
  }
  function validateInput(input) {
    if (input.closest('[hidden]')) return '';
    var msg = V.check(input.value, input.dataset.rules, { label: input.dataset.label || 'thông tin này', form: input.form, checked: input.checked });
    setError(input, msg);
    return msg;
  }
  function clearErrors() {
    $$('.auth-form input').forEach(function (i) { setError(i, ''); });
    $$('[data-alert]').forEach(function (a) { a.hidden = true; a.textContent = ''; });
  }
  function showAlert(form, msg) {
    var a = $('[data-alert]', form);
    a.textContent = msg;
    a.hidden = !msg;
    if (msg && HG.toast) HG.toast(msg, 'error');
  }

  function validateForm(form) {
    var firstBad = null;
    $$('input[data-rules]', form).forEach(function (i) { if (validateInput(i) && !firstBad) firstBad = i; });
    if (firstBad) firstBad.focus();
    return !firstBad;
  }

  /* ---------- 5. Sự kiện ---------- */
  var touched = new WeakSet();
  document.addEventListener('focusout', function (e) {
    var i = e.target;
    if (i.matches && i.matches('.auth-form input[data-rules]')) { touched.add(i); validateInput(i); }
  });
  document.addEventListener('input', function (e) {
    var i = e.target;
    if (!i.matches || !i.matches('.auth-form input[data-rules]')) return;
    if (touched.has(i) || fieldOf(i).classList.contains('has-error')) validateInput(i);
    if (i.id === 'su-password') {
      meter(i.value);
      var conf = $('#su-confirm'); if (conf.value) validateInput(conf);
    }
    showAlert(i.form, '');
  });
  document.addEventListener('change', function (e) { if (e.target.type === 'checkbox' && e.target.dataset.rules) validateInput(e.target); });

  $('#mode-tabs').addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) { cancelSignupSwitch(); state.mode = b.dataset.mode; state.notice = ''; render(); } });
  document.addEventListener('click', function (e) {
    if (e.target.closest('[data-signup-ok]')) { goToSigninAfterSignup(); return; }
    var sw = e.target.closest('[data-switch]');
    if (sw) { cancelSignupSwitch(); state.mode = sw.dataset.switch; state.notice = ''; render(); return; }
    var pw = e.target.closest('[data-toggle-pw]');
    if (pw) {
      var inp = $('input', pw.parentNode), show = inp.type === 'password';
      inp.type = show ? 'text' : 'password';
      pw.setAttribute('aria-label', show ? tr('auth.hide_pw', 'Ẩn mật khẩu') : tr('auth.show_pw', 'Hiện mật khẩu'));
      $('use', pw).setAttribute('href', show ? '#i-eye-off' : '#i-eye');
    }
  });
  $('#role-seg').addEventListener('change', function (e) {
    state.role = e.target.value; render();
  });

  function meter(pw) {
    var s = V.strength(pw), m = $('#pw-meter');
    m.dataset.score = s.score; $('span', m).textContent = s.label;
  }

  /* ---------- 6. Gửi form (Gọi API Backend + Fallback đồng bộ) ---------- */
  $('#form-signin').addEventListener('submit', function (e) {
    e.preventDefault();
    var f = e.target;
    if (!validateForm(f)) return;
    var email = f.email.value.trim(), password = f.password.value;

    /* Đăng nhập bằng dữ liệu đã đồng bộ (khi Backend tắt hoặc trả dữ liệu không đúng định dạng) */
    /* Không còn "đăng nhập dự phòng" bằng dữ liệu trong trình duyệt: bản đồng bộ /api/bootstrap gán
       cùng một mật khẩu giả cho MỌI tài khoản, nên khi Backend tắt ai cũng vào được tài khoản bất kỳ
       (kể cả Admin) và xem dữ liệu cache. Đăng nhập luôn phải được Backend xác thực. */
    function localLogin(err) {
      showAlert(f, (err && err.message) || tr('auth.err_server_down', 'Không kết nối được máy chủ. Vui lòng kiểm tra Backend rồi thử lại.'));
    }
    function firstName(n) { return String(n || '').trim().split(/\s+/).pop() || 'bạn'; }

    if (window.HGApi) {
      window.HGApi.login(email, password)
        .then(function (apiRes) {
          var apiUser = apiRes && apiRes.user;
          /* API trả 200 nhưng thiếu thông tin tài khoản -> không đứng im: dùng đăng nhập dự phòng */
          if (!apiUser || !apiUser.id) { localLogin(); return; }
          if (apiUser) {
            var normRole = apiUser.role === 'recruiter' ? 'employer' : apiUser.role;
            if (state.role && normRole !== state.role && normRole !== 'admin') {
              window.HGApi.clearTokens();
              var rName = tr('nav.role_full.' + normRole, HG.roleName[normRole] || normRole);
              showAlert(f, tr('auth.err_wrong_role', 'Đây là tài khoản ' + rName + '. Hãy chọn đúng loại tài khoản ở trên.', { role: rName }));
              return;
            }
            var existing = users.find(function (u) { return u.id === apiUser.id; });
            if (existing) {
              Object.assign(existing, apiUser, { role: normRole, password: password });
            } else {
              users.push(Object.assign({}, apiUser, { role: normRole, password: password }));
            }
            HG.write('hg_session', apiUser.id);
            return HG.syncFromBackend().then(function () {
              var fn = firstName(apiUser.full_name);
              HG.flash(tr('auth.welcome_toast', 'Chào mừng trở lại, ' + fn + '!', { name: fn }), 'success');
              location.href = afterAuthUrl({ role: normRole });
            });
          }
        })
        .catch(function (err) {
          /* Nếu lỗi mạng (server chưa bật), fallback sang HG.login nội bộ; nếu lỗi 401/403 từ API thì báo lỗi */
          if (err && (err.status === 401 || err.status === 403)) {
            showAlert(f, err.message || tr('auth.err_wrong_cred', 'Email hoặc mật khẩu không đúng.'));
            return;
          }
          localLogin(err && err.status ? err : null);
        });
      return;
    }

    localLogin();
  });

  /* ---------- Đăng ký: chỉ tạo tài khoản trên Backend, KHÔNG tự đăng nhập ----------
     Thành công -> xóa form, chuyển sang tab Đăng nhập ngay trên trang (không tải lại), điền sẵn email.
     Thất bại   -> ở lại tab Đăng ký, báo lỗi rõ ràng (khung lỗi trên form + toast), mở lại nút bấm. */
  var SIGNUP_FIELD = { full_name: 'full_name', email: 'email', phone: 'phone', password: 'password', company_name: 'company_name', university: 'university' };

  function setSignupBusy(f, busy) {
    var btn = $('button[type="submit"]', f), label = btn && $('span', btn);
    if (!btn) return;
    btn.disabled = busy;
    btn.classList.toggle('is-loading', busy);
    btn.setAttribute('aria-busy', String(busy));
    if (label) {
      if (busy) { label.dataset.idleText = label.textContent; label.textContent = tr('auth.signup_creating', 'Đang tạo tài khoản…'); }
      else if (label.dataset.idleText) { label.textContent = label.dataset.idleText; delete label.dataset.idleText; }
    }
  }

  function signupErrorMessage(err) {
    if (!err) return tr('auth.err_signup_failed', 'Đăng ký không thành công. Vui lòng thử lại.');
    if (err.status === 409) return err.message || tr('auth.err_email_taken', 'Email này đã được đăng ký.');
    if (err.status === 429) return tr('auth.err_too_many', 'Bạn thao tác quá nhanh. Vui lòng đợi một lát rồi thử lại.');
    if (!err.status) return err.message || tr('auth.err_server_down', 'Không kết nối được máy chủ. Vui lòng kiểm tra Backend rồi thử lại.');
    return err.message ? String(err.message).replace(/Value error,\s*/gi, '') : tr('auth.err_signup_invalid', 'Thông tin đăng ký đã tồn tại hoặc không hợp lệ.');
  }

  /* Gắn lỗi vào đúng ô nhập: 409 -> email; 422 (Pydantic) -> theo loc của từng lỗi */
  function markSignupFieldErrors(f, err) {
    var first = null;
    function mark(name, msg) {
      var inp = f.elements[SIGNUP_FIELD[name]];
      if (inp && !inp.closest('[hidden]')) { setError(inp, msg); touched.add(inp); if (!first) first = inp; }
    }
    if (err && err.status === 409) mark('email', signupErrorMessage(err));
    var detail = err && err.data && err.data.detail;
    if (err && err.status === 422 && Array.isArray(detail)) {
      detail.forEach(function (d) {
        var loc = Array.isArray(d.loc) ? d.loc[d.loc.length - 1] : '';
        if (SIGNUP_FIELD[loc]) mark(loc, String(d.msg || '').replace(/^Value error,\s*/i, ''));
      });
    }
    /* Backend HourGlass trả lỗi 422 dạng { detail: "chuỗi", errors: ["email: ...", "phone: ..."] } */
    var errs = err && err.data && err.data.errors;
    if (err && err.status === 422 && Array.isArray(errs)) {
      errs.forEach(function (line) {
        var m = String(line || '').match(/^\s*(?:[\w]+\s*->\s*)*([\w]+)\s*:\s*(.+)$/);
        if (m && SIGNUP_FIELD[m[1]]) mark(m[1], m[2].replace(/^Value error,\s*/i, ''));
      });
    }
    return first;
  }

  function onSignupSuccess(f, email) {
    /* 1. Xóa sạch dữ liệu đã nhập */
    f.reset();
    $$('input', f).forEach(function (i) { setError(i, ''); touched.delete(i); });
    meter('');
    /* 2. Bỏ phiên cũ (nếu có) – đăng ký không đồng nghĩa đã đăng nhập */
    try { localStorage.removeItem('hg_session'); } catch (err) {}
    /* 3. Giữ nguyên tab Đăng ký, hiện banner + toast thành công (đều có nút OK) */
    var msg = tr('auth.signup_success_login', 'Đăng ký tài khoản thành công! Vui lòng đăng nhập để tiếp tục.');
    cancelSignupSwitch();
    state.signupDone = { msg: msg, email: email, timer: null, toast: null };
    render();
    if (HG.toast) state.signupDone.toast = HG.toast(msg, 'success', { onOk: goToSigninAfterSignup });
    var card = $('.auth-card');
    if (card && card.getBoundingClientRect().top < 0) card.scrollIntoView({ block: 'start', behavior: 'smooth' });
    /* 4. Sau đúng 2.5s (hoặc ngay khi bấm OK) chuyển sang tab Đăng nhập */
    state.signupDone.timer = setTimeout(goToSigninAfterSignup, 2500);
  }

  /* Hủy lượt chuyển tab đang chờ (VD: người dùng tự bấm sang tab khác) */
  function cancelSignupSwitch() {
    var p = state.signupDone;
    if (!p) return;
    clearTimeout(p.timer);
    state.signupDone = null;
  }

  function goToSigninAfterSignup() {
    var p = state.signupDone;
    if (!p) return;                         /* đã chuyển rồi (timer + OK cùng gọi) */
    clearTimeout(p.timer);
    state.signupDone = null;
    if (p.toast && typeof p.toast.close === 'function') p.toast.close();
    /* Chuyển sang tab Đăng nhập NGAY TRÊN TRANG, giữ nguyên vai trò đã chọn */
    state.mode = 'signin';
    state.notice = p.msg;
    render();
    /* Điền sẵn email vừa đăng ký, đưa con trỏ vào ô mật khẩu */
    var siEmail = $('#si-email'), siPw = $('#si-password');
    siEmail.value = p.email;
    siPw.value = '';
    siPw.focus();
  }

  $('#form-signup').addEventListener('submit', async function (e) {
    e.preventDefault();                     /* tuyệt đối không submit truyền thống / tải lại trang */
    var f = e.currentTarget;
    if (f.dataset.busy === '1') return;     /* chặn bấm liên tiếp khi request đang chạy */
    showAlert(f, '');
    if (!validateForm(f)) return;

    var payload = {
      role: state.role,
      full_name: f.full_name.value.trim(),
      email: f.email.value.trim().toLowerCase(),
      phone: f.phone.value.replace(/[\s.-]/g, ''),
      password: f.password.value,
      university: state.role === 'student' && f.university ? f.university.value.trim() : '',
      company_name: state.role === 'employer' && f.company_name ? f.company_name.value.trim() : ''
    };

    if (!window.HGApi || typeof window.HGApi.register !== 'function') {
      showAlert(f, tr('auth.err_server_down', 'Không kết nối được máy chủ. Vui lòng kiểm tra Backend rồi thử lại.'));
      return;
    }

    f.dataset.busy = '1';
    setSignupBusy(f, true);
    try {
      await window.HGApi.register(payload);
    } catch (err) {
      delete f.dataset.busy;
      setSignupBusy(f, false);
      var bad = markSignupFieldErrors(f, err);
      showAlert(f, signupErrorMessage(err));
      if (bad) bad.focus();
      return;
    }
    delete f.dataset.busy;
    setSignupBusy(f, false);
    onSignupSuccess(f, payload.email);
  });

  /* ---------- 7. Link Điều khoản / Chính sách trong dòng checkbox đồng ý ----------
     Link nằm trong <label> nên một số trình duyệt vẫn tick/bỏ tick checkbox khi bấm link.
     Chặn hành vi mặc định của label và tự mở trang ở tab mới (giữ nguyên dữ liệu form đang nhập). */
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('.check a[href]');
    if (!a) return;
    e.preventDefault();                       /* không kích hoạt checkbox của <label> */
    window.open(a.href, '_blank', 'noopener,noreferrer');
  });

  $('#form-signin').insertAdjacentHTML('beforeend', '<p class="admin-hint">' + HG.icon('shield', 14) + ' <span data-i18n="auth.admin_hint">' + tr('auth.admin_hint', 'Quản trị viên (Admin gốc hoặc tài khoản được cấp quyền) đăng nhập ở đây bằng email & mật khẩu được cấp, hệ thống sẽ tự chuyển tới không gian quản trị.') + '</span></p>');
  render();
  window.addEventListener('languageChanged', render);
})();
