# BẢN VẼ THI CÔNG — AGENT 1: PLANNER (KIẾN TRÚC SƯ)
**Dự án**: Tích hợp Native LaTeX (`TeX Live 2026` + `dvisvgm 3.6`) & Khắc phục triệt để lỗi `MC011` / `MC012 FileNotFoundError: 'latex'`
**Nhánh Git**: `feature/manim-strict-compiler`

## CÂU HỎI CÒN BỎ NGỎ
- Không có câu hỏi bỏ ngỏ.

---

## 1. Nguyên Nhân Gốc Rễ Của Lỗi Người Dùng Gặp Phải
Khi người dùng chạy đoạn mã khảo sát và vẽ đồ thị hàm trùng phương bậc 4 (`y = f(x) = x^4 - 2x^2 - 1`) có sử dụng:
- `x_label=MathTex("x", font_size=28)`
- `y_label=MathTex("y", font_size=28)`
- `equation = MathTex(...)`
- `label_max = MathTex(r"(0, -1)", ...)`
- `label_min1 = MathTex(r"(-1, -2)", ...)`
- `label_min2 = MathTex(r"(1, -2)", ...)`
- `Axes(..., axis_config={"include_numbers": True})`

Hệ thống trước đó chưa có trình biên dịch `latex` và `dvisvgm` trên macOS nên:
1. Các lời gọi `MathTex` trực tiếp bị hạ bậc sang `Text` Unicode (cảnh báo `MC011`).
2. Tuy nhiên, bên trong thư viện Manim, khi khởi tạo `Axes` có `include_numbers=True` hoặc `get_axis_labels`, Manim tự động gọi lớp `DecimalNumber` -> `MathTex` nội bộ và gọi trực tiếp tiến trình hệ thống `latex`, dẫn tới lỗi runtime:
   `[MC012] Manim Runtime Error: FileNotFoundError: [Errno 2] No such file or directory: 'latex'`.

---

## 2. Giải Pháp Triệt Để
1. **Cài đặt đầy đủ bộ công cụ Native TeX Live 2026 (`TinyTeX`) + `dvisvgm 3.6` + 23 gói toán học chuẩn của Manim**:
   - Đã tải và cài đặt tại `/Users/huyhoang/Library/TinyTeX/bin/universal-darwin/` và liên kết символический (symlink) vào `/Users/huyhoang/.local/bin/` cũng như `/Users/huyhoang/.local/share/mamba/envs/manim/bin/`.
   - Các gói LaTeX đã cài đặt: `dvisvgm`, `standalone`, `preview`, `doublestroke`, `relsize`, `fundus-calligra`, `wasysym`, `physics`, `jknapltx`, `rsfs`, `microtype`, `babel-english`, `babel-vietnamese`, `vntex`, `cm-super`.
2. **Cập nhật `compiler/analyzer.py` và `compiler/renderer.py`**:
   - Tự động nạp đường dẫn `/Users/huyhoang/Library/TinyTeX/bin/universal-darwin`, `/Users/huyhoang/.local/share/mamba/envs/manim/bin` và `/Users/huyhoang/.local/bin` vào biến môi trường `os.environ["PATH"]` ngay khi khởi động module và trong mọi tiến trình con `manim render`.
   - Khi `has_system_latex()` trả về `True` (đã có `latex` và `dvisvgm`), giữ nguyên 100% các lệnh `MathTex` và `Tex` để Manim kết xuất vector LaTeX nguyên bản sắc nét mà không phát sinh cảnh báo `MC011` hay lỗi `MC012`.
   - Bổ sung thêm bài toán mẫu **"Khảo sát & Đồ thị hàm bậc 4 trùng phương (`y = x⁴ - 2x² - 1`)"** vào thư viện mẫu để người dùng có thể chạy trực tiếp ngay trên giao diện.
3. **Cập nhật bộ kiểm thử `tests/test_compiler.py`**:
   - Kiểm tra `has_system_latex() == True`.
   - Kiểm thử kết xuất thực tế 1080p cho bài toán hàm bậc 4 trùng phương có dùng `Axes(axis_config={"include_numbers": True})`, `MathTex("x")`, `MathTex("y")`, `MathTex(r"y = f(x) = x^4 - 2x^2 - 1")` và các điểm cực trị `(0, -1)`, `(-1, -2)`, `(1, -2)`.
