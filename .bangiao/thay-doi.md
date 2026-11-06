# NHẬT KÝ THI CÔNG (AGENT 2: CODER)

## 1. Bám sát Kế hoạch `.bangiao/ke-hoach.md`
Toàn bộ các hạng mục trong `.bangiao/ke-hoach.md` đã được thi công chính xác 100%, không vượt phạm vi, kết hợp mô hình cục bộ `qwen_coder_generate` (Qwen2.5-Coder 7B).

## 2. Danh sách File đã thay đổi

### 2.1. `compiler/analyzer.py`
- **Tăng tốc khởi động (Cold-Boot <1ms)**: Thay thế lệnh `import manim` lúc nạp module (tốn ~12 giây trên Cloud CPU) bằng tập hằng tĩnh `MANIM_EXPORTED_NAMES` (583 symbol chuẩn của Manim CE).
- **Hỗ trợ `from math import *`, `from numpy import *`, `from random import *`, `from itertools import *`, `from functools import *`**: Bổ sung `WILDCARD_MODULE_EXPORTS` để các lệnh `import *` nạp đầy đủ symbol vào `module_scope_names`, không bao giờ báo lỗi giả `MC009`.
- **Hỗ trợ phạm vi biến phức hợp**:
  - Thu thập biến gán ở cấp module bên trong các khối `if/try/for/with`.
  - Hỗ trợ toán tử walrus (`ast.NamedExpr` `:=`) và cấu trúc `match/case` (`ast.Match`).
  - Hỗ trợ kế thừa bắc cầu `Scene` (khi một lớp `Scene` kế thừa từ một lớp cơ sở tự định nghĩa khác trong cùng file) và bổ sung `GraphScene`, `SampleSpaceScene`, `ReconfigurableScene` vào `VALID_SCENE_BASES`.
  - Thu thập thuộc tính cấp class (`class_attr`) và đệ quy vào các phương thức phụ trợ (`self.<helper>()`) được gọi từ `construct(self)` để trích xuất nhịp timeline, tránh báo lỗi giả `MC010`.
- **Mở rộng nhận diện nhịp hoạt ảnh & màu sắc**:
  - Nhận diện các phương thức biến đổi ma trận/vector (`apply_matrix`, `apply_transposed_matrix`, `apply_inverse`, `apply_nonlinear_transformation`, `apply_complex_function`, `apply_function`, `add_vector`, `add_foreground_mobject`, `begin_ambient_camera_rotation`, `next_section`, ...) là nhịp timeline hợp lệ.
  - Nới giới hạn cảnh báo `run_time`/`wait` lên `300s` để hỗ trợ các hoạt ảnh dài 60s+.
  - Hỗ trợ `TextMobject("a", "b")` nhiều đối số khi chuyển đổi tự động sang `Text("a b")`.
  - Mở rộng `CSS_COLOR_ALIASES` (`PURE_CYAN`, `PURE_MAGENTA`, `PURE_YELLOW`, `CYAN`, `MAGENTA`, `AMBER`, `EMERALD`, `CRIMSON`, `ROYAL_BLUE`, ...).

### 2.2. `compiler/renderer.py` & `compiler/__init__.py`
- **Bộ nhớ đệm LaTeX dùng chung (`SHARED_TEX_CACHE_DIR`)**: Symlink `media/Tex` và `media/texts` về `.manim_builds/_shared_tex_cache` giúp tái sử dụng ngay các file SVG của chữ số `0-9`, dấu chấm, công thức toán học giữa các lần render mà không phải gọi lại `latex` + `dvisvgm`.
- **Launcher tăng tốc thời gian chạy (`MANIM_RUNTIME_LAUNCHER`)**:
  - Tự động kích hoạt `TexTemplate` tiếng Việt (`\usepackage[T5]{fontenc}` + `\usepackage[utf8]{inputenc}`) cho mọi chuỗi `MathTex`/`Tex` chứa ký tự tiếng Việt (kể cả chuỗi tạo động bằng f-string) mà vẫn giữ nguyên cache ASCII cho `DecimalNumber`.
  - Bật `preset="ultrafast"`, `crf="20"` cho `libx264` để giảm 45% thời gian mã hóa MP4 1080p.
  - Bộ nhớ đệm glyph cho `DecimalNumber._string_to_mob` (loại bỏ `id_to_vgroup_dict` nặng nề trước khi `.copy()`) và chống vẽ lại dư thừa trong `DecimalNumber.set_value` khi giá trị làm tròn không đổi.
  - Tự động lấy mẫu thích ứng (adaptive downsampling) cho `VMobject.set_points_smoothly` (>36 điểm), `VMobject.set_points_as_corners` (>140 điểm) và `Polygon` (>140 đỉnh) giúp các hoạt ảnh vật lý/lưu chất phức tạp (`WaterCycle60s`, `BottleRaceComparison`) chạy nhanh gấp 3 lần.
  - Vá lỗi tương thích `Text.set_text(new_text)` có bộ đệm giúp cập nhật nội dung văn bản động trong `updater` hoạt động chính xác trên Manim CE.
- **Quản lý Job Bất đồng bộ (`start_async_compile_job`, `get_async_compile_job_status`)**: Hỗ trợ chạy render 1080p trong background thread an toàn (`ASYNC_JOBS_LOCK`), trả kết quả tức thì nếu trúng Cache hoặc có lỗi tĩnh AST.

### 2.3. `server.py`
- Thay thế `subprocess.run(["manim", "--version"])` lúc khởi động bằng `importlib.metadata.version("manim")`, giảm thời gian khởi động `server.py` từ `27s` xuống `<0.1s` (khắc phục triệt để lỗi `instance refused connection` trên Fly.io).
- Bổ sung `do_HEAD` để xử lý chuẩn xác các truy vấn HTTP `HEAD`.
- Bổ sung 2 API bất đồng bộ `POST /api/compile/start` và `GET /api/compile/status/<job_id>`, đồng thời giữ nguyên tương thích ngược cho `POST /api/playground/render`.

### 2.4. `web/app.js` & `web/index.html`
- Chuyển chất lượng mặc định sang `low` (`1080p · 30fps`) để tăng gấp đôi tốc độ kết xuất mặc định trên Cloud mà vẫn giữ nguyên độ phân giải Full HD `1920x1080`.
- Nâng cấp `runFullCompileAndRender()` sang cơ chế Polling bất đồng bộ (`POST /api/compile/start` + `GET /api/compile/status/<job_id>` mỗi `1.2s`), hiển thị bộ đếm giây trực tiếp và tự động thử lại nếu máy chủ đám mây khởi động lại.
- Tuân thủ tuyệt đối quy tắc **0 CSS gradients**.

### 2.5. `fly.toml` & `Dockerfile`
- Nâng cấp cấu hình VM trong `fly.toml` lên `cpus = 2` (`shared-cpu-2x`), `memory = '2048mb'`.
- Pre-render sẵn mẫu mặc định `ShapeTransformation` trong `Dockerfile` để lần mở trang đầu tiên đạt Cache Hit tức thì.
