/* ui.js – tương tác cơ bản dùng chung (nạp sau bootstrap.bundle.min.js). Hiệu ứng sự kiện và Ctrl+K nằm ở ui-extra.js.
   Nguyên tắc: hiệu ứng chỉ chạy khi có sự kiện và chạy MỘT lần; tắt hết nếu hệ điều hành bật "giảm chuyển động". */
(function () {
  "use strict";
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  /* 1. Hộp thoại xác nhận cho form có data-confirm */
  var confirmModal = null, pending = null;
  function buildConfirm() {
    var el = document.createElement("div");
    el.className = "modal fade"; el.tabIndex = -1; el.setAttribute("aria-hidden", "true");
    el.setAttribute("aria-labelledby", "uiConfirmTitle");
    el.innerHTML =
      '<div class="modal-dialog modal-dialog-centered" style="max-width:420px"><div class="modal-content"><div class="modal-body p-4">' +
      '<div class="ui-confirm-ico"><i class="bi bi-exclamation-triangle"></i></div>' +
      '<h5 class="mb-2" id="uiConfirmTitle">Xác nhận thao tác</h5><p class="text-secondary mb-4 ui-confirm-msg"></p>' +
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

  /* 2. Khóa nút + vòng quay khi đang gửi form – chống bấm đúp gửi trùng */
  document.addEventListener("submit", function (e) {
    if (e.defaultPrevented) return;
    var form = e.target;
    if ((form.method || "get").toLowerCase() !== "post") return;
    var btn = e.submitter || form.querySelector("button:not([type=button]),input[type=submit]");
    if (!btn) return;
    setTimeout(function () {
      btn.classList.add("is-loading");
      btn.insertAdjacentHTML("afterbegin", '<span class="ui-spin" aria-hidden="true"></span>');
      $$("button,input[type=submit]", form).forEach(function (b) { b.disabled = true; });
    }, 0);
  });
  window.addEventListener("pageshow", function (ev) {
    if (!ev.persisted) return;
    $$(".btn.is-loading").forEach(function (b) { b.classList.remove("is-loading"); var s = b.querySelector(".ui-spin"); if (s) s.remove(); });
    $$("form button:disabled,form input[type=submit]:disabled").forEach(function (b) { b.disabled = false; });
  });

  /* 3. Thông báo flash tự ẩn (lỗi thì giữ lại cho người dùng đọc) */
  $$(".main > .alert").forEach(function (a) {
    if (a.classList.contains("alert-danger")) return;
    var ms = a.classList.contains("alert-warning") ? 8000 : 5000;
    var bar = document.createElement("div");
    bar.className = "ui-timer"; bar.style.animationDuration = ms + "ms";
    a.appendChild(bar);
    var close = function () {
      if (a.matches(":hover") || a.contains(document.activeElement)) { setTimeout(close, 1500); return; }
      if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(a).close(); else a.remove();
    };
    setTimeout(close, ms);
  });

  /* 4. Chú thích (tooltip) + nhãn cho trình đọc màn hình ở nút chỉ có biểu tượng */
  $$(".main [title]").forEach(function (el) {
    if (!el.getAttribute("aria-label") && !el.textContent.trim()) el.setAttribute("aria-label", el.getAttribute("title"));
    if (window.bootstrap && el.matches(".btn,.sla,a,.c")) {
      bootstrap.Tooltip.getOrCreateInstance(el, { trigger: "hover focus", delay: { show: 250, hide: 0 } });
    }
  });

  /* 5. Bấm vào cả hàng trong bảng phiếu để mở chi tiết (liên kết mã phiếu vẫn dùng được bằng bàn phím) */
  $$(".tbl tbody tr").forEach(function (tr) {
    var link = tr.querySelector("a.code");
    if (!link) return;
    tr.style.cursor = "pointer";
    tr.addEventListener("click", function (e) {
      if (e.target.closest("a,button,input,select,textarea,label,form")) return;
      if (window.getSelection && String(window.getSelection())) return;
      if (e.ctrlKey || e.metaKey) window.open(link.href, "_blank"); else window.location = link.href;
    });
  });

  /* 6. Bộ lọc tự áp dụng khi đổi lựa chọn */
  $$("form[data-autosubmit] select").forEach(function (s) {
    s.addEventListener("change", function () { var f = s.form; if (f.requestSubmit) f.requestSubmit(); else f.submit(); });
  });

  /* 7. Xem ảnh đính kèm (nút bọc ảnh – mở được bằng bàn phím) */
  $$("[data-img]").forEach(function (b) {
    b.addEventListener("click", function () {
      var m = document.getElementById("imgModal"); if (!m) return;
      var img = document.getElementById("imgModalSrc");
      img.src = b.dataset.img; img.alt = b.dataset.name || "";
      document.getElementById("imgModalTitle").textContent = b.dataset.name || "";
      bootstrap.Modal.getOrCreateInstance(m).show();
    });
  });

  /* 8. Kéo-thả tệp + xem trước */
  $$(".drop").forEach(function (zone) {
    var input = zone.querySelector("input[type=file]"), list = zone.parentNode.querySelector(".drop-list");
    function render() {
      if (!list) return;
      list.innerHTML = "";
      Array.prototype.forEach.call(input.files, function (f) {
        var d = document.createElement("div"); d.className = "f";
        if (/^image\//.test(f.type)) { var im = document.createElement("img"); im.alt = ""; im.src = URL.createObjectURL(f); d.appendChild(im); }
        else d.insertAdjacentHTML("beforeend", '<i class="bi bi-file-earmark-text"></i>');
        var kb = f.size / 1024, sp = document.createElement("span");
        sp.textContent = f.name + " · " + (kb < 1024 ? kb.toFixed(0) + " KB" : (kb / 1024).toFixed(1) + " MB");
        d.appendChild(sp); list.appendChild(d);
      });
    }
    ["dragenter", "dragover"].forEach(function (ev) { zone.addEventListener(ev, function (e) { e.preventDefault(); zone.classList.add("over"); }); });
    ["dragleave", "drop"].forEach(function (ev) { zone.addEventListener(ev, function () { zone.classList.remove("over"); }); });
    zone.addEventListener("drop", function (e) { e.preventDefault(); if (e.dataTransfer.files.length) { input.files = e.dataTransfer.files; render(); } });
    input.addEventListener("change", render);
  });

  /* 9. Bộ đếm ký tự */
  $$("[data-count]").forEach(function (el) {
    var out = document.getElementById(el.dataset.count), max = +el.getAttribute("maxlength");
    var upd = function () { out.textContent = el.value.length + "/" + max; out.classList.toggle("near", el.value.length > max * 0.85); };
    el.addEventListener("input", upd); upd();
  });
})();
