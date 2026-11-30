/* Ô "Trường đại học / Cao đẳng" dạng Combobox: gợi ý + tìm kiếm không dấu, VẪN cho phép tự gõ tên trường bất kỳ.
   - Gắn vào mọi <input data-combobox="university"> (student.html: #prof-uni · auth.html: #su-uni).
   - KHÔNG bọc lại thẻ input, không đổi id / name / style: danh sách gợi ý là <ul> định vị tuyệt đối bên trong
     khung cha của input (.profile-field / .field). Giá trị gửi lên Backend vẫn là chuỗi trong input.value.
   - Chọn 1 trường -> điền tên đầy đủ + phát sự kiện input & change (form hồ sơ nhận biết "đã sửa").
   - Bàn phím: ↑/↓ di chuyển · Enter chọn (không gửi form khi danh sách đang mở) · Esc / Tab / bấm ra ngoài để đóng. */
(function () {
  'use strict';
  var HG = window.HG = window.HG || {};

  /* ── Danh sách trường (tên hiển thị kèm tên viết tắt; aliases = từ khóa tìm kiếm thêm) ── */
  var UNIVERSITIES = [
    /* Hà Nội */
    ['Học viện Công nghệ Bưu chính Viễn thông (PTIT)', 'buu dien, posts and telecommunications'],
    ['Đại học Bách khoa Hà Nội (HUST)', 'bkhn, bach khoa'],
    ['Đại học Quốc gia Hà Nội - Trường Đại học Công nghệ (UET)', 'dhqghn, vnu, cong nghe'],
    ['Đại học Quốc gia Hà Nội - Trường Đại học Khoa học Tự nhiên (HUS)', 'dhqghn, vnu, khtn'],
    ['Đại học Quốc gia Hà Nội - Trường Đại học Khoa học Xã hội và Nhân văn (USSH)', 'dhqghn, vnu, nhan van'],
    ['Đại học Quốc gia Hà Nội - Trường Đại học Ngoại ngữ (ULIS)', 'dhqghn, vnu, ngoai ngu'],
    ['Đại học Quốc gia Hà Nội - Trường Đại học Kinh tế (UEB)', 'dhqghn, vnu'],
    ['Đại học Kinh tế Quốc dân (NEU)', 'ktqd, kinh te quoc dan'],
    ['Đại học FPT', 'fu, fpt university'],
    ['Đại học Công nghiệp Hà Nội (HaUI)', 'dhcn, cong nghiep'],
    ['Học viện Tài chính (AOF)', 'hvtc'],
    ['Học viện Ngân hàng (BA)', 'hvnh, banking academy'],
    ['Đại học Thương mại (TMU)', 'dhtm'],
    ['Đại học Giao thông Vận tải (UTC)', 'gtvt, giao thong'],
    ['Đại học Xây dựng Hà Nội (HUCE)', 'dhxd, xay dung'],
    ['Đại học Sư phạm Hà Nội (HNUE)', 'dhsp, su pham'],
    ['Đại học Ngoại thương (FTU)', 'ngoai thuong'],
    ['Học viện Báo chí và Tuyên truyền (AJC)', 'bao chi'],
    ['Đại học Thủy lợi (TLU)', 'thuy loi'],
    ['Đại học Mỏ - Địa chất (HUMG)', 'mo dia chat'],
    ['Đại học Hà Nội (HANU)', 'hanu'],
    ['Đại học Luật Hà Nội (HLU)', 'luat'],
    ['Đại học Y Hà Nội (HMU)', 'y khoa'],
    ['Đại học Dược Hà Nội (HUP)', 'duoc'],
    ['Học viện Ngoại giao (DAV)', 'ngoai giao'],
    ['Học viện Kỹ thuật Mật mã (KMA)', 'mat ma'],
    ['Học viện Nông nghiệp Việt Nam (VNUA)', 'nong nghiep'],
    ['Học viện Hành chính Quốc gia (NAPA)', 'hanh chinh'],
    ['Học viện Chính sách và Phát triển (APD)', 'chinh sach'],
    ['Đại học Mở Hà Nội (HOU)', 'mo ha noi'],
    ['Đại học Điện lực (EPU)', 'dien luc'],
    ['Đại học Kiến trúc Hà Nội (HAU)', 'kien truc'],
    ['Đại học Văn hóa Hà Nội (HUC)', 'van hoa'],
    ['Đại học Thăng Long (TLU)', 'thang long'],
    ['Đại học Phenikaa', 'phenikaa'],
    ['Cao đẳng FPT Polytechnic', 'fpoly, poly, cao dang'],
    /* TP. Hồ Chí Minh */
    ['Đại học Bách khoa TP.HCM (HCMUT)', 'dhqg hcm, bach khoa, bk, ho chi minh, sai gon'],
    ['Đại học Khoa học Tự nhiên TP.HCM (HCMUS)', 'dhqg hcm, khtn, ho chi minh'],
    ['Đại học Công nghệ Thông tin TP.HCM (UIT)', 'dhqg hcm, cntt, ho chi minh'],
    ['Đại học Khoa học Xã hội và Nhân văn TP.HCM (USSH)', 'dhqg hcm, nhan van, ho chi minh'],
    ['Đại học Kinh tế - Luật TP.HCM (UEL)', 'dhqg hcm, kinh te luat, ho chi minh'],
    ['Đại học Quốc tế - ĐHQG TP.HCM (IU)', 'international university, ho chi minh'],
    ['Đại học Kinh tế TP.HCM (UEH)', 'kinh te, ho chi minh'],
    ['Đại học Tôn Đức Thắng (TDTU)', 'ton duc thang, ho chi minh'],
    ['Đại học Sư phạm Kỹ thuật TP.HCM (HCMUTE)', 'spkt, ho chi minh'],
    ['Đại học Sư phạm TP.HCM (HCMUE)', 'su pham, ho chi minh'],
    ['Đại học Công nghiệp TP.HCM (IUH)', 'cong nghiep, ho chi minh'],
    ['Đại học Ngân hàng TP.HCM (HUB)', 'ngan hang, ho chi minh'],
    ['Đại học Văn Lang (VLU)', 'van lang, ho chi minh'],
    ['Đại học RMIT Việt Nam (RMIT)', 'rmit, ho chi minh'],
    /* Miền Trung */
    ['Đại học Bách khoa - Đại học Đà Nẵng (DUT)', 'bach khoa da nang, bkdn'],
    ['Đại học Duy Tân (DTU)', 'duy tan, da nang']
  ];
  HG.UNIVERSITIES = UNIVERSITIES.map(function (u) { return u[0]; });

  /* ── Chuẩn hóa tiếng Việt: chữ thường, bỏ dấu, đ -> d, ký tự khác chữ/số -> khoảng trắng.
     Giữ đúng 1 ký tự đầu ra cho mỗi ký tự đầu vào (dạng NFC) để ánh xạ vị trí khi bôi đậm. ── */
  function foldChar(ch) {
    var c = ch.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
    if (c === 'đ') c = 'd';
    return /^[a-z0-9]$/.test(c) ? c : ' ';
  }
  function fold(str) {
    var s = String(str || '').normalize('NFC'), out = '';
    for (var i = 0; i < s.length; i++) out += foldChar(s.charAt(i));
    return out;
  }
  function squash(str) { return fold(str).replace(/\s+/g, ' ').trim(); }

  var INDEX = UNIVERSITIES.map(function (u, i) {
    var name = u[0].normalize('NFC');
    return { name: name, order: i, folded: fold(name), hay: ' ' + squash(name + ' ' + u[1]) + ' ' };
  });

  function search(query) {
    var q = squash(query);
    if (!q) return INDEX.slice();
    var tokens = q.split(' ');
    var hits = INDEX.filter(function (it) {
      return tokens.every(function (t) { return it.hay.indexOf(t) !== -1; });
    });
    /* Xếp hạng: khớp đầu tên > khớp đầu một từ > khớp ở giữa; còn lại giữ thứ tự danh sách */
    function score(it) {
      var n = ' ' + squash(it.name);
      if (n.indexOf(' ' + q) === 0) return 0;
      if (n.indexOf(' ' + q) !== -1) return 1;
      if (tokens.every(function (t) { return n.indexOf(' ' + t) !== -1; })) return 2;
      return 3;
    }
    return hits.map(function (it) { return { it: it, s: score(it) }; })
      .sort(function (a, b) { return a.s - b.s || a.it.order - b.it.order; })
      .map(function (x) { return x.it; });
  }

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; });
  }
  /* Bôi đậm mọi đoạn khớp từ khóa (so khớp trên chuỗi đã bỏ dấu, hiển thị trên tên gốc có dấu) */
  function highlight(it, query) {
    var tokens = squash(query).split(' ').filter(Boolean);
    if (!tokens.length) return esc(it.name);
    var mark = new Array(it.name.length).fill(false);
    tokens.forEach(function (t) {
      var from = 0, at;
      while ((at = it.folded.indexOf(t, from)) !== -1) {
        for (var k = at; k < at + t.length; k++) mark[k] = true;
        from = at + t.length;
      }
    });
    var html = '', open = false;
    for (var i = 0; i < it.name.length; i++) {
      if (mark[i] && !open) { html += '<mark>'; open = true; }
      if (!mark[i] && open) { html += '</mark>'; open = false; }
      html += esc(it.name.charAt(i));
    }
    return html + (open ? '</mark>' : '');
  }

  function tr(k, fb, p) {
    if (typeof window.t !== 'function') return fb;
    var v = window.t(k, p);
    return v && v !== k ? v : fb;
  }

  var uid = 0;
  function attach(input) {
    if (!input || input.dataset.comboReady) return;
    input.dataset.comboReady = '1';
    var host = input.parentElement;
    host.classList.add('hg-combo-host');
    var listId = 'hg-combo-list-' + (++uid);
    var list = document.createElement('ul');
    list.className = 'hg-combo-list';
    list.id = listId;
    list.setAttribute('role', 'listbox');
    list.hidden = true;
    host.appendChild(list);

    input.setAttribute('role', 'combobox');
    input.setAttribute('aria-autocomplete', 'list');
    input.setAttribute('aria-expanded', 'false');
    input.setAttribute('aria-controls', listId);
    input.setAttribute('autocomplete', 'off');
    var lbl = input.id && document.querySelector('label[for="' + input.id + '"]');
    if (lbl) list.setAttribute('aria-label', lbl.textContent.replace(/\s+/g, ' ').trim());

    var options = [], active = -1;

    function place() {
      /* Đặt ngay dưới ô input, rộng bằng ô input (khung cha có thể chứa thêm nhãn / thông báo lỗi).
         Ô nhập nằm sát mép dưới màn hình và phía trên rộng hơn -> lật danh sách lên trên ô nhập. */
      list.style.left = input.offsetLeft + 'px';
      list.style.width = input.offsetWidth + 'px';
      var ir = input.getBoundingClientRect(), h = list.offsetHeight;
      var below = window.innerHeight - ir.bottom - 8, above = ir.top - 8;
      var up = h > below && above > below;
      list.classList.toggle('is-above', up);
      list.style.top = (up ? input.offsetTop - h - 6 : input.offsetTop + input.offsetHeight + 6) + 'px';
    }
    function isOpen() { return !list.hidden; }
    function setActive(i, scroll) {
      if (active >= 0 && options[active]) options[active].el.classList.remove('is-active');
      active = i;
      if (active >= 0 && options[active]) {
        var el = options[active].el;
        el.classList.add('is-active');
        input.setAttribute('aria-activedescendant', el.id);
        if (scroll) {
          var top = el.offsetTop, bottom = top + el.offsetHeight;
          if (top < list.scrollTop) list.scrollTop = top;
          else if (bottom > list.scrollTop + list.clientHeight) list.scrollTop = bottom - list.clientHeight;
        }
      } else {
        input.removeAttribute('aria-activedescendant');
      }
    }
    /* filter = false: mở bằng click/focus -> hiện TOÀN BỘ danh sách (giá trị đang có được tô sáng);
       filter = true : người dùng đang gõ -> lọc theo nội dung ô nhập */
    function render(filter) {
      var q = filter ? input.value.replace(/\s+/g, ' ').trim() : '';
      var hits = search(q);
      options = hits.map(function (it) { return { value: it.name, html: highlight(it, q) }; });
      /* Dòng cuối: dùng nguyên văn tên vừa gõ (khi chưa trùng khớp 100% một trường trong danh sách) */
      var exact = q && hits.some(function (it) { return squash(it.name) === squash(q); });
      if (q && !exact) {
        options.push({
          value: q, custom: true,
          html: esc(tr('common.uni_use_custom', 'Sử dụng: "' + q + '"', { value: '\u0000' })).replace('\u0000', '<b>' + esc(q) + '</b>')
        });
      }
      list.innerHTML = '';
      options.forEach(function (o, i) {
        var li = document.createElement('li');
        li.id = listId + '-opt-' + i;
        li.className = 'hg-combo-option' + (o.custom ? ' is-custom' : '');
        li.setAttribute('role', 'option');
        li.innerHTML = o.html;
        li.addEventListener('mousedown', function (e) { e.preventDefault(); });   /* giữ focus ở ô input */
        li.addEventListener('click', function () { choose(i); });
        li.addEventListener('mousemove', function () { if (active !== i) setActive(i, false); });
        list.appendChild(li);
        o.el = li;
      });
      active = -1;
      input.removeAttribute('aria-activedescendant');
      list.scrollTop = 0;
      return options.length;
    }
    function open(filter) {
      if (input.disabled || input.readOnly) return;
      if (!render(filter)) { close(); return; }
      list.hidden = false;                  /* hiện trước để đo chiều cao thật rồi mới đặt vị trí */
      place();
      input.setAttribute('aria-expanded', 'true');
      if (!filter) {
        var cur = squash(input.value), at = -1;
        options.forEach(function (o, i) { if (at < 0 && cur && squash(o.value) === cur) at = i; });
        if (at >= 0) setActive(at, true);
      }
    }
    function close() {
      if (!isOpen()) return;
      list.hidden = true;
      input.setAttribute('aria-expanded', 'false');
      setActive(-1);
    }
    function choose(i) {
      var o = options[i];
      if (!o) return;
      close();
      if (input.value !== o.value) {
        input.value = o.value;
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.dispatchEvent(new Event('change', { bubbles: true }));
      }
      suppressOpen = true;                  /* đưa focus về ô nhập nhưng không mở lại danh sách */
      input.focus();
      suppressOpen = false;
    }

    var suppressOpen = false;
    input.addEventListener('focus', function () { if (!suppressOpen) open(); });
    input.addEventListener('click', function () { if (!isOpen()) open(); });
    input.addEventListener('input', function (e) {
      if (!e.isTrusted) return;            /* sự kiện do choose() phát ra -> không mở lại danh sách */
      open(true);
    });
    input.addEventListener('keydown', function (e) {
      if (e.isComposing) return;            /* đang gõ bộ gõ tiếng Việt (IME) */
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        if (!isOpen()) { open(); if (!isOpen() || active >= 0) return; }   /* vừa mở: đứng ở trường đang chọn */
        var n = options.length;
        setActive(e.key === 'ArrowDown' ? (active + 1) % n : (active <= 0 ? n - 1 : active - 1), true);
      } else if (e.key === 'Enter') {
        if (!isOpen()) return;              /* danh sách đóng -> Enter hoạt động như cũ */
        e.preventDefault();                 /* không gửi form / không tải lại trang khi đang chọn */
        if (active >= 0) choose(active); else close();
      } else if (e.key === 'Escape') {
        if (!isOpen()) return;
        e.preventDefault();
        e.stopPropagation();                /* chỉ đóng danh sách, không đóng modal / ngăn kéo bên ngoài */
        close();
      } else if (e.key === 'Tab') {
        close();
      }
    });
    input.addEventListener('blur', function () { setTimeout(function () { if (document.activeElement !== input) close(); }, 0); });
    document.addEventListener('mousedown', function (e) { if (isOpen() && !host.contains(e.target)) close(); });
    window.addEventListener('resize', function () { if (isOpen()) place(); });
    window.addEventListener('languageChanged', function () { if (isOpen()) render(true); });

  }

  HG.attachUniversityCombobox = attach;
  HG.searchUniversities = function (q) { return search(q).map(function (it) { return it.name; }); };

  function init() {
    Array.prototype.forEach.call(document.querySelectorAll('input[data-combobox="university"]'), attach);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
