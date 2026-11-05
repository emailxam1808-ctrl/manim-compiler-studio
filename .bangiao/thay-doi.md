# NHẬT KÝ THI CÔNG — AGENT 2: CODER (KỸ SƯ THI CÔNG)

## 1. Trạng Thái Thi Công
- Đã kiểm tra file `.bangiao/ke-hoach.md`: Mục `## CÂU HỎI CÒN BỎ NGỎ` ghi nhận `Không có câu hỏi bỏ ngỏ`.
- Đã kết hợp mô hình cục bộ `qwen_coder_generate` (`Qwen2.5-Coder 7B` qua MCP `qwen-coder`) để rà soát và sinh cấu trúc AST Visitor cho trình biên dịch Manim.
- Đã thi công hoàn chỉnh 100% các hạng mục trong bản kế hoạch trên nhánh tính năng `feature/manim-strict-compiler`.

## 2. Danh Sách Các File Đã Tạo / Sửa Đổi
1. `compiler/__init__.py`:
   - Xuất giao diện public cho gói `compiler`: `COMPILER_RULES`, `CompilerDiagnostic`, `SymbolEntry`, `TimelineBeat`, `CompilationStageMetric`, `CompilationResult`, `analyze_manim_source`, `auto_fix_manim_source`, `compile_and_render`, `MANIM_TEMPLATES`.
2. `compiler/diagnostics.py`:
   - Định nghĩa bảng quy tắc nghiêm ngặt của trình biên dịch `MC001`–`MC012` và các cấu trúc dữ liệu `CompilerDiagnostic`, `SymbolEntry`, `TimelineBeat`, `CompilationStageMetric`, `CompilationResult`.
3. `compiler/analyzer.py`:
   - Thực thi **Phase 1 (Lexical & AST Verification)**, **Phase 2 (Strict Manim Semantic & Sandbox Checker)**, và **Phase 3 (Timeline IR & LaTeX-to-Unicode Lowering)**:
     - Kiểm tra cú pháp Python 3.12 (`MC001`) kèm dòng/cột và con trỏ `^`.
     - Chặn các mô-đun và hàm nguy hiểm (`os`, `sys`, `subprocess`, `socket`, `shutil`, `open`, `eval`, `exec`, `__import__` -> `MC002`).
     - Bắt buộc khai báo import Manim (`MC003`), lớp kế thừa `Scene` (`MC004`), phương thức `def construct(self):` đồng bộ (`MC005`, `MC006`).
     - Phát hiện và từ chối cú pháp ManimGL cũ (`ShowCreation`, `TextMobject`, `TexMobject`, `CONFIG` -> `MC007`).
     - Kiểm tra tính hợp lệ của `self.play()` và `run_time` / `self.wait()` trong khoảng `(0, 60]` giây (`MC008`).
     - Kiểm tra định danh chưa khai báo trong phạm vi `construct(self)` (`MC009`) và cảnh báo timeline rỗng (`MC010`).
     - Tự động hạ bậc `MathTex`/`Tex` sang `Text` Unicode toán học (`_LatexFallbackTransformer`, cảnh báo `MC011`) khi máy không cài `latex`/`dvisvgm`.
     - Cung cấp bộ sửa lỗi tất định `auto_fix_manim_source(code)`.
4. `compiler/renderer.py`:
   - Thực thi **Phase 4 (Manim CE Execution Engine)** và **Phase 5 (MP4 Artifact Packaging & Cache)**:
     - Băm SHA-256 (`lowered_code + scene_name + quality`) để tái sử dụng phân đoạn đã kết xuất (`cache_hit=True`) theo kiến trúc của `manim.varunrao.com`.
     - Gọi thực thi `/Users/huyhoang/.local/share/mamba/envs/manim/bin/manim render` trong thư mục cô lập với giới hạn thời gian và trích xuất dòng lỗi runtime chính xác (`MC012`).
5. `compiler/templates.py`:
   - Cung cấp 8 mẫu bài toán Manim chuẩn xác: Biến đổi hình học, Định lý Pythagoras, Giải tích Riemann/Đạo hàm, Biến đổi tuyến tính ma trận 2×2, Tổng hợp chuỗi Fourier, Hình học giải tích Conic, Đồ thị thuật toán & Quy hoạch động, Lượng giác trên đường tròn đơn vị.
6. `server.py`:
   - Máy chủ HTTP đa luồng hỗ trợ `/api/health`, `/api/templates`, `/api/compile/check`, `/api/compile/render`, `/api/compile/fix`, `/api/jobs` và `/api/artifacts/<job_id>/<filename>` có hỗ trợ HTTP `Range` (`206 Partial Content`) giúp tua video mượt mà.
7. `web/index.html`, `web/styles.css`, `web/app.js`:
   - Giao diện IDE trình biên dịch Manim kết hợp toàn bộ tính năng đã dịch ngược từ `animg.app/playground` và `manim.varunrao.com/editor` (5-Phase Pipeline Ribbon, Line Gutter báo lỗi/dòng đang phát, Playback-to-Line Sync hai chiều, 4 Tab Inspector Dock: Diagnostics, AST & Symbol Table, Compiler Output & Lowered IR, Compile Jobs History, Capture PNG & Download MP4).
