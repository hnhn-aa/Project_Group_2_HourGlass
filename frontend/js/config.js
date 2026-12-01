/* =========================================================
   config.js – CẤU HÌNH MÔI TRƯỜNG FRONTEND (nạp ĐẦU TIÊN trong <head> mọi trang)
   ---------------------------------------------------------
   Quyết định địa chỉ Backend API (window.HG_CONFIG.apiBase) theo thứ tự ưu tiên:

     1. Tham số URL  ?api=<url>      – đổi nhanh khi demo / đổi link Cloudflare Tunnel, ngrok (được ghi nhớ
                                       trong trình duyệt). Chấp nhận cả tên miền trần: ?api=abc.trycloudflare.com
                     ?api=local      – dùng Backend trên máy này (http://127.0.0.1:8000)
                     ?api=reset      – xóa giá trị đã ghi nhớ, quay về mặc định
     2. Giá trị đã ghi nhớ           – localStorage "hg_api_base" (HGApi.setBaseUrl(url) cũng ghi vào đây)
     3. Môi trường LOCAL             – trang mở từ localhost / 127.0.0.1 / IP mạng LAN / file://
                                       -> http://<cùng host>:8000  (mặc định http://127.0.0.1:8000)
     4. Môi trường PRODUCTION        – mọi tên miền khác (vd: *.vercel.app) -> PRODUCTION_API_BASE
                                       ('/' = cùng tên miền với Frontend, dùng khi Backend phục vụ luôn
                                        Frontend hoặc khi cấu hình proxy rewrites trên Vercel)

   ► KHI DEPLOY: chỉ cần sửa hằng số PRODUCTION_API_BASE bên dưới thành URL HTTPS của Backend.
     Đổi link tunnel khi demo: mở  https://<frontend>.vercel.app/?api=<link-tunnel-mới>  một lần là xong.

   Tài nguyên tĩnh (avatar, ảnh tin, CV) – Backend lưu dạng tương đối "/uploads/...":
     HG_CONFIG.assetUrl(url)        -> URL hiển thị được, luôn ghép với API base hiện tại
     HG_CONFIG.toStoredUploadUrl(u) -> chuẩn hóa về "/uploads/..." (bỏ host cục bộ / tunnel cũ, đổi "\" -> "/")
     Nếu quên sửa (vẫn là URL mẫu), Frontend KHÔNG gọi API (HG_CONFIG.configured = false) mà
     chạy bằng dữ liệu đồng bộ gần nhất / dữ liệu mẫu, kèm cảnh báo trong console.
   ========================================================= */
