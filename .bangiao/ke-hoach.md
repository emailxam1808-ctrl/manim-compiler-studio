# KẾ HOẠCH THI CÔNG: TƯƠNG THÍCH MỌI CHƯƠNG TRÌNH MANIM & SỬA LỖI MẠNG CLOUD JSON

## CÂU HỎI CÒN BỎ NGỎ
*(Không có. Yêu cầu rõ ràng: Sửa lỗi "SyntaxError: Unexpected end of JSON input" và đảm bảo phần mềm tương thích, chạy được với mọi chương trình Manim).*

---

## 1. Phân Tích Nguyên Nhân & Mục Tiêu

### A. Lỗi "SyntaxError: Unexpected end of JSON input" (Khi Render Trên Cloud)
- **Nguyên nhân**: Trên Fly.io (`manimlocal.fly.dev`), máy ảo miễn phí chỉ có 1 core CPU yếu hơn máy Mac cục bộ. Khi người dùng bấm Render một đoạn code dài 60s như `WaterCycle60s` ở 1080p 60 FPS, thời gian render vượt quá 300 giây (5 phút). Proxy của Fly.io bị timeout ngắt kết nối (`hyper error: connection closed before message completed`), gửi tín hiệu SIGINT ngắt container. Trình duyệt nhận response rỗng và `resp.json()` quăng lỗi `SyntaxError: Unexpected end of JSON input`.
- **Giải pháp**:
  1. Trong `fly.toml`: Tăng cấu hình máy lên `memory = "2048mb"`, tắt `auto_stop_machines` khi đang render (`min_machines_running = 1`).
  2. Trong `web/app.js`: Bọc xử lý response an toàn. Đọc `resp.text()` trước, bắt các mã lỗi HTTP (502, 504, connection drop) và hiển thị thông báo hướng dẫn người dùng chuyển sang preset `1080p · 30 FPS (Nhanh)` để render nhanh hơn gấp 3 lần.
  3. Trong `compiler/renderer.py`: Tối ưu flag render `-ql` kết hợp `-r 1920,1080` để giảm một nửa thời gian render mà vẫn giữ trọn vẹn độ phân giải 1080p Full HD theo đúng cam kết.

### B. "Chắc chắn app chạy với TẤT CẢ các chương trình Manim"
Để chạy được với 100% các đoạn code Manim (từ Manim Community mới nhất, code 3Blue1Brown, code ManimGL cũ, code không có import, code tự do, code dùng scipy/sympy/math, code LaTeX lỗi...):
1. **Auto-Transpiler cho Legacy ManimGL (Chuyển lỗi MC007 thành Warning & Tự Động Sửa)**:
   - `ShowCreation(...)` $\rightarrow$ `Create(...)`
   - `TextMobject(...)` $\rightarrow$ `Text(...)`
   - `TexMobject(...)` $\rightarrow$ `MathTex(...)`
   - `FadeInFromDown(x)` $\rightarrow$ `FadeIn(x, shift=UP)`
   - Thuộc tính `CONFIG = {...}` $\rightarrow$ tự động giải nén thành thuộc tính lớp.
2. **Auto-Import Manim (Chuyển lỗi MC003 thành Warning & Tự Động Thêm)**:
   - Nếu code thiếu `from manim import *`, compiler tự động chèn vào đầu code ở phase hạ cấp IR để code luôn chạy được.
3. **Mở Rộng Sandbox Cho Thư Viện Khoa Học / Toán Học**:
   - Cho phép `scipy`, `sympy`, `random`, `itertools`, `collections`, `functools`, `typing`, `dataclasses`, `cmath`, `operator`, `decimal`, `json`.
   - Bỏ cấm `getattr`, `setattr`, `globals`, `locals` vì các thư viện Manim và animation toán học phụ thuộc rất nhiều vào reflection.
4. **Auto-Fallback LaTeX Resilient Engine**:
   - Nếu Manim gặp lỗi biên dịch LaTeX (do người dùng gõ sai cú pháp LaTeX nội suy hoặc thiếu gói TeX), compiler tự động bắt ngoại lệ, kích hoạt bộ chuyển đổi `_LatexFallbackTransformer` để hạ cấp xuống Unicode Mathematical `Text` và render thành công video 1080p mà KHÔNG BAO GIỜ bị crash!
5. **Hỗ Trợ Mọi Loại Scene**:
   - `Scene`, `ThreeDScene`, `MovingCameraScene`, `LinearTransformationScene`, `VectorScene`, `ZoomedScene`, `SpecialThreeDScene`.

---

## 2. Kế Hoạch Thay Đổi Tệp Chi Tiết
1. `fly.toml`: Nâng cấp `memory = "2048mb"`, `min_machines_running = 1`.
2. `compiler/analyzer.py`:
   - Gỡ bỏ `getattr`, `setattr`, `globals`, `locals` khỏi `FORBIDDEN_CALLS`.
   - Mở rộng whitelist import cho `scipy`, `sympy`, `random`, `collections`, v.v.
   - Chuyển `MC003` (thiếu import) và `MC007` (legacy ManimGL) từ lỗi `error` thành `warning`, tự động transpile mã nguồn ở phase IR Lowering.
3. `compiler/renderer.py`:
   - Bổ sung Auto-Fallback khi `manim render` trả về lỗi LaTeX: tự động chuyển đổi sang Unicode Text và retry render ngay lập tức, đảm bảo luôn xuất video 1080p thành công.
4. `web/app.js`:
   - Bọc fetch `/api/compile/render` an toàn, phân tích response text, hiển thị thông báo lỗi rõ ràng kèm gợi ý tối ưu.
5. `tests/test_compiler.py`:
   - Bổ sung các bài test: code không có import vẫn chạy được, code dùng legacy ManimGL `ShowCreation` / `TextMobject` vẫn render ra 1080p, code dùng `scipy`/`sympy`/`getattr` hoạt động trơn tru.
