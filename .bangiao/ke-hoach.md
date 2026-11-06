# KẾ HOẠCH THI CÔNG: KHẮC PHỤC TRIỆT ĐỂ CÁC LỖI WEB & TƯƠNG THÍCH TOÀN DIỆN MANIM 1080P

## CÂU HỎI CÒN BỎ NGỎ
*(Không có — Yêu cầu của người dùng đã rõ ràng: sửa toàn bộ lỗi web đang gặp phải, đảm bảo chạy ổn định trên mọi kịch bản Manim, tự kiểm thử đa dạng các trường hợp và đảm bảo độ chính xác tuyệt đối).*

---

## 1. Phân Tích Nguyên Nhân Gốc Rễ (Root Cause Analysis từ Nhật Ký Hệ Thống)

Qua kiểm tra trực tiếp nhật ký hệ thống Cloud (`fly logs`) và phân tích hiệu năng (`cProfile`), chúng ta xác định **5 nguyên nhân kỹ thuật cốt lõi** gây lỗi trên web:

1. **Lỗi Cold-Boot 27 giây gây `502 Bad Gateway / instance refused connection` khi máy chủ thức dậy**:
   - Khi container khởi động lại, `compiler/analyzer.py` gọi `import manim` ở cấp module (mất ~12 giây trên CPU chia sẻ) và `server.py` gọi tiếp `subprocess.run(["manim", "--version"])` (mất thêm ~12 giây) **trước khi** mở cổng HTTP `8765`.
   - Tổng thời gian khởi động mất 24–27 giây, vượt quá ngưỡng chờ 8.5 giây (15 lần thử) của Fly.io Proxy.
2. **Lỗi ngắt kết nối HTTP đồng bộ (`SyntaxError: Unexpected end of JSON input`)**:
   - Giao diện `web/app.js` gửi một kết nối `POST /api/playground/render` duy nhất và chờ đồng bộ suốt nhiều phút.
   - Khi kết nối HTTP không truyền byte nào trong lúc render cảnh dài (như `WaterCycle60s` 60 giây), hoặc khi máy ảo Trial của Fly.io tự động reset định kỳ mỗi 5 phút (`Trial machine stopping. To run for longer than 5m0s`), kết nối bị đóng đột ngột khiến trình duyệt nhận chuỗi rỗng và báo lỗi `Unexpected end of JSON input`.
3. **Nút cổ chai hiệu năng trong Manim khi chạy cảnh dài có `always_redraw` / `DecimalNumber` / `Polygon` dày**:
   - Qua `cProfile`, `DecimalNumber.set_value` gọi `copy.deepcopy` trên đối tượng `SingleStringMathTex` (chứa `id_to_vgroup_dict` nặng) hàng nghìn lần mỗi giây và biên dịch lại 12 file LaTeX cho các chữ số `0-9`, `.`, `-` mỗi lần tạo thư mục tạm mới.
   - Các hàm `VMobject.set_points_smoothly` với >500 điểm và `Polygon` với 2.000 đỉnh trên mỗi khung hình làm tăng thời gian tính toán lên gấp 5–10 lần.
   - Phương thức `Text.set_text(...)` trong `WaterCycle60s` trên Manim CE v0.18 chỉ gán thuộc tính mà không cập nhật hình ảnh chữ trên màn hình.
4. **Lỗi biên dịch LaTeX với biến động (Dynamic Variables / f-strings)**:
   - Hàm `needs_vietnamese_tex(code)` và `_LatexFallbackTransformer` trước đây chỉ kiểm tra chuỗi hằng (`ast.Constant`). Nếu người dùng truyền biến hoặc f-string chứa tiếng Việt hoặc công thức lỗi vào `MathTex(my_var)`, hệ thống không kích hoạt `TexTemplate` tiếng Việt hoặc không thể hạ cấp AST tĩnh.
5. **Các trường hợp biên trong bộ phân tích tĩnh AST (`MC009` / `MC010`)**:
   - Sử dụng `from math import *` hoặc `from numpy import *` chưa nạp danh sách hàm toán học vào `module_scope_names`.
   - Biến gán ở cấp module bên trong khối `if/try/for`, toán tử walrus `:=` (`ast.NamedExpr`), cấu trúc `match/case` (`ast.Match`), hoặc các cảnh tổ chức code thành phương thức phụ (`self.helper()`) / `LinearTransformationScene` (`self.apply_matrix(...)`) có thể bị báo nhầm `MC009` hoặc `MC010`.

---

## 2. Bản Vẽ Thi Công Chi Tiết (4 Hạng Mục)

### Hạng mục A: Khởi động tức thì (< 0.15s) & Bất đồng bộ hóa Job Render (`server.py`)
- Thay thế `subprocess.run(["manim", "--version"])` lúc khởi động bằng `importlib.metadata.version("manim")` (thời gian chạy < 1ms).
- Hỗ trợ phương thức `do_HEAD` trên `ManimCompilerRequestHandler` để các trình kiểm tra trạng thái HTTP HEAD nhận mã `200 OK`.
- Bổ sung hệ thống **Async Render Job API**:
  - `POST /api/compile/start`: Kiểm tra AST ngay lập tức; nếu đã có trong cache thì trả kết quả `compiled` tức thì; nếu chưa có thì khởi chạy worker thread nền và trả về `{ "ok": true, "job_id": "...", "status": "running" }` trong < 50ms.
  - `GET /api/compile/status/<job_id>`: Trả về trạng thái thời gian thực (`running`, `compiled`, `failed`), thời gian đã trôi qua (`elapsed_sec`), và kết quả đầy đủ khi hoàn tất.
  - Giữ nguyên `POST /api/playground/render` để tương thích 100% với các bài kiểm thử đồng bộ.

