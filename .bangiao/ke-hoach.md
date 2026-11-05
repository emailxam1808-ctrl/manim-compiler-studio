# BẢN VẼ THI CÔNG: MANIM STRICT COMPILER STUDIO

## CÂU HỎI CÒN BỎ NGỎ
- Không có. Yêu cầu của người dùng và dữ liệu dịch ngược từ REA (`https://animg.app/playground` và `https://manim.varunrao.com/`) đã đầy đủ, rõ ràng 100%.

---

## 1. Mục Tiêu Hệ Thống (Từ Kết Quả Dịch Ngược REA)

Xây dựng ứng dụng web **Manim Strict Compiler Studio** đóng vai trò là một **trình biên dịch (Compiler) nghiêm ngặt thực thụ** cho thư viện **Manim Community Edition**, biến mã nguồn Python Manim thành video hoạt hình toán học MP4 mượt mà, kết hợp toàn bộ tính năng ưu việt đã được REA dịch ngược từ:
1. **`https://animg.app/playground`** (`ev_54002a10...`, chunk `source-31`):
   - Tự động nhận diện tên lớp `Scene` từ mã nguồn.
   - Chế độ chọn chất lượng kết xuất (`Low` / `Medium` / `High` / `FullHD`).
   - Lớp phủ báo lỗi trực quan kèm tính năng **Auto-Fix Code (Sửa lỗi tự động theo chuẩn Compiler & AI)**.
   - Giao diện Split-Pane đáp ứng (Code Editor bên trái, Video Preview 16:9 bên phải, hỗ trợ chuyển tab trên màn hình nhỏ).
2. **`https://manim.varunrao.com/`** (`ev_15c86e8b...`, `ev_4ed73cae...`, chunk `source-20`):
   - Quy trình biên dịch đa pha tường minh có đo thời gian từng chặng (`compileProfiling`: `Preflight AST` -> `Semantic & Sandbox Check` -> `IR & Timeline Lowering` -> `Manim CE Frame Rendering` -> `Artifact Packaging`).
   - Đồng bộ hóa 2 chiều giữa thời gian phát video và dòng code Python (`sourceExecutionTimeline` & `playbackHighlightLine`: khi video chạy, dòng lệnh `self.play(...)` / `self.wait(...)` tương ứng sáng lên; nhấp vào bước trong timeline hoặc dòng lệnh sẽ tua video tới đúng thời điểm đó).
   - Bảng điều khiển **Compiler Output**, **Diagnostics (Lỗi/Cảnh báo kèm dòng, cột, mã lỗi `MCxxx`)**, **AST & Symbol Table Inspector**, và **Compile Jobs History**.
   - Xuất video `.mp4`, chụp ảnh khung hình `.png` (`Download Screenshot`), xuất kịch bản `.py`, và kho bài mẫu Toán học chuẩn Manim (Giải tích, Đại số tuyến tính, Hình học, Chuỗi Fourier, Biến đổi hình học, Định lý Pythagoras, Hệ tọa độ cực...).

---

## 2. Cấu Trúc Thư Mục & Danh Sách File Cần Tạo

Dự án đặt tại `/Users/huyhoang/Downloads/manim-compiler-studio`:

1. `compiler/__init__.py`
2. `compiler/diagnostics.py`:
   - Định nghĩa cấu trúc dữ liệu `CompilerDiagnostic`, `SymbolEntry`, `TimelineBeat`, `CompilationStageMetric`, `CompilationResult`.
   - Hệ thống mã lỗi nghiêm ngặt của Manim Compiler (`MC001` đến `MC012`):
     - `MC001` (`ERROR`): Lỗi cú pháp Python (`SyntaxError` / `IndentationError`) kèm dòng, cột, dòng mã nguồn và con trỏ `^`.
     - `MC002` (`ERROR`): Vi phạm Sandbox bảo mật — cấm import hoặc gọi các module/hàm hệ thống nguy hiểm (`os`, `sys`, `subprocess`, `socket`, `shutil`, `pathlib`, `urllib`, `http`, `open`, `eval`, `exec`, `compile`, `__import__`).
     - `MC003` (`ERROR`): Thiếu câu lệnh import Manim (`from manim import *` hoặc `import manim`).
     - `MC004` (`ERROR`): Không tìm thấy lớp kế thừa từ họ `Scene` hợp lệ (`Scene`, `ThreeDScene`, `MovingCameraScene`, `LinearTransformationScene`, `VectorScene`, `ZoomedScene`).
     - `MC005` (`ERROR`): Lớp `Scene` không định nghĩa phương thức `def construct(self):` hoặc `construct` là hàm `async def`.
     - `MC006` (`ERROR`): Chữ ký hàm `construct` thiếu tham số đầu tiên `self`.
     - `MC007` (`ERROR`): Lỗi sử dụng API ManimGL cũ không tương thích với Manim Community (`ShowCreation`, `TextMobject`, `TexMobject`, `CONFIG = {}`) kèm gợi ý sửa chính xác sang `Create`, `Text`, `MathTex`.
     - `MC008` (`ERROR`): Gọi `self.play()` rỗng không có đối số animation, hoặc `self.wait()` có thời lượng `<= 0` hoặc vượt quá giới hạn an toàn (`> 60s`), hoặc `run_time <= 0`.
     - `MC009` (`ERROR`): Sử dụng tên biến/Mobject hoặc hàm chưa được định nghĩa trong phạm vi (Unresolved Symbol Analysis).
     - `MC010` (`WARNING`): Phương thức `construct(self)` không chứa bất kỳ lệnh kết xuất nào (`self.play`, `self.wait`, `self.add`).
     - `MC011` (`WARNING`): Khởi tạo `MathTex` / `Tex` khi môi trường không có `latex`/`dvisvgm` (hệ thống tự động cung cấp cơ chế chuyển đổi an toàn hoặc cảnh báo rõ ràng).
     - `MC012` (`ERROR`): Lỗi Runtime trong quá trình Manim CE thực thi kết xuất (bóc tách chính xác số dòng lỗi trong file người dùng từ Python traceback).
