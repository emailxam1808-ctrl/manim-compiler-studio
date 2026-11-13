# Bản Vẽ Thi Công — Gỡ Bỏ Giới Hạn 300s, Hỗ Trợ Render Thời Gian Vô Hạn (Stage 1: Planner)

## Mục Tiêu
Gỡ bỏ toàn bộ giới hạn thời gian chạy code và thời gian chờ render (`300s` / `600s`) trên cả client (`web/app.js`), HTTP server (`server.py`), compiler/renderer (`compiler/renderer.py`), và static analyzer (`compiler/analyzer.py`, `compiler/diagnostics.py`), để máy chủ và trình duyệt chờ vô hạn cho tới khi Manim kết xuất video xong hoàn toàn.

## Kế Hoạch Thay Đổi Chi Tiết

1. **[web/app.js](file:///Users/huyhoang/Downloads/manim-compiler-studio/web/app.js)**
   - Xoá `maxPollDurationMs = 300_000` và lỗi `"Quá thời gian chờ kết xuất (300 giây)..."` trong `runFullCompileAndRender`.
   - Cho phép vòng lặp `while (!jobPayload.done && jobId)` poll liên tục không giới hạn tổng thời gian cho tới khi `statusPayload.done === true`.
   - Giữ `AbortController` `15_000` ms cho riêng từng HTTP request kiểm tra trạng thái để không treo socket đơn lẻ khi mất gói mạng.

2. **[compiler/renderer.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/compiler/renderer.py)**
   - Đổi chữ ký `_run_manim_subprocess(..., timeout_sec: int | None = None)`: khi `timeout_sec is None or timeout_sec <= 0`, truyền `timeout=None` cho `proc.communicate(...)` (chờ vô hạn đến khi Manim xong).
   - Đổi mặc định `compile_and_render(..., timeout_sec: int | None = None)` và `start_async_compile_job(..., timeout_sec: int | None = None)` sang `None`.
   - Xoá công thức ép sàn `effective_timeout = max(300, ...)`, chỉ áp dụng `effective_timeout = int(timeout_sec)` nếu caller truyền số dương tường minh, ngược lại là `None` (vô hạn).

3. **[server.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/server.py)**
   - Tại `/api/compile/start` và `/api/compile/render` (`/api/playground/render`, `/api/public/compile`): không mặc định `timeout_sec = 600` nữa; mặc định là `None` (chạy vô hạn trừ khi request truyền `timeout_sec > 0`).

4. **[compiler/analyzer.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/compiler/analyzer.py) & [compiler/diagnostics.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/compiler/diagnostics.py)**
   - Gỡ bỏ trần `> 300` / `> 60` giây đối với `run_time`, `self.wait()`, camera `run_time`, và `auto_fix_manim_source`, chỉ kiểm tra `<= 0` không hợp lệ; cập nhật thông điệp `MC008`.

5. **[tests/test_compiler.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/tests/test_compiler.py)**
   - Cập nhật test frontend kiểm chứng không còn `maxPollDurationMs` / `300_000`.
   - Kiểm tra `timeout_sec=None` trong `compile_and_render`, `start_async_compile_job`, `server.py`, và `run_time=900` / `self.wait(600)` hợp lệ.
