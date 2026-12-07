from __future__ import annotations  # Python 3.9

"""Kho kiến thức: tìm bài viết phù hợp với tiêu đề phiếu (không phân biệt dấu) và dữ liệu mẫu."""
import re
import unicodedata

from ..extensions import db
from ..models import Category, KbArticle, now_dt

# Từ quá phổ biến, không giúp phân biệt bài viết
_STOP = {
    "khong", "duoc", "bi", "loi", "cua", "va", "la", "co", "cho", "toi", "em", "anh", "chi", "minh",
    "the", "nao", "gi", "khi", "thi", "nay", "do", "da", "dang", "can", "giup", "voi", "o", "tai",
    "mot", "cac", "nhung", "lam", "sao", "roi", "len", "ra", "vao",
}


def strip_accents(text: str) -> str:
    text = (text or "").lower().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def _tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", strip_accents(text)) if len(w) >= 2 and w not in _STOP]


def _score(article: KbArticle, words: list[str], query_norm: str) -> int:
    title = strip_accents(article.title)
    kw = strip_accents(article.keywords or "")
    body = strip_accents(article.body)
    score = 0
    for w in words:
        if w in title:
            score += 3
        if w in kw:
            score += 2
        if w in body:
            score += 1
    # Cụm hai từ liền nhau trùng khớp (vd "may in") được cộng thêm
    for a, b in zip(words, words[1:]):
        pair = f"{a} {b}"
        if pair in title or pair in kw:
            score += 3
    return score


def search_articles(query: str, limit: int = 3, min_score: int = 3) -> list[KbArticle]:
    words = _tokens(query)
    if not words:
        return []
    qn = strip_accents(query)
    scored = []
    for a in KbArticle.query.filter_by(is_active=True).all():
        s = _score(a, words, qn)
        if s >= min_score:
            scored.append((s, a.helpful, a.id, a))
    scored.sort(key=lambda x: (-x[0], -x[1], x[2]))
    return [x[3] for x in scored[:limit]]