(function (window) {
  'use strict';

  /* ── 1. CHỈNH Ở ĐÂY KHI DEPLOY ───────────────────────────────────────── */
  var PRODUCTION_API_BASE = 'https://hourglass-api.example.com';   // ← thay bằng URL Backend thật (HTTPS, không có "/" ở cuối)
  var LOCAL_API_PORT = 8000;                                       // cổng uvicorn khi chạy local
  /* ─────────────────────────────────────────────────────────────────────── */

  var STORAGE_KEY = 'hg_api_base';
  var PLACEHOLDER_HOST = 'hourglass-api.example.com';

  function clean(url) { return String(url || '').trim().replace(/\/+$/, ''); }
  function isValidUrl(url) { return /^https?:\/\/[^\s/]+/i.test(url); }

  /* Giá trị ghi đè (?api= / localStorage / setApiBase) phải là ORIGIN hợp lệ: scheme + tên miền/IP (+ cổng).
     Chặn giá trị rác (VD gõ nhầm "not a url") làm toàn bộ API "chết" cho tới khi ?api=reset. */
  function isValidOrigin(url) {
    return /^https?:\/\/(\[[0-9a-f:]+\]|[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*)(:\d{1,5})?$/i.test(String(url || ''));
  }

  /* Tên miền tunnel / nền tảng demo luôn có HTTPS -> tự nâng http:// lên https:// (tránh Mixed Content) */
  var TUNNEL_HOST_RE = /(^|\.)(trycloudflare\.com|ngrok-free\.app|ngrok-free\.dev|ngrok\.app|ngrok\.io|loca\.lt|onrender\.com|up\.railway\.app)$/i;
  function hostOf(url) { var m = String(url || '').match(/^https?:\/\/([^/:?#]+)/i); return m ? m[1].toLowerCase() : ''; }
  function isLoopbackHost(h) { return h === 'localhost' || h === '127.0.0.1' || h === '0.0.0.0' || h === '[::1]' || h === '::1'; }
  /* "abc.trycloudflare.com" -> "https://abc.trycloudflare.com"; "127.0.0.1:8000" -> "http://127.0.0.1:8000";
     bỏ đường dẫn thừa ("/docs", "/api"...) chỉ giữ origin của Backend */
  function normalizeApiInput(raw) {
    var u = clean(raw);
    if (!u) return '';
    if (!/^https?:\/\//i.test(u)) {
      var bare = u.replace(/^\/+/, '');
      var h = bare.split(/[/:?#]/)[0].toLowerCase();
      u = (isLoopbackHost(h) || /^(10|192\.168|172\.(1[6-9]|2\d|3[01]))\./.test(h) ? 'http://' : 'https://') + bare;
    }
    var m = u.match(/^(https?:\/\/[^/?#]+)/i);
    u = m ? m[1] : u;
    if (/^http:\/\//i.test(u) && TUNNEL_HOST_RE.test(hostOf(u))) u = 'https://' + u.slice(7);
    return clean(u);
  }
  function store(op, value) {
    try {
      if (op === 'get') return window.localStorage.getItem(STORAGE_KEY);
      if (op === 'set') window.localStorage.setItem(STORAGE_KEY, value);
      if (op === 'del') window.localStorage.removeItem(STORAGE_KEY);
    } catch (e) { /* chế độ ẩn danh / chặn storage: bỏ qua */ }
    return null;
  }

  var loc = window.location || {};
  var host = String(loc.hostname || '');
  var isLocalHost =
    loc.protocol === 'file:' || host === '' ||
    host === 'localhost' || host === '127.0.0.1' || host === '0.0.0.0' || host === '[::1]' || host === '::1' ||
    /\.local$/i.test(host) ||
    /^10\.\d+\.\d+\.\d+$/.test(host) || /^192\.168\.\d+\.\d+$/.test(host) || /^172\.(1[6-9]|2\d|3[01])\.\d+\.\d+$/.test(host);

  var ENV = isLocalHost ? 'local' : 'production';
  /* localhost / ::1 / 0.0.0.0 / file:// -> 127.0.0.1: khớp đúng địa chỉ uvicorn lắng nghe theo README
     (uvicorn --host 127.0.0.1), tránh trình duyệt thử IPv6 (::1) trước rồi mới lùi về IPv4.
     IP mạng LAN (192.168.x.x...) giữ nguyên để điện thoại cùng Wi-Fi gọi được Backend. */
  var LOOPBACK = { '': 1, 'localhost': 1, '127.0.0.1': 1, '0.0.0.0': 1, '[::1]': 1, '::1': 1 };
  var apiHost = (loc.protocol === 'file:' || LOOPBACK[host]) ? '127.0.0.1' : host;
  var LOCAL_API_BASE = 'http://' + apiHost + ':' + LOCAL_API_PORT;

  /* PRODUCTION_API_BASE: URL đầy đủ | '/' (cùng tên miền) | URL mẫu (chưa cấu hình) */
  var prodRaw = clean(PRODUCTION_API_BASE);
  var PROD_SAME_ORIGIN = prodRaw === '' && String(PRODUCTION_API_BASE).trim() === '/';
  var PROD_CONFIGURED = PROD_SAME_ORIGIN || (isValidUrl(prodRaw) && prodRaw.indexOf(PLACEHOLDER_HOST) === -1);
  var PROD_API_BASE = PROD_SAME_ORIGIN ? clean(loc.origin || '') : prodRaw;
  var DEFAULT_API_BASE = ENV === 'local' ? LOCAL_API_BASE : (PROD_CONFIGURED ? PROD_API_BASE : '');

  /* ?api=<url | tên miền> | ?api=local | ?api=reset : ghi đè nhanh, không cần sửa code
     (đổi link Cloudflare Tunnel / ngrok khi demo, thử bản Preview trên Vercel) */
  try {
    var q = new URLSearchParams(loc.search || '').get('api');
    if (q) {
      var ql = q.trim().toLowerCase();
      if (ql === 'reset' || ql === 'default') store('del');
      else if (ql === 'local' || ql === 'localhost') store('set', 'http://127.0.0.1:' + LOCAL_API_PORT);
      else if (isValidOrigin(normalizeApiInput(q))) store('set', normalizeApiInput(q));
      else if (window.console) console.warn('[HourGlass] Bỏ qua ?api= không hợp lệ:', q);
    }
  } catch (e) {}

  function resolve() {
    var saved = normalizeApiInput(store('get'));
    if (saved && isValidOrigin(saved)) return { url: saved, source: 'override', configured: true };
    return { url: DEFAULT_API_BASE, source: ENV, configured: ENV === 'local' || PROD_CONFIGURED };
  }

  var current = resolve();

  var HG_CONFIG = {
    env: ENV,                           // 'local' | 'production'
    apiBase: current.url,               // URL Backend đang dùng
    source: current.source,             // 'local' | 'production' | 'override'
    configured: current.configured,     // false = bản deploy chưa khai báo URL Backend -> api.js không gọi mạng
    localApiBase: LOCAL_API_BASE,
    productionApiBase: PROD_API_BASE,
    getApiBase: function () { return HG_CONFIG.apiBase; },
    /* Ghi đè URL Backend (lưu trong trình duyệt). Truyền rỗng để quay về mặc định. */
    setApiBase: function (url) {
      var u = normalizeApiInput(url);
      if (u && !isValidOrigin(u)) throw new Error('URL Backend không hợp lệ: ' + url);
      if (u) store('set', u); else store('del');
      var r = resolve();
      HG_CONFIG.apiBase = r.url; HG_CONFIG.source = r.source; HG_CONFIG.configured = r.configured;
      return HG_CONFIG.apiBase;
    },
    resetApiBase: function () { return HG_CONFIG.setApiBase(''); },
    normalizeApiInput: normalizeApiInput,
    toStoredUploadUrl: toStoredUploadUrl,
    assetUrl: assetUrl
  };
  window.HG_CONFIG = HG_CONFIG;

  /* ── Tài nguyên tĩnh do Backend phục vụ tại /uploads (avatar, logo, ảnh tin, CV) ──
     DB lưu đường dẫn TƯƠNG ĐỐI "/uploads/..." -> đổi máy / đổi link tunnel không làm chết ảnh & file. */
  function isOwnBackendHost(h) {
    if (!h) return false;
    return isLoopbackHost(h) || TUNNEL_HOST_RE.test(h) || h === hostOf(HG_CONFIG.apiBase) ||
      /^(10|192\.168|172\.(1[6-9]|2\d|3[01]))\./.test(h);
  }
  /* Chuẩn hóa để LƯU: "/uploads/..." (null nếu rỗng / data: / blob:) */
  function toStoredUploadUrl(url) {
    if (!url || typeof url !== 'string') return null;
    var u = url.trim();
    if (!u || /^(data|blob):/i.test(u)) return null;
    if (/^https?:\/\//i.test(u)) {
      var path = u.replace(/^https?:\/\/[^/]+/i, '');
      /* URL tuyệt đối trỏ về chính Backend (127.0.0.1, link tunnel cũ/mới...) -> bỏ phần host */
      return path.indexOf('/uploads/') === 0 && isOwnBackendHost(hostOf(u)) ? path : u;
    }
    u = u.replace(/\\/g, '/');                               /* đường dẫn kiểu Windows */
    var at = u.toLowerCase().indexOf('/uploads/');
    if (at > 0) u = u.slice(at);                               /* C:/.../backend/uploads/x -> /uploads/x */
    if (u.indexOf('uploads/') === 0) u = '/' + u;
    return u.replace(/\/{2,}/g, '/');
  }
  /* URL để HIỂN THỊ / TẢI: "/uploads/..." -> <API base>/uploads/...; URL ngoài giữ nguyên; rác -> '' */
  function assetUrl(url) {
    if (!url || typeof url !== 'string') return '';
    var u = url.trim();
    if (!u) return '';
    if (/^(data:image\/|blob:)/i.test(u)) return u;
    var stored = toStoredUploadUrl(u);
    if (stored && stored.indexOf('/uploads/') === 0) return clean(HG_CONFIG.apiBase || '') + stored;
    if (/^https?:\/\//i.test(u)) return u;
    return '';
  }

  /* Cảnh báo cấu hình sai thường gặp khi deploy */
  if (window.console) {
    if (!HG_CONFIG.configured) {
      console.warn('[HourGlass] Chưa cấu hình PRODUCTION_API_BASE trong frontend/js/config.js – Frontend chưa gọi Backend thật (đang dùng dữ liệu đồng bộ gần nhất / dữ liệu mẫu). Thử nhanh: thêm ?api=https://<backend> vào URL.');
    }
    if (loc.protocol === 'https:' && /^http:\/\//i.test(HG_CONFIG.apiBase) && !isLoopbackHost(hostOf(HG_CONFIG.apiBase))) {
      console.warn('[HourGlass] Trang chạy HTTPS nhưng Backend là HTTP (' + HG_CONFIG.apiBase + '): trình duyệt sẽ chặn (mixed content). Hãy dùng Backend HTTPS, VD mở lại trang với ?api=https://<link-tunnel>.');
    }
    console.info('[HourGlass] API base: ' + (HG_CONFIG.apiBase || '(chưa cấu hình)') + ' · nguồn: ' + HG_CONFIG.source);
  }
})(window);
