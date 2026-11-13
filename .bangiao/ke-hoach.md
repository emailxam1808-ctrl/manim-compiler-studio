# BẢN KẾ HOẠCH KHẮC PHỤC LAG & KHỞI ĐỘNG LẠI HỆ THỐNG (PLANNER STAGE 1)

## CÂU HỎI CÒN BỎ NGỎ
Không có.

---

## 1. Kết Quả Chẩn Đoán Nguyên Nhân Gây Lag
Qua kiểm tra trực tiếp trên tiến trình máy cục bộ (`ps aux`, `top`, `vm_stat`), nhật ký `flyctl logs` trên `manimlocal.fly.dev`, cùng mã nguồn [`web/app.js`](file:///Users/huyhoang/Downloads/manim-compiler-studio/web/app.js), [`compiler/renderer.py`](file:///Users/huyhoang/Downloads/manim-compiler-studio/compiler/renderer.py) và [`server.py`](file:///Users/huyhoang/Downloads/manim-compiler-studio/server.py):

1. **Vòng lặp Polling vô tận khi máy chủ / VM Fly.io khởi động lại (`web/app.js`)**:
   - Máy Fly.io trial tự động tạm dừng/khởi động lại sau mỗi ~5 phút (`Trial machine stopping`).
   - Trong `runFullCompileAndRender()`, nếu `/api/compile/status/<jobId>` trả về `"not_found"` sau khi `restartRetried` đã bật `true`, vòng `while (!jobPayload.done && jobId)` tiếp tục lặp vô hạn 1 giây/lần, khóa chết nút `Kết xuất` và làm tab trình duyệt treo spinner.
2. **Nghẽn cổ chai giao diện gõ code & phát video (`web/app.js`)**:
   - `highlightPythonVSCode()` gọi `code.slice(lastIndex)` trên **mọi định danh**, gây phân bổ chuỗi $O(N^2)$ mỗi lần gõ phím.
   - `saveWorkspaceToStorage()` chạy đồng bộ trên từng ký tự (`input`), thực hiện `JSON.stringify` toàn bộ `state.lastRenderedResult` kích thước lớn (gồm cả log Manim stdout, IR `lowered_code`, bảng `symbols`) và ghi đúp xuống `localStorage`.
   - Khi phát video (`timeupdate`), `setActiveBeat()` gọi `renderLineGutter()` -> gọi lại `syncSyntaxHighlight()`, xóa và vẽ lại toàn bộ DOM highlight code + line gutter liên tục dù mã nguồn không đổi.
   - `await Promise.all([refreshJobsHistory(), refreshSavedAnimations()])` chạy chắn trước khi ẩn màn hình loading (`videoRenderingOverlay`), làm chậm hiển thị video dù đã render xong.
3. **Thiếu giới hạn đồng thời & dọn dẹp tiến trình con (`compiler/renderer.py`, `server.py`)**:
   - Nếu nhiều yêu cầu render kích hoạt song song, nhiều tiến trình `manim` + `ffmpeg` tranh chấp CPU/RAM trên VM 2 vCPU / 2GB RAM.
   - Khi quá hạn (`TimeoutExpired`), `subprocess.run` không giết cả nhóm tiến trình con (`start_new_session` + `os.killpg`), có thể để sót tiến trình `ffmpeg`/`xelatex` chạy ngầm.
   - `ThreadingHTTPServer` trong `server.py` cần bật `daemon_threads = True`, `allow_reuse_address = True`, `request_queue_size = 64` và bỏ qua an toàn lỗi ngắt kết nối client (`BrokenPipeError` / `ConnectionResetError`).

---

## 2. Thiết Kế Giải Pháp & Tệp Cần Sửa

### 2.1. Tối Ưu Frontend Chống Lag & Chống Treo (`web/app.js`)
1. **Tokenizer $O(N)$ không cắt chuỗi thừa (`highlightPythonVSCode`)**:
   - Thay `code.slice(lastIndex).match(...)` bằng Sticky RegExp (`/\s*([(=:])/y` và `/\s*==/y` với `lastIndex`), loại bỏ hoàn toàn cấp phát chuỗi phụ trong vòng lặp token.
2. **Tách Biệt Tô Màu Cú Pháp & Cập Nhật Gutter Theo Lớp (`syncSyntaxHighlight`, `renderLineGutter`, `updateGutterStates`)**:
   - Ghi nhớ `state.lastHighlightedCode`; chỉ phân tích & cập nhật `codeHighlightBody.innerHTML` khi `code` thực sự thay đổi.
   - Ghi nhớ `state.lastGutterSignature` (số dòng + signature diagnostics); khi chỉ thay đổi dòng con trỏ (`updateCursorStatus`) hoặc nhịp đang chạy video (`setActiveBeat`), chỉ cập nhật class CSS trực tiếp trên từng `.gutter-line` thay vì xây lại toàn bộ HTML.
   - Gom lịch vẽ lại editor qua `requestAnimationFrame` (`scheduleEditorVisualSync`) khi người dùng gõ/dán nhanh.
3. **Lưu `localStorage` Nhẹ & Bất Đồng Bộ Khi Gõ (`compactRenderResult`, `scheduleWorkspaceSave`)**:
   - Nén `lastRenderedResult` trước khi lưu xuống `localStorage` (bỏ `compiler_stdout`, `compiler_stderr`, `lowered_code`, `symbols` cồng kềnh).
   - Khi gõ phím (`input`), debounce `scheduleWorkspaceSave()` 180ms để không khựng UI; vẫn ghi đồng bộ ngay lập tức trên `beforeunload`, `pagehide`, `visibilitychange` (hidden), đổi mẫu template, và khi nhấn Kết xuất.
4. **Giới Hạn Vòng Lặp Poll & Giải Phóng Overlay Ngay Lập Tức (`runFullCompileAndRender`)**:
   - Cho phép tối đa 2 lần tự khởi động lại job khi gặp `not_found` và tổng thời gian poll tối đa `600s` (gắn `AbortController` timeout cho mỗi request poll); thoát gọn và mở khóa nút Kết xuất nếu vượt ngưỡng.
   - Ẩn `videoRenderingOverlay` và phát video **ngay lập tức** trước khi gọi `refreshJobsHistory()` / `refreshSavedAnimations()` ở chế độ nền.

### 2.2. Bảo Vệ Tài Nguyên Backend & Khởi Động Lại Máy Chủ (`compiler/renderer.py`, `server.py`)
1. **Hàm `_run_manim_subprocess` & Giới Hạn Đồng Thời (`compiler/renderer.py`)**:
   - Dùng `threading.BoundedSemaphore` (`1` slot trên máy <=2 CPU, `2` slot trên máy >=3 CPU) chỉ bao quanh phần chạy tiến trình con `manim` thực thụ (Cache HIT và AST check giữ nguyên tốc độ `0ms` không khóa).
   - Chạy tiến trình con với `start_new_session=True`; khi timeout hoặc lỗi, dọn sạch toàn bộ process group bằng `os.killpg` để không bao giờ để lại tiến trình con `ffmpeg` / `xelatex` ăn CPU ngầm.
2. **Tối Ưu `ManimHTTPServer` (`server.py`)**:
   - Kế thừa `ThreadingHTTPServer` với `daemon_threads = True`, `allow_reuse_address = True`, `request_queue_size = 64` và hàm `handle()`/`finish()` an toàn với `BrokenPipeError`/`ConnectionResetError`.
3. **Khởi Động Lại Hoàn Toàn Cả 2 Môi Trường**:
   - Dừng sạch và khởi động lại `server.py` nội bộ (`http://127.0.0.1:8765`).
   - Triển khai & khởi động lại máy chủ công khai `https://manimlocal.fly.dev`.

---

## 3. Chiến Lược Kiểm Thử (Stage 3: Tester)
- Kiểm tra cú pháp JavaScript (`node --check web/app.js`).
- Viết thêm unit test trong [`tests/test_compiler.py`](file:///Users/huyhoang/Downloads/manim-compiler-studio/tests/test_compiler.py) xác minh:
  1. `_run_manim_subprocess` + `_RENDER_SEMAPHORE` + `os.killpg` trong `compiler/renderer.py` và `daemon_threads = True` trong `server.py`.
  2. Tối ưu chống lag frontend (`nextSymRegex` sticky RegExp trong `highlightPythonVSCode`, `lastHighlightedCode` memoization, `compactRenderResult`, `scheduleWorkspaceSave`, `maxRestartRetries` trong `runFullCompileAndRender`) và benchmark `highlightPythonVSCode` trên mã nguồn 300 dòng qua Node.js.
- Chạy toàn bộ test suite `unittest` đạt 100% PASS.
