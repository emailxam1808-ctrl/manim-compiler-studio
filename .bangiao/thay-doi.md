# Nhật Ký Thi Công — Gỡ Bỏ Giới Hạn 300s (Stage 2: Coder)

## Các Tập Tin Đã Chỉnh Sửa

1. **[web/app.js](file:///Users/huyhoang/Downloads/manim-compiler-studio/web/app.js)**
   - Xoá `maxPollDurationMs = 300_000` và lỗi `"Quá thời gian chờ kết xuất (300 giây)..."`.
   - Vòng lặp `while (!jobPayload.done && jobId)` chờ vô hạn tới khi server trả `done: true`, đồng thời cập nhật phụ đề trạng thái kèm `(không giới hạn thời gian)`.
   - Giữ `AbortController` `15_000` ms cho riêng từng lượt HTTP fetch `/api/compile/status/<jobId>` để tránh treo kết nối đơn lẻ mà không ngắt tiến trình render.

2. **[compiler/renderer.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/compiler/renderer.py)**
   - `_run_manim_subprocess(..., timeout_sec: int | None = None)`: chỉ truyền timeout cho `proc.communicate` khi `timeout_sec > 0`, còn `None` (mặc định) thì chờ vô hạn.
   - Đổi mặc định `compile_and_render(..., timeout_sec: int | None = None)` và `start_async_compile_job(..., timeout_sec: int | None = None)`.
   - Xoá hoàn toàn công thức `effective_timeout = max(300, ...)`, để `effective_timeout = None` theo mặc định.

3. **[server.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/server.py)**
   - Thêm helper `_parse_optional_timeout(raw_val)` và dùng cho `/api/compile/start` và `/api/compile/render` (`/api/playground/render`, `/api/public/compile`), không còn ép mặc định `600` giây.

4. **[compiler/analyzer.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/compiler/analyzer.py) & [compiler/diagnostics.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/compiler/diagnostics.py)**
   - Gỡ bỏ giới hạn trần `> 300` giây của `MC008` đối với `run_time`, `self.wait()`, camera `run_time` và trần `> 60` giây trong `auto_fix_manim_source`, chỉ kiểm tra giá trị `<= 0`.
