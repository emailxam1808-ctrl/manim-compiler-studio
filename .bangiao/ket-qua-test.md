# Kết Quả Kiểm Thử Độc Lập (Stage 3: Tester)

## Lệnh Chạy Thực Tế

```bash
cd /Users/huyhoang/Downloads/manim-compiler-studio && /Users/huyhoang/.local/share/mamba/envs/manim/bin/python -m unittest discover -s tests -v
```

## Kết Quả

- Tổng số test: **41 tests**
- Thời gian thực thi: **6.173s**
- Trạng thái: **OK** (`41/41 PASS`, không bỏ qua test nào)

## Các Ca Kiểm Thử Bổ Sung Chống Lag

1. **`test_happy_path_backend_anti_lag_concurrency_and_http_resilience`** ([test_compiler.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/tests/test_compiler.py))
   - Kiểm tra `_RENDER_CONCURRENCY >= 1` và `_RENDER_SEMAPHORE`.
   - Chạy `_run_manim_subprocess` thành công và kiểm tra bắt `subprocess.TimeoutExpired`, dọn sạch process group con, giải phóng semaphore để lệnh tiếp theo chạy bình thường không deadlock.
   - Kiểm tra `ManimHTTPServer` (`daemon_threads=True`, `allow_reuse_address=True`, `request_queue_size >= 64`) và endpoint `/api/compile/status/nonexistent_job_id` trả `status: "not_found"`, `done: false`.

2. **`test_happy_path_frontend_anti_lag_optimizations_and_node_benchmark`** ([test_compiler.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/tests/test_compiler.py))
   - Xác minh không còn `code.slice(` trong nhánh định danh của `highlightPythonVSCode`, dùng sticky `nextSymRegex` / `eqCheckRegex`, memoization `lastHighlightedCode`, tái sử dụng node gutter (`gutterLineNodes`, `updateGutterLineClasses`), `scheduleEditorVisualSync`, `compactRenderResult`, `scheduleWorkspaceSave`, giới hạn polling (`restartAttempts`, `maxRestartRetries`, `maxPollDurationMs`, `AbortController`) và `{ passive: true }` cho `scroll`.
   - Kiểm tra 0 CSS gradient trong `web/styles.css` và `web/index.html`.
   - Chạy `node --check web/app.js` và benchmark thực tế `highlightPythonVSCode` trong Node.js trên 300 dòng mã Manim dưới ngưỡng 200ms.
