/* ui.js – hiệu ứng tương tác (nạp sau bootstrap.bundle.min.js). Không phụ thuộc thư viện nào khác. */
(function () {
  "use strict";
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  /* 1. Gợn sóng khi bấm nút */
  document.addEventListener("pointerdown", function (e) {
    var btn = e.target.closest && e.target.closest(".btn");
    if (!btn || reduce || btn.disabled) return;
    var r = btn.getBoundingClientRect(), size = Math.max(r.width, r.height);
    var s = document.createElement("span");
    s.className = "ui-ripple";
    s.style.width = s.style.height = size + "px";
    s.style.left = (e.clientX - r.left - size / 2) + "px";
    s.style.top = (e.clientY - r.top - size / 2) + "px";
    btn.appendChild(s);
    setTimeout(function () { s.remove(); }, 650);
  });

  /* 2. Hộp thoại xác nhận cho form có data-confirm (chạy trước bước 3) */
  var confirmModal = null, pending = null;
  function buildConfirm() {
    var el = document.createElement("div");
    el.className = "modal fade"; el.tabIndex = -1; el.setAttribute("aria-hidden", "true");
    el.innerHTML =
      '<div class="modal-dialog modal-dialog-centered" style="max-width:420px"><div class="modal-content"><div class="modal-body p-4">' +
      '<div class="ui-confirm-ico"><i class="bi bi-exclamation-triangle"></i></div>' +
      '<h5 class="mb-2">Xác nhận thao tác</h5><p class="text-secondary mb-4 ui-confirm-msg"></p>' +
      '<div class="d-flex gap-2 justify-content-end"><button type="button" class="btn btn-outline-secondary" data-bs-dismiss="modal">Hủy</button>' +
      '<button type="button" class="btn ui-confirm-ok"></button></div></div></div></div>';
    document.body.appendChild(el);
    el.querySelector(".ui-confirm-ok").addEventListener("click", function () {
      var p = pending; pending = null;
      bootstrap.Modal.getInstance(el).hide();
      if (!p) return;
      p.form.dataset.confirmed = "1";
      if (p.form.requestSubmit) p.form.requestSubmit(p.submitter || undefined); else p.form.submit();
    });
    return el;
  }
  document.addEventListener("submit", function (e) {
    var form = e.target, msg = form.getAttribute("data-confirm");
    if (!msg || !window.bootstrap) return;
    if (form.dataset.confirmed === "1") { delete form.dataset.confirmed; return; }
    e.preventDefault();
    confirmModal = confirmModal || buildConfirm();
    var danger = !!form.getAttribute("data-confirm-danger");
    confirmModal.querySelector(".ui-confirm-msg").textContent = msg;
    var ok = confirmModal.querySelector(".ui-confirm-ok");
    ok.textContent = form.getAttribute("data-confirm-ok") || "Đồng ý";
    ok.className = "btn ui-confirm-ok " + (danger ? "btn-danger" : "btn-primary");
    var ico = confirmModal.querySelector(".ui-confirm-ico");
    ico.classList.toggle("safe", !danger);
    ico.innerHTML = danger ? '<i class="bi bi-exclamation-triangle"></i>' : '<i class="bi bi-question-circle"></i>';
    pending = { form: form, submitter: e.submitter };
    bootstrap.Modal.getOrCreateInstance(confirmModal).show();
  }, true);

  /* 3. Khóa nút + vòng quay khi đang gửi form – chống bấm đúp gửi trùng */
  document.addEventListener("submit", function (e) {
    if (e.defaultPrevented) return;              // bị chặn bởi kiểm tra phía trình duyệt / hộp xác nhận
    var form = e.target;
    if ((form.method || "get").toLowerCase() !== "post") return;
    var btn = e.submitter || form.querySelector("button:not([type=button]),input[type=submit]");
    if (!btn) return;
    // Đợi trình duyệt lấy xong dữ liệu form (kể cả name/value của nút bấm) rồi mới khóa nút
    setTimeout(function () {
      btn.classList.add("is-loading");
      btn.insertAdjacentHTML("afterbegin", '<span class="ui-spin" aria-hidden="true"></span>');
      $$("button,input[type=submit]", form).forEach(function (b) { b.disabled = true; });
    }, 0);
  });
  window.addEventListener("pageshow", function (ev) {        // quay lại bằng nút Back: mở khóa nút
    if (!ev.persisted) return;
    $$(".btn.is-loading").forEach(function (b) { b.classList.remove("is-loading"); var s = b.querySelector(".ui-spin"); if (s) s.remove(); });
    $$("form button:disabled,form input[type=submit]:disabled").forEach(function (b) { b.disabled = false; });
  });

  /* 4. Thông báo flash tự ẩn (lỗi thì giữ lại cho người dùng đọc) */
  $$(".main > .alert").forEach(function (a) {
    if (a.classList.contains("alert-danger")) return;
    var ms = a.classList.contains("alert-warning") ? 7000 : 5000;
    var bar = document.createElement("div");
    bar.className = "ui-timer"; bar.style.animationDuration = ms + "ms";
    a.appendChild(bar);
    var close = function () {
      if (a.matches(":hover")) { setTimeout(close, 1500); return; }
      if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(a).close(); else a.remove();
    };
    setTimeout(close, ms);
  });

  /* 5. Số liệu trên thẻ thống kê đếm tăng dần */
  if (!reduce) {
    $$(".stat .n").forEach(function (el) {
      var node = Array.prototype.find.call(el.childNodes, function (n) { return n.nodeType === 3 && n.textContent.trim(); });
      if (!node) return;
      var m = node.textContent.match(/^(\s*)([\d]+(?:[.,]\d+)?)(.*)$/s);
      if (!m) return;
      var target = parseFloat(m[2].replace(",", ".")), dec = (m[2].split(/[.,]/)[1] || "").length;
      if (!target) return;
      var t0 = null, dur = 900;
      var step = function (ts) {
        t0 = t0 || ts;
        var k = Math.min(1, (ts - t0) / dur), v = target * (1 - Math.pow(1 - k, 3));
        node.textContent = m[1] + v.toFixed(dec) + m[3];
        if (k < 1) requestAnimationFrame(step); else node.textContent = m[1] + m[2] + m[3];
      };
      requestAnimationFrame(step);
    });
  }

  /* 6. Chú thích (tooltip) cho nút chỉ có biểu tượng và nhãn SLA */
  if (window.bootstrap) {
    $$(".main .btn[title], .main .sla[title], .main a[title]").forEach(function (el) {
      bootstrap.Tooltip.getOrCreateInstance(el, { trigger: "hover", delay: { show: 250, hide: 0 } });
    });
  }

  /* 7. Bấm vào cả hàng trong bảng phiếu để mở chi tiết */
  $$(".tbl tbody tr").forEach(function (tr) {
    var link = tr.querySelector("a.code");
    if (!link) return;
    tr.style.cursor = "pointer";
    tr.addEventListener("click", function (e) {
      if (e.target.closest("a,button,input,select,textarea,label,form")) return;
      if (window.getSelection && String(window.getSelection())) return;   // đang bôi đen chữ
      if (e.ctrlKey || e.metaKey) window.open(link.href, "_blank"); else window.location = link.href;
    });
  });

  /* 8. Phím "/" để nhảy tới ô tìm kiếm */
  document.addEventListener("keydown", function (e) {
    if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey) return;
    var tag = (document.activeElement && document.activeElement.tagName) || "";
    if (/INPUT|TEXTAREA|SELECT/.test(tag)) return;
    var q = document.querySelector('input[name="q"]');
    if (q) { e.preventDefault(); q.focus(); q.select(); }
  });
})();