### Hạng mục B: Nâng cấp Trình Phân Tích Ngữ Nghĩa AST (`compiler/analyzer.py`)
- Nhúng bảng tĩnh `STATIC_MANIM_EXPORTS` (toàn bộ 583 ký hiệu chuẩn của Manim) thay vì `import manim` lúc nạp module, giúp `analyzer.py` khởi chạy trong 1ms.
- Mở rộng `module_scope_names` tự động nhận diện:
  - Mọi biến gán ở cấp module (kể cả trong `if`, `try/except`, `for`, `with`, walrus `:=`).
  - Tất cả hàm từ `math` và `numpy` khi người dùng viết `from math import *` hoặc `from numpy import *`.
- Mở rộng bộ kiểm tra `construct(self)`:
  - Hỗ trợ toán tử walrus `ast.NamedExpr` (`:=`) và `ast.Match` (`match/case`).
  - Thu thập thuộc tính cấp lớp (`class attributes`) và quét cả các phương thức trợ giúp (`def helper(self):`) trong lớp `Scene` để tránh báo nhầm `MC010` khi `construct` gọi `self.helper()`, hoặc khi dùng `self.apply_matrix`, `self.add_vector`, `self.begin_ambient_camera_rotation`.
- Mở rộng bảng màu `CSS_COLOR_ALIASES` và bảng chuyển đổi `_LegacyManimGLTransformer`.

### Hạng mục C: Bộ Tăng Tốc Runtime Manim & Tự Phục Hồi LaTeX Động (`compiler/renderer.py`)
- Thiết lập **Bộ đệm TeX/Text dùng chung (`ARTIFACTS_DIR / "_shared_tex_cache"`)**: Liên kết (`symlink`) thư mục `Tex` và `texts` trong mỗi phiên render về bộ đệm cố định để không bao giờ phải biên dịch lại chữ số `0-9` hay công thức LaTeX đã từng chạy.
- Tích hợp **Unified Manim Runtime Accelerator (`MANIM_RUNTIME_LAUNCHER`)**:
  1. Tự động nạp `TexTemplate` tiếng Việt (`\usepackage[T5]{fontenc}` + `\usepackage[utf8]{inputenc}`) nếu hệ thống có gói `T5` (`vntex`), bất kể người dùng truyền chuỗi tĩnh hay biến động vào `MathTex`/`Tex`.
  2. **Runtime LaTeX Auto-Fallback ngay trong tiến trình**: Bọc `MathTex.__init__` và `Tex.__init__` để nếu một công thức LaTeX bất kỳ bị lỗi cú pháp (kể cả truyền qua biến động/f-string), tự động chuyển đổi công thức đó sang đối tượng `Text` toán học Unicode ngay lập tức mà không làm sập tiến trình render.
  3. Cấu hình bộ mã hóa `libx264` ở chế độ `preset=ultrafast, crf=20` giúp tăng tốc xuất video 1080p gấp 2–3 lần.
  4. Tăng tốc `DecimalNumber` (bỏ qua rebuild khi giá trị làm tròn không đổi, xóa `id_to_vgroup_dict` dư thừa), tối ưu `VMobject.set_points_smoothly` / `set_points_as_corners` / `Polygon` khi số điểm quá dày (>140 điểm), và cài đặt `Text.set_text` có bộ đệm giúp cập nhật chữ động trong updater mượt mà.

### Hạng mục D: Nâng cấp Frontend Chống Ngắt Kết Nối & Cấu Hình Cloud (`web/app.js`, `web/index.html`, `fly.toml`, `Dockerfile`)
- Trong `web/app.js` và `web/index.html`:
  - Đặt mặc định chế độ `1080p · 30fps` (`quality="low"`, vẫn giữ độ phân giải chuẩn `1920x1080` Full HD) để tốc độ kết xuất trên Cloud nhanh gấp đôi.
  - Chuyển `runFullCompileAndRender()` sang cơ chế bất đồng bộ (`/api/compile/start` + polling `/api/compile/status/<job_id>` mỗi 1.2 giây), hiển thị bộ đếm giây trực tiếp trên màn hình chờ, và tự động gửi lại yêu cầu (auto-retry) nếu máy chủ Cloud vừa khởi động lại.
- Trong `fly.toml` & `Dockerfile`:
  - Nâng cấp cấu hình máy ảo lên `cpus = 2` (`shared-cpu-2x`), `memory = '2048mb'`.
  - Pre-render sẵn mẫu mặc định `ShapeTransformation` và làm nóng bộ đệm chữ số TeX ngay trong quá trình `docker build` để khi mở trang web luôn đạt **Cache HIT 0ms**.

---

## 3. Tiêu Chí Nghiệm Thu (Tester & Reviewer)
1. Thời gian khởi động `server.py` < 0.2 giây.
2. Toàn bộ bài kiểm thử hiện có + bộ kiểm thử mở rộng đa kịch bản (tối thiểu 30 test cases bao phủ: hàm bậc 4, chuỗi Fourier, 3D Scene, LinearTransformationScene, MovingCameraScene, VectorScene, legacy ManimGL, thiếu import, màu CSS, lỗi LaTeX tĩnh & động, helper methods, walrus operator, wildcard imports, async render job API, `WaterCycle60s` / `BottleRaceComparison`) đạt **100% PASS**.
3. Không sử dụng bất kỳ CSS gradient nào trong `web/styles.css` và `web/index.html`.
4. Triển khai thành công lên `https://manimlocal.fly.dev/vi/playground` và xác nhận hoạt động thực tế qua HTTP API.
