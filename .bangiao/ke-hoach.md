# BẢN KẾ HOẠCH THI CÔNG: TỐI ƯU HOÁ TỐC ĐỘ RENDER VIDEO (<150 DÒNG CODE TRONG 1-2 PHÚT)

## CÂU HỎI CÒN BỎ NGỎ
*(Không có. Toàn bộ yêu cầu kỹ thuật và phạm vi tối ưu đã được phân tích rõ ràng từ codebase và cấu trúc hệ thống).*

---

## 1. MỤC TIÊU DỰ ÁN
- **Mục tiêu chính**: Tối ưu hóa toàn diện thời gian kết xuất video Manim 1080p, đặc biệt cho các đoạn mã dưới 150 dòng code (chiếm >90% trường hợp sử dụng trong Playground), đảm bảo hoàn thành trong vòng **1 đến 2 phút** (trên máy chủ cloud) và **dưới 3-5 giây** (trên máy local).
- **Loại bỏ triệt để các bước không cần thiết**:
  1. Loại bỏ việc phân tích AST & Semantic lặp lại 2 lần (`analyze_manim_source`) giữa luồng async và worker thread.
  2. Vô hiệu hóa quá trình quét plugin (`manim.plugins` entrypoint discovery) và kiểm tra cập nhật mạng của Manim CE khi khởi động.
  3. Bỏ qua việc tạo symlink và thư mục bộ nhớ đệm LaTeX (`Tex`, `texts`) đối với các đoạn code không sử dụng `MathTex` / `Tex`.
  4. Thay thế thuật toán duyệt cây thư mục đệ quy `rglob("*.mp4")` bằng việc kiểm tra trực tiếp đường dẫn xác định $O(1)$ của file MP4 đầu ra.
  5. Hủy bỏ timer AST check debounce đang chờ khi người dùng nhấn nút Render trên giao diện web.
  6. Áp dụng cơ chế polling lũy tiến (progressive polling: 300ms -> 500ms -> 800ms -> 1000ms) trên frontend giúp video hiển thị ngay khi vừa hoàn thành mà không phải chịu độ trễ chờ vòng lặp 1.2s.
- **Ràng buộc bất biến**:
  - Giữ nguyên chất lượng 1080p Full HD (1920×1080), không logo, không watermark.
  - Tuân thủ tuyệt đối quy tắc KHÔNG SỬ DỤNG CSS GRADIENT trong `web/styles.css` và `web/index.html`.
  - Bộ kiểm thử unit tests phải pass 100% không có hồi quy (regression).

---

## 2. NGUYÊN NHÂN GÂY TRỄ & CÁC BƯỚC KHÔNG CẦN THIẾT CẦN BỎ QUA

| Thành phần | Bước hiện tại gây chậm | Giải pháp tối ưu | Thời gian tiết kiệm dự kiến |
| :--- | :--- | :--- | :--- |
| **Worker Pipeline** | `start_async_compile_job` gọi `analyze_manim_source`, sau đó `compile_and_render` lại gọi `analyze_manim_source` lần 2. | Truyền `precomputed_analysis` vào `compile_and_render` để dùng lại trực tiếp. | ~10 - 25ms CPU |
| **Manim CE Launcher** | Manim CE tự động duyệt toàn bộ entrypoint packages trên hệ thống tìm plugins + ghi log file ra đĩa. | Đặt `config['plugins'] = []`, `config['log_to_file'] = False`, `config['notify_outdated_version'] = False`. | ~200 - 450ms mỗi lần render |
| **I/O Filesystem** | Luôn tạo thư mục & symlink `Tex` và `texts` cho mọi script kể cả script chỉ vẽ hình/Text. | Kiểm tra `needs_tex`: Nếu code $\le 150$ dòng không chứa `TEX_BACKED_CLASSES`, bỏ qua toàn bộ I/O TeX symlinks. | ~15 - 30ms I/O syscalls |
| **Artifact Resolution** | Dùng `media_dir.rglob("*.mp4")` quét toàn bộ cây thư mục tạm. | Kiểm tra đường dẫn trực tiếp: `media/videos/scene_unit/1080p{fps}/{scene}.mp4` hoặc `media/{scene}.mp4` trước, chỉ fallback nếu cần. | ~10 - 50ms I/O traversal |
| **Frontend Polling** | `web/app.js` chờ cố định `1200ms` giữa các lần kiểm tra trạng thái job. | Polling lũy tiến `300ms, 500ms, 800ms, 1000ms`. | Tiết kiệm ~700 - 900ms độ trễ hiển thị |
| **Debounce Collision** | Nhấn Render khi debounce gõ phím chưa kích hoạt gây 2 request song song. | Hủy bỏ timer debounce AST ngay khi gọi `runFullCompileAndRender()`. | Giảm tải máy chủ & network lag |

---

## 3. PHẠM VI TỆP TIN CẦN CHỈNH SỬA
1. `compiler/renderer.py`:
   - Nâng cấp `compile_and_render` nhận tham số `precomputed_analysis: CompilationResult | None = None`.
   - Bổ sung cấu hình vô hiệu hoá plugins, disk logging vào `MANIM_RUNTIME_LAUNCHER`.
   - Tối ưu bước chuẩn bị workspace: Bỏ qua TeX cache symlink nếu code không dùng LaTeX.
   - Thêm bộ định vị trực tiếp $O(1)$ cho file MP4 kết xuất trước khi quét `rglob`.
   - Kết nối `start_async_compile_job` truyền trực tiếp `static_res` vào `compile_and_render`.
2. `web/app.js`:
   - Hủy bỏ `astDebounceTimer` trước khi render.
   - Cải tiến vòng lặp polling sang dạng lũy tiến nhanh.
3. `tests/test_compiler.py`:
   - Thêm test case xác nhận tái sử dụng `precomputed_analysis`.
   - Thêm test case kiểm tra việc bỏ qua TeX symlinks khi không có LaTeX.
   - Thêm test case kiểm tra cơ chế định vị MP4 trực tiếp $O(1)$.
   - Chạy toàn bộ test suite đảm bảo 100% pass.

---

## 4. KẾ HOẠCH BÀN GIAO CHO CODER
- Coder (Agent 2) sẽ hiện thực chính xác các mục trong file kế hoạch này.
- Dùng `qwen_coder_generate` để sinh các đoạn mã bổ trợ an toàn.
- Sau khi hoàn thành, ghi nhật ký vào `.bangiao/thay-doi.md`.
