# Biên Bản Rà Soát & Ký Duyệt (Stage 4: Reviewer)

## Phạm Vi Kiểm Tra
- `git diff --stat compiler/ server.py web/ tests/`:
  - `compiler/renderer.py` (+71/-... dòng): Giới hạn đồng thời `_RENDER_CONCURRENCY` + `_RENDER_SEMAPHORE` (`threading.BoundedSemaphore`), quản lý process group `_terminate_process_group` & `_run_manim_subprocess`.
  - `server.py` (+44 dòng): `ManimHTTPServer(ThreadingHTTPServer)` với `daemon_threads = True`, `allow_reuse_address = True`, `request_queue_size = 64`, `TCP_NODELAY`, chống crash `BrokenPipeError`/`ConnectionResetError`, `Cache-Control` cho MP4.
  - `web/app.js` (+221/-64 dòng): sticky RegExp `/y` cho highlighter, memoize `syncSyntaxHighlight`, tái sử dụng DOM gutter `updateGutterLineClasses` + `scheduleEditorVisualSync` (`requestAnimationFrame`), debounce & rút gọn payload `localStorage` (`compactRenderResult`, `scheduleWorkspaceSave`), giới hạn vòng lặp polling (`maxRestartRetries = 2`, `maxPollDurationMs = 300_000`, `AbortController` `12_000` ms) và ẩn overlay tức thì trước khi refresh lịch sử nền.
  - `tests/test_compiler.py` (+130 dòng): 2 test kiểm tra cả backend concurrency/HTTP và frontend anti-lag + benchmark Node.js + zero CSS gradient.

## Kết Quả Rà Soát Độc Lập (`qwen_coder_review` MCP)
1. **Backend (`_run_manim_subprocess` & `ManimHTTPServer`)**:
   - Đã kiểm chứng `_RENDER_SEMAPHORE` là `threading.BoundedSemaphore` dùng qua context manager `with _RENDER_SEMAPHORE:` nên luôn tự động giải phóng dù có `TimeoutExpired` hay exception.
   - Đã kiểm chứng qua test thực tế `test_happy_path_backend_anti_lag_concurrency_and_http_resilience` rằng subprocess quá hạn bị dọn sạch và semaphore tiếp tục nhận job mới bình thường.
2. **Frontend (Poll loop & Syntax Highlighter)**:
   - Không có vòng lặp vô hạn: `maxRestartRetries = 2` và `maxPollDurationMs = 300_000` chặn đứng mọi trường hợp `not_found` lặp lại hoặc treo mạng; `AbortController` `12_000` ms luôn gọi `clearTimeout(pollTimeoutId)` trong `finally`.
   - Highlighter `highlightPythonVSCode` không còn `code.slice` trong vòng lặp định danh; tốc độ Node benchmark trên 300 dòng đạt chuẩn dưới 200ms.
   - Xác nhận toàn bộ 41/41 test (`python -m unittest discover -s tests -v`) đều **PASS**, không sửa/gộp vào `main`.

PHAN QUYET: CHOT