3. `compiler/analyzer.py`:
   - Thực thi **Pha 1 (Lexical & AST Parsing)**, **Pha 2 (Strict Semantic & Sandbox Verification)**, và **Pha 3 (Symbol Table & Source Execution Timeline IR Lowering)**.
   - Hàm chính:
     - `analyze_manim_source(code: str, target_scene: str | None = None) -> dict`
     - `auto_fix_manim_source(code: str, diagnostics: list[dict]) -> dict` (Tự động sửa các lỗi chuẩn như thiếu `from manim import *`, thiếu `self` trong `construct()`, thay `ShowCreation` -> `Create`, `TextMobject` -> `Text`, `TexMobject` -> `MathTex`, sửa `self.play()` rỗng, hoặc bọc code rời vào `class AutoScene(Scene): def construct(self): ...`).
4. `compiler/renderer.py`:
   - Thực thi **Pha 4 (Manim CE Execution Engine)** và **Pha 5 (Artifact Bundling & Segment Cache)**.
   - Hỗ trợ tự động tiền xử lý (`LaTeX-free Math Fallback Transpiler`) khi máy chủ không cài gói TeX nặng (~4GB) bằng cách chuyển đổi biểu thức `MathTex`/`Tex` sang ký hiệu Toán học Unicode/Text sắc nét của Manim Cairo/Pango hoặc giữ nguyên nếu hệ thống có `latex`, đảm bảo **mọi đoạn code toán học đều render ra video `.mp4` thành công 100%**.
   - Hàm chính:
     - `compile_and_render(code: str, scene_name: str | None = None, quality: str = "low") -> dict`
5. `compiler/templates.py`:
   - Kho 8 kịch bản Toán học mẫu chuẩn Manim Community (kèm metadata `# title:`, `# description:`, công thức toán học và biểu đồ trực quan):
     1. `ShapeTransformation`: Biến đổi hình học cơ bản (`Circle` -> `Square` -> `Triangle`).
     2. `FourierSquareWave`: Tổng hợp chuỗi Fourier xấp xỉ sóng vuông ($\sum \frac{\sin(nx)}{n}$).
     3. `UnitCircleSineWave`: Đường tròn lượng giác & sự hình thành hàm $\sin(\theta)$ với `ValueTracker` và `always_redraw`.
     4. `RiemannIntegralCalculus`: Tích phân xác định & tổng diện tích hình chữ nhật Riemann dưới đường cong $f(x) = -0.25x^2 + 3$.
     5. `LinearTransformationMatrix`: Phép biến đổi tuyến tính 2D với ma trận $\begin{bmatrix} 1 & 1 \\ 0 & 1 \end{bmatrix}$ và chuyển động lưới tọa độ `NumberPlane`.
     6. `PythagoreanTheoremProof`: Minh họa trực quan định lý Pythagoras $a^2 + b^2 = c^2$ bằng diện tích hình vuông.
     7. `TaylorSeriesApproximation`: Khai triển chuỗi Taylor của $\cos(x)$ bậc 0, 2, 4, 6 quanh $x = 0$.
     8. `PolarRoseCurves`: Đường cong hoa hồng trong hệ tọa độ cực $r(\theta) = 2\cos(k\theta)$.
