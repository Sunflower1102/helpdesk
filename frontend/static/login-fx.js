/* login-fx.js – tên lửa bay ngang mép trên màn hình theo tiến độ đăng nhập.
   - Bấm "Đăng nhập": tên lửa cất cánh từ góc trên bên trái, chạy chậm dần trong lúc chờ máy chủ.
   - Máy chủ trả lời thành công: tên lửa tăng tốc tới góc trên bên phải rồi chuyển trang.
     Máy chủ trả lời càng nhanh thì đoạn bay về đích càng nhanh.
   - Sai mật khẩu: tên lửa chòng chành rồi rơi, thông báo lỗi hiện ngay trong khung (không tải lại trang).
   Nếu hệ điều hành bật "giảm chuyển động" hoặc trình duyệt quá cũ: form gửi bình thường như trước. */
(function () {
  "use strict";
  var form = document.getElementById("loginForm"), rk = document.getElementById("rk");
  if (!form || !rk || !window.fetch || !window.FormData || !window.DOMParser) return;
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  var ship = rk.querySelector(".rk-ship"), bar = rk.querySelector(".rk-bar");
  var btn = form.querySelector(".lg-submit"), card = form.closest(".lg-card");
  var busy = false, SHIP = 56;

  function setBusy(on) {
    busy = on;
    btn.disabled = on;
    btn.classList.toggle("is-loading", on);
    var sp = btn.querySelector(".ui-spin");
    if (on && !sp) btn.insertAdjacentHTML("afterbegin", '<span class="ui-spin" aria-hidden="true"></span>');
    if (!on && sp) sp.remove();
  }
  function place(p) {
    var x = p * (window.innerWidth - SHIP);
    ship.style.transform = "translateX(" + x + "px)";
    bar.style.width = Math.min(100, p * 100) + "%";
    return x;
  }
  function puff(x) {
    var d = document.createElement("span");
    d.className = "rk-puff";
    d.style.left = (x - 6 + Math.random() * 6) + "px";
    d.style.top = (22 + Math.random() * 10) + "px";
    rk.appendChild(d);
    setTimeout(function () { d.remove(); }, 750);
  }
  function showErrors(html) {
    var doc = new DOMParser().parseFromString(html, "text/html");
    card.querySelectorAll(":scope > .alert").forEach(function (a) { a.remove(); });
    doc.querySelectorAll(".lg-card > .alert").forEach(function (a) { form.parentNode.insertBefore(document.importNode(a, true), form); });
    var tok = doc.querySelector('input[name="csrf_token"]'), mine = form.querySelector('input[name="csrf_token"]');
    if (tok && mine) mine.value = tok.value;
    card.classList.remove("lg-shake"); void card.offsetWidth; card.classList.add("lg-shake");
    var pw = document.getElementById("p");
    if (pw) { pw.focus(); pw.select(); }
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    if (busy) return;
    if (!form.checkValidity()) { form.reportValidity(); return; }
    setBusy(true);
    rk.classList.remove("crash");
    rk.classList.add("on");

    var t0 = performance.now(), p = 0, phase = "wait", from = 0, fStart = 0, fDur = 0, lastPuff = 0, onDone = null;
    function frame(now) {
      if (phase === "wait") {
        p = 0.8 * (1 - Math.exp(-(now - t0) / 1100));       // chạy chậm dần, không bao giờ tới đích khi chưa có kết quả
      } else if (phase === "finish") {
        var k = Math.min(1, (now - fStart) / fDur);
        p = from + (1.12 - from) * k * k;                      // tăng tốc và bay vượt khỏi mép phải
        if (k >= 1) { place(p); onDone(); return; }
      } else return;
      var x = place(p);
      if (now - lastPuff > 40) { puff(x); lastPuff = now; }
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);

    fetch(form.getAttribute("action") || window.location.href, {
      method: "POST", body: new FormData(form), redirect: "manual", credentials: "same-origin"
    }).then(function (res) {
      var took = performance.now() - t0;
      if (res.type === "opaqueredirect" || (res.status >= 300 && res.status < 400)) {
        // Đăng nhập thành công: thời gian về đích tỉ lệ với thời gian máy chủ xử lý
        phase = "finish"; from = p; fStart = performance.now();
        fDur = Math.max(550, Math.min(1500, 450 + took * 0.6));
        onDone = function () { window.location.href = form.getAttribute("data-next") || "/"; };
        return;
      }
      return res.text().then(function (html) {
        phase = "stop";
        rk.classList.add("crash");
        setTimeout(function () { rk.classList.remove("on", "crash"); place(0); }, 900);
        setBusy(false);
        showErrors(html);
      });
    }).catch(function () {
      phase = "stop"; rk.classList.remove("on");
      HTMLFormElement.prototype.submit.call(form);           // mất kết nối: gửi form theo cách thường
    });
  });

  // Quay lại trang bằng nút Back: trả mọi thứ về trạng thái ban đầu
  window.addEventListener("pageshow", function (ev) {
    if (!ev.persisted) return;
    setBusy(false); rk.classList.remove("on", "crash"); place(0);
  });
})();
