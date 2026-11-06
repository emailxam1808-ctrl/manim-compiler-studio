# NHẬT KÝ THI CÔNG: TỐI ƯU HOÁ TỐC ĐỘ RENDER (<150 DÒNG CODE TRONG 1-2 PHÚT)

## 1. PHẠM VI & MỤC TIÊU ĐÃ HOÀN TẤT
Đã thi công bám sát 100% bản kế hoạch tại `.bangiao/ke-hoach.md`:
- Vô hiệu hóa các bước trung gian thừa thãi khi render video Manim.
- Tối ưu hóa đường dẫn tệp tin, bỏ qua I/O LaTeX khi không có công thức toán.
- Loại bỏ phân tích AST lặp lại 2 lần giữa API async và thread xử lý.
- Tối ưu hóa chu kỳ polling trên frontend để giảm độ trễ hiển thị video.

---

## 2. CHI TIẾT CÁC TỆP ĐÃ CHỈNH SỬA

### 1. `compiler/renderer.py`
- **Khởi động Manim CE siêu tốc (`MANIM_RUNTIME_LAUNCHER`)**:
  - Thiết lập `os.environ['MANIM_PLUGINS'] = ''` và `config['plugins'] = []` để triệt tiêu việc quét package entrypoints trên toàn bộ hệ thống Python.
  - Tắt ghi file log ra đĩa `config['log_to_file'] = False`.
  - Tắt kiểm tra phiên bản mới qua mạng `config['notify_outdated_version'] = False`.
- **Định vị MP4 trực tiếp $O(1)$ (`find_rendered_mp4`)**:
  - Sinh hàm `find_rendered_mp4(media_dir: Path, target_scene: str, fps: int = 30) -> Path | None` bằng Qwen2.5-Coder MCP.
  - Ưu tiên kiểm tra trực tiếp các đường dẫn dự đoán xác định:
    `media/videos/scene_unit/1080p{fps}/{target_scene}.mp4`,
    `media/videos/scene_unit/{fps}fps/{target_scene}.mp4`,
    `media/{target_scene}.mp4`.
  - Tránh duyệt đệ quy toàn bộ thư mục bằng `rglob` khi file đã nằm ở vị trí chuẩn.
- **Tái sử dụng kết quả phân tích AST (`precomputed_analysis`)**:
  - Nâng cấp `compile_and_render(..., precomputed_analysis: CompilationResult | None = None)`.
  - Khi luồng `start_async_compile_job` đã hoàn tất Phase 1-3, kết quả `static_res` được truyền thẳng vào `compile_and_render`, tiết kiệm 100% thời gian biên dịch lại AST.
- **Bỏ qua thao tác I/O TeX Cache không cần thiết**:
  - Kiểm tra `has_tex = any(cls_name in effective_code for cls_name in TEX_BACKED_CLASSES)`.
  - Nếu code không có LaTeX, bỏ qua hoàn toàn việc tạo thư mục và symlink `Tex` và `texts`.
  - Chỉ tạo symlink `partial_movie_files` cho đúng FPS mục tiêu (`1080p30` hoặc `1080p60`).
- **Tối ưu hóa ghi file diagnostics**:
  - Chỉ ghi `runtime_diagnostics.json` ra đĩa nếu danh sách chẩn đoán thực sự có dữ liệu (`if result.diagnostics:`).

### 2. `compiler/__init__.py`
- Xuất khẩu hàm `find_rendered_mp4` trong `__all__` phục vụ kiểm thử và gọi ngoại vi.

### 3. `web/app.js`
- **Hủy bỏ debounce dư thừa**:
  - Xóa timer `state.astDebounceTimer` ngay khi kích hoạt `runFullCompileAndRender()`, tránh việc gửi request `/api/compile/check` vô ích khi đang chuẩn bị render.
- **Polling lũy tiến nhanh (Progressive Polling)**:
  - Thay thế chu kỳ chờ cố định `1200ms` bằng chu kỳ lũy tiến: `300ms, 300ms, 600ms, 600ms, 1000ms...`.
  - Giúp các video ngắn hoàn thành trong 1-3 giây hiển thị ngay lập tức lên màn hình, tiết kiệm 700 - 900ms độ trễ không cần thiết.

---

## 3. BÀN GIAO CHO TESTER (AGENT 3)
- Tester có thể tiến hành viết các test case kiểm thử:
  1. Kiểm tra hàm `find_rendered_mp4` định vị file trực tiếp.
  2. Kiểm tra `compile_and_render` tái sử dụng `precomputed_analysis`.
  3. Kiểm tra việc bỏ qua TeX cache khi code không chứa LaTeX.
  4. Benchmark thời gian thực thi cho các kịch bản $\le 150$ dòng code.
