# BẢN KẾ HOẠCH THI CÔNG: ĐỔI TÊN THƯƠNG HIỆU THÀNH "GHÉT MANIM NHƯNG PHẢI HỌC"

## CÂU HỎI CÒN BỎ NGỎ
*(Không có. Toàn bộ yêu cầu thay đổi tên và dòng chữ tác giả đã rõ ràng 100%).*

---

## 1. MỤC TIÊU DỰ ÁN
- **Tên mới của ứng dụng**: `Ghét Manim Nhưng phải học`
- **Dòng chữ chú thích / tác giả bên dưới**: `Author: Hoang Tran-hoangftran1808@gmail.com`
- **Phạm vi hiển thị**:
  1. Thẻ `<title>` trang HTML: `Ghét Manim Nhưng phải học`
  2. Logo / thương hiệu trên thanh điều hướng đầu trang (`header.brand-name`): `Ghét Manim Nhưng phải học`
  3. Tiêu đề chính màn hình Playground (`h1.playground-heading`): `Ghét Manim Nhưng phải học`
  4. Dòng chữ phụ đề bên dưới (`p.playground-subtitle` trên cả desktop banner và mobile header bar): `Author: Hoang Tran-hoangftran1808@gmail.com`
  5. Bộ từ điển đa ngữ `DICTIONARIES.vi` và `DICTIONARIES.en` trong `web/app.js`: Cập nhật `playground.title` và `playground.subtitle`.
- **Ràng buộc bất biến**:
  - Tuyệt đối KHÔNG SỬ DỤNG CSS GRADIENT (`linear-gradient`, `radial-gradient`) trong `web/styles.css` và `web/index.html`.
  - Giữ nguyên các chức năng kết xuất 1080p Full HD, bộ định thời, syntax highlight, và logic render siêu tốc.
  - Bộ kiểm thử unit tests `python -m unittest discover -s tests` phải tiếp tục đạt 100% PASS.

---

## 2. KẾ HOẠCH THI CÔNG CHI TIẾT (TỪNG TỆP TIN)

### Tệp 1: `web/index.html`
- Cập nhật thẻ `<title>`:
  `<title>Ghét Manim Nhưng phải học</title>`
- Cập nhật Logo thương hiệu đầu trang (`.brand-name`):
  `<span class="brand-name">Ghét Manim Nhưng phải học</span>`
- Cập nhật Banner Desktop (`.preview-banner-text`):
  - `h1.playground-heading` -> `Ghét Manim Nhưng phải học`
  - `p.playground-subtitle` -> `Author: Hoang Tran-hoangftran1808@gmail.com`
- Cập nhật Mobile Header Bar (`.mobile-header-bar`):
  - Bổ sung `p.playground-subtitle` hiển thị `Author: Hoang Tran-hoangftran1808@gmail.com` ngay dưới tiêu đề `Ghét Manim Nhưng phải học`.

### Tệp 2: `web/app.js`
- Cập nhật `DICTIONARIES.vi`:
  - `playground.title`: `"Ghét Manim Nhưng phải học"`
  - `playground.subtitle`: `"Author: Hoang Tran-hoangftran1808@gmail.com"`
- Cập nhật `DICTIONARIES.en`:
  - `playground.title`: `"Ghét Manim Nhưng phải học"`
  - `playground.subtitle`: `"Author: Hoang Tran-hoangftran1808@gmail.com"`

### Tệp 3: `tests/test_compiler.py`
- Mở rộng test case kiểm tra việc render trang web chứa tiêu đề `Ghét Manim Nhưng phải học` và dòng tác giả `Author: Hoang Tran-hoangftran1808@gmail.com`.
- Chạy toàn bộ 36+ test cases đảm bảo 100% pass.

---

## 3. BÀN GIAO CHO CODER (AGENT 2)
Coder tiến hành cập nhật các tệp tin theo đúng thiết kế, sử dụng `qwen_coder_generate` khi cần và ghi nhật ký vào `.bangiao/thay-doi.md`.