SAMPLE_ARTICLES = [
    (
        "Máy in không in được, lệnh in bị kẹt trong hàng đợi",
        "Phần cứng & Thiết bị",
        "máy in, printer, kẹt lệnh in, hàng đợi in, không in được, in ấn",
        "Xóa lệnh in bị kẹt rồi in lại – xử lý được phần lớn lỗi máy in không phản hồi.\n"
        "1. Mở Settings › Bluetooth & devices › Printers & scanners, chọn máy in của phòng.\n"
        "2. Bấm Open print queue, chọn các lệnh đang Error hoặc Paused › Cancel.\n"
        "3. Tắt máy in 30 giây rồi bật lại, đợi đèn báo xanh.\n"
        "4. In thử một trang. Nếu vẫn không in được, tạo phiếu và ghi rõ tên máy in, thông báo lỗi trên màn hình.",
    ),
    (
        "Không vào được mạng / Wi-Fi báo 'No internet'",
        "Mạng & Kết nối",
        "wifi, mạng, internet, mất mạng, no internet, kết nối, lan, dây mạng",
        "Kiểm tra nhanh trước khi báo IT:\n"
        "1. Đồng nghiệp ngồi cạnh có vào mạng được không? Nếu cả phòng mất mạng, hãy tạo phiếu mức P1.\n"
        "2. Tắt Wi-Fi rồi bật lại; với máy dùng dây mạng, rút dây ra cắm lại cho chắc.\n"
        "3. Mở Command Prompt, chạy lệnh: ipconfig /release rồi ipconfig /renew.\n"
        "4. Khởi động lại máy. Nếu vẫn lỗi, tạo phiếu kèm ảnh chụp biểu tượng mạng góc phải màn hình.",
    ),
    (
        "Quên mật khẩu hoặc tài khoản bị khóa đăng nhập Windows",
        "Tài khoản & Phân quyền",
        "mật khẩu, password, khóa tài khoản, quên mật khẩu, đăng nhập, locked, windows",
        "Tài khoản tự khóa 15 phút sau 5 lần nhập sai mật khẩu.\n"
        "1. Kiểm tra phím Caps Lock và bộ gõ tiếng Việt (Unikey) đã tắt khi nhập mật khẩu.\n"
        "2. Đợi 15 phút rồi thử lại.\n"
        "3. Nếu quên mật khẩu, tạo phiếu danh mục 'Tài khoản & Phân quyền' – IT sẽ đặt lại và gửi mật khẩu tạm.\n"
        "Lưu ý: IT không bao giờ hỏi mật khẩu của bạn qua điện thoại hay email.",
    ),
    (
        "Máy tính chạy chậm, hay bị treo",
        "Phần cứng & Thiết bị",
        "máy chậm, treo máy, đơ, lag, chậm, ram, ổ đĩa đầy, cpu",
        "Các bước tự kiểm tra:\n"
        "1. Khởi động lại máy (Restart, không chỉ Sleep) – nên làm ít nhất 1 lần/tuần.\n"
        "2. Mở Task Manager (Ctrl+Shift+Esc), xem ứng dụng nào dùng nhiều CPU/Memory và đóng bớt.\n"
        "3. Kiểm tra ổ C: còn trống trên 10 GB; xóa bớt file trong Downloads và dọn Thùng rác.\n"
        "4. Đóng bớt tab trình duyệt không dùng.\n"
        "Nếu máy vẫn chậm sau các bước trên, tạo phiếu mức P3.",
    ),
    (
        "Không mở được Outlook / không nhận được email",
        "Phần mềm & Ứng dụng",
        "outlook, email, thư, mail, không nhận được mail, hộp thư đầy",
        "1. Kiểm tra góc dưới Outlook: nếu hiện 'Working Offline', vào tab Send/Receive › bỏ chọn Work Offline.\n"
        "2. Hộp thư đầy: xóa email cũ có tệp đính kèm lớn, dọn mục Deleted Items.\n"
        "3. Đóng hẳn Outlook rồi mở lại; nếu không mở được, thử mở bằng lệnh outlook.exe /safe.\n"
        "4. Vẫn lỗi: tạo phiếu và chụp ảnh thông báo lỗi.",
    ),
    (
        "Cài đặt phần mềm mới cho máy tính công ty",
        "Phần mềm & Ứng dụng",
        "cài phần mềm, cài đặt, install, phần mềm, ứng dụng, bản quyền, license",
        "Máy công ty không cho phép nhân viên tự cài phần mềm để đảm bảo an toàn và bản quyền.\n"
        "1. Tạo phiếu mức P4, ghi rõ tên phần mềm, phiên bản và lý do sử dụng.\n"
        "2. Phần mềm có phí cần Trưởng phòng phê duyệt trước.\n"
        "3. IT sẽ cài từ xa hoặc hẹn giờ cài đặt trong vòng 1 ngày làm việc.",
    ),
    (
        "Không truy cập được thư mục dùng chung (ổ mạng)",
        "Tài khoản & Phân quyền",
        "thư mục dùng chung, ổ mạng, share, phân quyền, access denied, không có quyền, file server",
        "1. Kiểm tra máy đã vào được mạng nội bộ (xem bài 'Không vào được mạng').\n"
        "2. Mở File Explorer, gõ đường dẫn \\\\fileserver\\TenPhong vào thanh địa chỉ.\n"
        "3. Nếu báo 'Access denied': bạn chưa được cấp quyền – tạo phiếu, ghi rõ thư mục cần truy cập và "
        "người phê duyệt (Trưởng phòng).",
    ),
    (
        "Màn hình không lên hình hoặc bị nhấp nháy",
        "Phần cứng & Thiết bị",
        "màn hình, không lên hình, nhấp nháy, monitor, đen màn hình, cáp hdmi",
        "1. Kiểm tra đèn nguồn màn hình; nhấn nút nguồn trên màn hình.\n"
        "2. Rút cáp HDMI/DisplayPort ra cắm lại chắc chắn ở cả hai đầu.\n"
        "3. Nhấn Windows + P và chọn 'Duplicate' hoặc 'Extend' nếu dùng 2 màn hình.\n"
        "4. Vẫn không lên: tạo phiếu mức P2 nếu bạn không thể làm việc.",
    ),
]


def seed_kb_if_empty() -> int:
    if KbArticle.query.first():
        return 0
    cats = {c.name: c.id for c in Category.query.all()}
    ts = now_dt()
    for title, cat, kw, body in SAMPLE_ARTICLES:
        db.session.add(
            KbArticle(title=title, category_id=cats.get(cat), keywords=kw, body=body, created_at=ts, updated_at=ts)
        )
    db.session.commit()
    return len(SAMPLE_ARTICLES)
