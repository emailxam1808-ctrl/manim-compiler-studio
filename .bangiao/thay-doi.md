# Nhật Ký Thi Công — Tối Ưu Chống Lag & Phục Hồi Hệ Thống (Stage 2: Coder)

## Danh Sách Tập Tin Đã Sửa Đổi

1. **[/Users/huyhoang/Downloads/manim-compiler-studio/compiler/renderer.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/compiler/renderer.py)**
   - Thêm hằng `_RENDER_CONCURRENCY` (`1` nếu CPU `<= 2`, ngược lại `2`) và `_RENDER_SEMAPHORE = threading.BoundedSemaphore(_RENDER_CONCURRENCY)` để chống tràn CPU/RAM khi render đồng thời.
   - Thêm `_terminate_process_group(proc)` (gửi `SIGTERM` rồi `SIGKILL` tới toàn bộ process group `os.killpg`) và `_run_manim_subprocess(cmd, cwd, env, timeout_sec)` (tạo process group riêng bằng `start_new_session=True`, chạy dưới `_RENDER_SEMAPHORE`, dọn sạch tiến trình con `ffmpeg`/`xelatex` nếu timeout hoặc lỗi).
   - Thay thế 2 lệnh gọi `subprocess.run` trong `compile_and_render` bằng `_run_manim_subprocess`.

2. **[/Users/huyhoang/Downloads/manim-compiler-studio/server.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/server.py)**
   - Thay `ThreadingHTTPServer` mặc định bằng `ManimHTTPServer(ThreadingHTTPServer)` với `daemon_threads = True`, `allow_reuse_address = True`, `request_queue_size = 64`.
   - Cấu hình `TCP_NODELAY` trong `setup()`, bọc `handle_one_request` và thêm `_safe_write` để nuốt an toàn `BrokenPipeError` / `ConnectionResetError` khi trình duyệt đóng kết nối sớm.
   - Thêm header `Cache-Control: public, max-age=300` cho phản hồi video `.mp4`.

3. **[/Users/huyhoang/Downloads/manim-compiler-studio/web/app.js](file:///Users/huyhoang/Downloads/manim-compiler-studio/web/app.js)**
   - Sửa `highlightPythonVSCode`: thay thế `code.slice(lastIndex)` (độ phức tạp $O(N^2)$) bằng sticky RegExp `/y` (`nextSymRegex = /\s*([(=:])/y`, `eqCheckRegex = /\s*==/y`) để đạt hiệu năng $O(N)$.
   - Memoize `syncSyntaxHighlight()` qua `state.lastHighlightedCode`, tránh dựng lại `innerHTML` nếu mã không đổi.
   - Tối ưu hóa line gutter: thêm `state.lastGutterSignature`, `state.gutterLineNodes`, hàm `updateGutterLineClasses()` cập nhật class theo từng node DOM (`prevPlayHighlightLines` / `activeCursorLine`) và gọi từ `setActiveBeat()` thay vì dựng lại toàn bộ gutter khi đang phát video.
   - Thêm `scheduleEditorVisualSync()` dùng `requestAnimationFrame` để gộp cập nhật giao diện khi gõ phím.
   - Thêm `compactRenderResult()` (loại bỏ `compiler_stdout`, `compiler_stderr`, `lowered_code`, `symbols` khi lưu xuống `localStorage`) và `scheduleWorkspaceSave(delayMs = 180)` debounce thao tác ghi `localStorage`, đồng thời giữ lưu ngay lập tức trong `saveWorkspaceToStorage()` khi đóng tab (`beforeunload` / `pagehide`).
   - Sửa vòng lặp polling trong `runFullCompileAndRender`: giới hạn tối đa `maxRestartRetries = 2` lần khởi tạo lại job khi gặp `status === "not_found"`, giới hạn tổng thời gian polling `maxPollDurationMs = 300_000`, thêm `AbortController` `12_000` ms cho mỗi request `/api/compile/status/...`, kiểm tra `statusPayload.done && !statusPayload.result`, ẩn `videoRenderingOverlay` ngay lập tức trước khi chạy nền `Promise.allSettled([refreshJobsHistory(), refreshSavedAnimations()])`.
   - Chuyển listener `scroll` của `#codeEditor` sang `{ passive: true }`, và dùng `scheduleWorkspaceSave()` + `scheduleEditorVisualSync()` trong sự kiện `input` và `Tab`.
