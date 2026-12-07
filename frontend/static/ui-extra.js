/* ui-extra.js – đồng hồ SLA trực tiếp, chuông thông báo, thanh tiến trình và hiệu ứng khi gửi/đóng phiếu.
   Mọi hiệu ứng chỉ chạy một lần khi có sự kiện; bỏ qua nếu hệ điều hành bật "giảm chuyển động". */
(function () {
  "use strict";
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (sel) { return document.querySelector(sel); };
  var $$ = function (sel) { return Array.prototype.slice.call(document.querySelectorAll(sel)); };

  /* 1. Đồng hồ SLA chạy trực tiếp: nhãn trong bảng (30 giây/lần) và vòng tròn ở trang chi tiết (mỗi giây) */
  function fmtShort(mins) {
    mins = Math.abs(Math.floor(mins));
    var d = Math.floor(mins / 1440), h = Math.floor((mins % 1440) / 60), m = mins % 60;
    if (d > 0) return h ? d + " ngày " + h + " giờ" : d + " ngày";
    if (h > 0) return m ? h + " giờ " + m + " phút" : h + " giờ";
    return Math.max(1, m) + " phút";
  }
  function slaState(due, start, now) {
    var total = Math.max(1, due - start), left = due - now;
    if (left < 0) return { css: "sla-breach", color: "var(--danger)", pct: 0, left: left };
    var warn = left <= Math.max(3600e3, total * 0.25);
    return { css: warn ? "sla-warn" : "sla-ok", color: warn ? "var(--warn)" : "var(--ok)", pct: left / total, left: left };
  }
  var pills = $$(".sla[data-due]"), clock = $(".sla-clock[data-due]");
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function tick() {
    var now = Date.now();
    pills.forEach(function (el) {
      var st = slaState(Date.parse(el.dataset.due), Date.parse(el.dataset.start), now);
      el.classList.remove("sla-ok", "sla-warn", "sla-breach");
      el.classList.add(st.css);
      var t = el.querySelector(".t");
      if (t) t.textContent = (st.left < 0 ? "Quá hạn " : "Còn ") + fmtShort(st.left / 60000);
    });
    if (clock) {
      var st = slaState(Date.parse(clock.dataset.due), Date.parse(clock.dataset.start), now);
      var s = Math.floor(Math.abs(st.left) / 1000);
      var hh = Math.floor(s / 3600), mm = Math.floor((s % 3600) / 60), ss = s % 60;
      var val = clock.querySelector(".val"), C = 2 * Math.PI * 38;
      clock.style.setProperty("--ring", st.color);
      val.style.strokeDasharray = C;
      val.style.strokeDashoffset = C * (1 - (st.left < 0 ? 1 : st.pct));
      clock.querySelector(".mid b").textContent = (st.left < 0 ? "-" : "") + hh + ":" + pad(mm) + ":" + pad(ss);
      clock.querySelector(".mid small").textContent = st.left < 0 ? "quá hạn" : "còn lại";
      clock.querySelector(".lbl b").textContent =
        st.left < 0 ? "Đã quá hạn SLA" : (st.css === "sla-warn" ? "Sắp hết hạn SLA" : "Trong hạn SLA");
    }
  }
  if (pills.length || clock) { tick(); setInterval(tick, clock ? 1000 : 30000); }

  /* 2. Chuông lắc MỘT lần khi số thông báo chưa đọc tăng so với lần xem trước */
  var badge = $(".side .notif-badge");
  var cur = badge ? parseInt(badge.textContent, 10) || 0 : 0, prev = 0;
  try { prev = parseInt(localStorage.getItem("hd_unread") || "0", 10); localStorage.setItem("hd_unread", String(cur)); } catch (e) { prev = cur; }
  if (badge && cur > prev && !reduce) badge.closest("a").classList.add("bell-ring");

  /* 3. Thanh tiến trình: các đoạn nối chạy dài ra sau khi tải trang */
  var stepper = $(".stepper");
  if (stepper) requestAnimationFrame(function () { requestAnimationFrame(function () { stepper.classList.add("go"); }); });

  /* 4. Gửi phiếu thành công: dấu ✓ được vẽ từng nét */
  function successPop(code) {
    var el = document.createElement("div");
    el.className = "success-pop";
    el.setAttribute("role", "status");
    el.innerHTML = '<div class="success-card"><svg viewBox="0 0 84 84" aria-hidden="true"><circle class="c" cx="42" cy="42" r="37"/>' +
      '<path class="k" d="M26 43 L37 54 L59 31"/></svg><h5>Đã gửi phiếu thành công</h5><div class="code"></div>' +
      '<p>Bộ phận IT đã nhận được yêu cầu của bạn.</p></div>';
    el.querySelector(".code").textContent = code || "";
    document.body.appendChild(el);
    var closed = false;
    function done() { if (closed) return; closed = true; el.classList.add("out"); setTimeout(function () { el.remove(); }, 300); }
    el.addEventListener("click", done);
    setTimeout(done, 2200);
  }

  /* 5. Đóng phiếu: pháo giấy bắn từ hai bên, tự biến mất sau khoảng 2,5 giây */
  function confetti() {
    if (reduce) return;
    var cv = document.createElement("canvas");
    cv.className = "confetti-canvas";
    cv.setAttribute("aria-hidden", "true");
    document.body.appendChild(cv);
    var ctx = cv.getContext("2d"), W = cv.width = window.innerWidth, H = cv.height = window.innerHeight;
    var colors = ["#4F46E5", "#818CF8", "#F472B6", "#F59E0B", "#16A34A", "#A78BFA", "#F43F5E"], parts = [];
    for (var i = 0; i < 160; i++) {
      var left = i % 2 === 0;
      parts.push({
        x: left ? 0 : W, y: H * 0.7,
        vx: (left ? 1 : -1) * (4 + Math.random() * 8), vy: -(9 + Math.random() * 9),
        w: 6 + Math.random() * 6, h: 8 + Math.random() * 8,
        r: Math.random() * 6, vr: (Math.random() - 0.5) * 0.4, c: colors[i % colors.length]
      });
    }
    var t0 = performance.now();
    function frame(t) {
      var k = (t - t0) / 2600;
      ctx.clearRect(0, 0, W, H);
      parts.forEach(function (p) {
        p.vy += 0.32; p.vx *= 0.99; p.x += p.vx; p.y += p.vy; p.r += p.vr;
        ctx.save();
        ctx.globalAlpha = Math.max(0, 1 - k);
        ctx.translate(p.x, p.y); ctx.rotate(p.r);
        ctx.fillStyle = p.c;
        ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h * Math.abs(Math.cos(p.r)));
        ctx.restore();
      });
      if (k < 1) requestAnimationFrame(frame); else cv.remove();
    }
    requestAnimationFrame(frame);
  }

  /* 6. Hộp tìm nhanh: đưa con trỏ vào ô nhập khi mở; phím tắt Ctrl+K mở hộp, "/" nhảy tới ô tìm kiếm của trang */
  var finder = document.getElementById("cmdk");
  if (finder && window.bootstrap) {
    finder.addEventListener("shown.bs.modal", function () { var i = finder.querySelector("input"); i.value = ""; i.focus(); });
    document.addEventListener("keydown", function (e) {
      var typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target && e.target.tagName) || "");
      if ((e.ctrlKey || e.metaKey) && (e.key || "").toLowerCase() === "k") {
        e.preventDefault();
        bootstrap.Modal.getOrCreateInstance(finder).show();
      } else if (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) {
        var box = document.querySelector('.main input[name="q"]');
        if (box) { e.preventDefault(); box.focus(); box.select(); }
      }
    });
  }

  /* 7. Thu gọn / mở rộng thanh bên – nhớ lựa chọn cho lần sau; khi thu gọn, rê chuột vào biểu tượng sẽ thấy tên mục */
  var miniBtn = document.getElementById("sideMini"), root = document.documentElement;
  function syncMini() {
    var on = root.classList.contains("side-mini");
    if (miniBtn) {
      miniBtn.setAttribute("aria-pressed", on ? "true" : "false");
      miniBtn.setAttribute("aria-label", on ? "Mở rộng thanh điều hướng" : "Thu gọn thanh điều hướng");
    }
    $$(".side a.nl").forEach(function (a) {
      var t = a.querySelector(".nl-t");
      if (on && t) a.setAttribute("title", t.textContent.trim()); else a.removeAttribute("title");
    });
  }
  function toggleMini() {
    root.classList.toggle("side-mini");
    try { localStorage.setItem("hd_side", root.classList.contains("side-mini") ? "mini" : "full"); } catch (e) {}
    syncMini();
  }
  if (miniBtn) {
    miniBtn.addEventListener("click", toggleMini);
    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && (e.key || "").toLowerCase() === "b") { e.preventDefault(); toggleMini(); }
    });
    syncMini();
  }

  /* 8. Bảng rộng: thanh cuộn ngang phía trên chạy cùng thanh phía dưới; bóng mờ báo còn cột bên phải */
  $$(".tbl-card").forEach(function (card) {
    var top = card.querySelector(".tbl-top"), box = card.querySelector(".tbl-scroll");
    if (!top || !box) return;
    function measure() {
      top.firstElementChild.style.width = box.scrollWidth + "px";
      var over = box.scrollWidth > box.clientWidth + 1;
      top.hidden = !over;
      edges();
    }
    function edges() {
      card.classList.toggle("scrolled", box.scrollLeft > 2);
      card.classList.toggle("more", box.scrollLeft + box.clientWidth < box.scrollWidth - 2);
    }
    top.addEventListener("scroll", function () { if (box.scrollLeft !== top.scrollLeft) box.scrollLeft = top.scrollLeft; });
    box.addEventListener("scroll", function () { edges(); if (top.scrollLeft !== box.scrollLeft) top.scrollLeft = box.scrollLeft; });
    window.addEventListener("resize", measure);
    if (window.ResizeObserver) new ResizeObserver(measure).observe(box);
    measure();
  });

  /* Máy chủ chuyển hướng về trang chi tiết kèm ?new=1 hoặc ?closed=1; chạy hiệu ứng rồi xóa tham số khỏi URL */
  var evt = $("#evt");
  if (evt) {
    var qs = new URLSearchParams(window.location.search), changed = false;
    if (qs.get("new") === "1") { successPop(evt.dataset.code); qs.delete("new"); changed = true; }
    if (qs.get("closed") === "1") { confetti(); qs.delete("closed"); changed = true; }
    if (changed) {
      var rest = qs.toString();
      history.replaceState(null, "", window.location.pathname + (rest ? "?" + rest : "") + window.location.hash);
    }
  }
})();