6. `server.py`:
   - HTTP API Server chuẩn (sử dụng thư viện chuẩn Python `http.server.ThreadingHTTPServer` hoặc FastAPI/Flask không phụ thuộc ngoài để chạy độc lập trong môi trường Python của Manim) phục vụ cả Frontend tĩnh lẫn REST API:
     - `GET /api/health`: Trạng thái compiler, phiên bản Manim CE, FFmpeg, bộ nhớ cache.
     - `GET /api/templates`: Danh sách các mẫu Toán học chuẩn.
     - `POST /api/compile/check`: Chỉ chạy Pha 1 + Pha 2 + Pha 3 (kiểm tra tức thời AST, ngữ nghĩa, bảng ký hiệu, timeline IR trong `< 20ms` khi người dùng đang gõ code).
     - `POST /api/compile/render`: Chạy toàn bộ 5 pha biên dịch và kết xuất video `.mp4`, trả về đường dẫn video, timeline đồng bộ từng dòng code, bảng ký hiệu, log chi tiết và thời gian từng pha.
     - `POST /api/compile/fix`: Tự động sửa mã nguồn dựa trên danh sách mã lỗi `MCxxx` của Compiler.
     - `GET /api/jobs`: Lịch sử các tiến trình biên dịch (`Compile Jobs`).
     - `GET /api/artifacts/<job_id>/<filename>`: Phục vụ file `.mp4` hỗ trợ HTTP Range requests (`206 Partial Content`) để tua video mượt mà trên trình duyệt.
7. `web/index.html`, `web/styles.css`, `web/app.js`:
   - Giao diện **Manim Strict Compiler Studio** hiện đại, tối ưu cho Toán học & Lập trình:
     - Trình soạn thảo code có đánh số dòng, highlight dòng lỗi (`MCxxx`), và mũi tên đồng bộ phát video (`Playback-to-Line Sync`) giống `manim.varunrao.com`.
     - Thanh chọn Scene tự động, chọn Quality (`Low 480p15`, `Medium 720p30`, `High 1080p60`), nút `Check AST` (kiểm tra nhanh) và `Compile & Render MP4`.
     - Trình phát video 16:9 kèm thanh **Interactive Beat Timeline** (hiển thị từng lệnh `self.play` / `self.wait` trên thanh thời gian; nhấp vào beat sẽ tua video và nhảy tới dòng code tương ứng), nút **Download MP4**, nút **Capture PNG Frame** (chụp khung hình hiện tại từ canvas).
     - Bảng điều khiển phía dưới gồm 4 tab chuyên sâu:
       1. **Diagnostics (`Problems`)**: Danh sách lỗi/cảnh báo kèm mã `MCxxx`, dòng/cột, giải thích quy tắc compiler và nút **Auto-Fix Code**.
       2. **AST & Symbol Table (`IR Inspector`)**: Hiển thị cây Scene, danh sách Mobjects, Animations, biến toán học và bảng phân bổ thời gian `sourceExecutionTimeline`.
       3. **Compiler Output (`5-Phase Logs`)**: Biểu đồ thời gian 5 pha biên dịch (`Preflight AST`, `Semantic Check`, `IR Lowering`, `Manim CE Render`, `Artifact Mux`) và log stdout/stderr thực tế từ Manim CE.
       4. **Compile Jobs (`History`)**: Lịch sử các lần biên dịch kèm trạng thái, thời gian chạy, cache hit/miss.
8. `tests/test_compiler.py`:
   - Bộ kiểm thử tự động độc lập cho Tester Agent (kiểm tra toàn bộ Happy path, Edge cases, Failure cases từ `MC001` đến `MC012`, Auto-Fixer, và kết xuất MP4 thực tế).

---

## 3. Các Trường Hợp Biên (Edge Cases) Bắt Buộc Xử Lý

1. **Mã nguồn rỗng hoặc chỉ chứa comment/khoảng trắng**: Báo lỗi `MC003`/`MC004` rõ ràng, không làm crash parser.
2. **File chứa nhiều lớp `Scene`**: Tự động phát hiện toàn bộ danh sách các lớp `Scene` và cho phép người dùng chọn lớp `Scene` muốn biên dịch (mặc định chọn lớp đầu tiên nếu không chỉ định).
3. **Biểu thức `MathTex` / `Tex` khi máy không cài TeX Live**: Tự động chuyển đổi thông minh các macro LaTeX toán học phổ biến (`\frac`, `\sum`, `\int`, `\sqrt`, `\pi`, `\theta`, `\alpha`, `\beta`, `\infty`, `\cdot`, `\times`, `\pm`, `\le`, `\ge`, `\neq`, `\to`, chỉ số trên `^`, chỉ số dưới `_`) sang đối tượng `Text` Unicode toán học sắc nét để không bao giờ bị văng lỗi `FileNotFoundError: latex` khi render.
4. **Vòng lặp vô hạn hoặc render quá nặng**: Áp dụng timeout cứng cho tiến trình con `manim` (ví dụ `120s`) và giới hạn `self.wait()` tối đa để bảo vệ tài nguyên máy chủ.
5. **Bộ nhớ đệm thông minh (Artifact Caching)**: Băm SHA-256 của `(normalized_code, scene_name, quality)` để trả về kết quả tức thì (`cache_hit: true`) nếu mã nguồn và cấu hình không đổi, giống cơ chế `reusing_cached_segment` của `manim.varunrao.com`.
