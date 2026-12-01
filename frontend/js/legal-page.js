/* =========================================================
   legal-page.js – Tương tác cho terms.html & privacy.html
   - Mục lục: tô sáng mục đang đọc khi cuộn (scroll-spy), bấm để cuộn mượt
     (html { scroll-behavior: smooth } + .lp-section { scroll-margin-top }).
   - Mobile (≤900px): mục lục thu gọn, hiện tên mục hiện tại + nút Xem/Ẩn.
   - Nút "lên đầu trang".
   - Song ngữ: mọi chữ dùng data-i18n / data-i18n-html (key lp.* trong locales);
     file này chỉ cập nhật aria-label và nhãn Xem/Ẩn của mục lục theo ngôn ngữ.
   Chỉ nạp trên 2 trang pháp lý; không phụ thuộc và không sửa các script khác.
   ========================================================= */
(function () {
  'use strict';
  var page = document.querySelector('.lp-page');
  if (!page) return;

  var toc = document.getElementById('lp-toc');
  var toggle = document.getElementById('lp-toc-toggle');
  var current = document.getElementById('lp-toc-current');
  var topBtn = document.getElementById('lp-top');
  var links = Array.prototype.slice.call(toc.querySelectorAll('ol a[href^="#"]'));
  var sections = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); });
  var mobileMq = window.matchMedia('(max-width: 900px)');

  /* Dịch theo key lp.ui.* (js/locales); thiếu key thì dùng câu dự phòng tiếng Việt */
  function tr(k, fb) { var v = typeof window.t === 'function' ? window.t(k) : fb; return (v == null || v === k) ? fb : v; }
  function textOf(el) { return (el && el.textContent) || ''; }

  /* ---------- Ngôn ngữ: nhãn trợ năng (tiêu đề & nội dung do i18n.js dịch qua data-i18n) ---------- */
  function applyLang() {
    toc.setAttribute('aria-label', tr('lp.ui.toc', 'Mục lục'));
    var nav = document.querySelector('.lp-switchbar'); if (nav) nav.setAttribute('aria-label', tr('lp.ui.nav', 'Văn bản pháp lý'));
    if (topBtn) topBtn.setAttribute('aria-label', tr('lp.ui.top', 'Lên đầu trang'));
    setOpen(toc.classList.contains('is-open'));
    updateActive(true);
  }

  /* ---------- Mục lục gập/mở trên mobile ---------- */
  function setOpen(open) {
    toc.classList.toggle('is-open', open);
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? tr('lp.ui.hide_toc', 'Ẩn mục lục') : tr('lp.ui.show_toc', 'Xem mục lục'));
    /* đổi luôn key của nhãn để lần dịch lại kế tiếp (đổi ngôn ngữ) vẫn đúng trạng thái */
    var label = toggle.querySelector('[data-i18n]');
    if (label) {
      var k = open ? 'lp.ui.hide' : 'lp.ui.show';
      label.setAttribute('data-i18n', k);
      label.textContent = tr(k, open ? 'Ẩn' : 'Xem');
    }
  }
  toggle.addEventListener('click', function () { setOpen(!toc.classList.contains('is-open')); });

  /* Mobile: mục lục dính dưới header -> tự tính độ lệch (header + thẻ mục lục) rồi cuộn mượt.
     Desktop: để trình duyệt xử lý anchor (scroll-behavior: smooth + scroll-margin-top). */
  links.forEach(function (a) {
    a.addEventListener('click', function (e) {
      if (!mobileMq.matches) return;
      var target = document.getElementById(a.getAttribute('href').slice(1));
      if (!target) return;
      e.preventDefault();
      setOpen(false);                             // thu gọn sau khi chọn mục
      var h = document.querySelector('.site-header');
      var y = target.getBoundingClientRect().top + window.scrollY - ((h ? h.offsetHeight : 65) + toc.offsetHeight + 16);
      window.scrollTo({ top: Math.max(0, y), behavior: 'smooth' });
      history.replaceState(null, '', '#' + target.id);
    });
  });
  /* Bấm ra ngoài thì đóng dropdown mục lục */
  document.addEventListener('click', function (e) {
    if (toc.classList.contains('is-open') && !toc.contains(e.target)) setOpen(false);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && toc.classList.contains('is-open')) { setOpen(false); toggle.focus(); }
  });

  /* ---------- Scroll-spy ---------- */
  var activeIdx = -1, ticking = false;
  function offset() {
    var h = document.querySelector('.site-header');
    var extra = mobileMq.matches ? toc.offsetHeight + 24 : 32;
    return (h ? h.offsetHeight : 76) + extra;
  }
  function updateActive(force) {
    var y = offset(), idx = 0;
    for (var i = 0; i < sections.length; i++) {
      if (sections[i] && sections[i].getBoundingClientRect().top - y <= 1) idx = i;
    }
    /* cuộn chạm đáy trang -> chọn mục cuối */
    if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) idx = sections.length - 1;
    if (idx !== activeIdx || force) {
      activeIdx = idx;
      links.forEach(function (a, i) {
        var on = i === idx;
        a.classList.toggle('is-active', on);
        if (on) a.setAttribute('aria-current', 'location'); else a.removeAttribute('aria-current');
      });
      if (current) current.textContent = String(idx + 1).padStart(2, '0') + ' · ' + textOf(links[idx]).trim();
      /* giữ mục đang đọc trong tầm nhìn của cột mục lục (desktop) */
      var act = links[idx];
      if (act && !mobileMq.matches && toc.scrollHeight > toc.clientHeight) {
        var r = act.getBoundingClientRect(), tr = toc.getBoundingClientRect();
        if (r.top < tr.top + 40 || r.bottom > tr.bottom - 20) toc.scrollTop += r.top - tr.top - toc.clientHeight / 2;
      }
    }
    if (topBtn) topBtn.classList.toggle('is-visible', window.scrollY > 600);
  }
  window.addEventListener('scroll', function () {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () { ticking = false; updateActive(false); });
  }, { passive: true });
  window.addEventListener('resize', function () { if (!mobileMq.matches) setOpen(false); updateActive(true); });

  if (topBtn) topBtn.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: 'smooth' });
    var h1 = page.querySelector('h1'); if (h1) { h1.setAttribute('tabindex', '-1'); h1.focus({ preventScroll: true }); }
  });

  window.addEventListener('languageChanged', applyLang);
  applyLang();
  /* i18n.js dịch trang khi DOM sẵn sàng (sau file này) -> chạy lại để nhãn mục hiện tại & aria-label đúng ngôn ngữ đã lưu */
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', applyLang);
  window.addEventListener('load', applyLang);
})();
