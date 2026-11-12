# BẢN KẾ HOẠCH THI CÔNG: LƯU TỰ ĐỘNG SOURCE CODE TRƯỚC KHI ĐÓNG TAB & TỐI ƯU HOÁ TỐC ĐỘ RENDER CHỐNG THỬ NGHIỆM DƯ THỪA

## CÂU HỎI CÒN BỎ NGỎ
*(Không có. Toàn bộ yêu cầu kỹ thuật của người dùng đã rõ ràng và đầy đủ).*

---

## 1. MỤC TIÊU DỰ ÁN
1. **Lưu tự động Source Code trước khi đóng Tab (Tab Close Persistence)**:
   - Đảm bảo 100% mã nguồn Python, cấu hình chất lượng (`1080p 30fps`/`60fps`), Scene đang chọn, vị trí con trỏ và trạng thái kết xuất gần nhất được lưu tự động vào `localStorage` ngay khi gõ phím và trước khi người dùng đóng Tab (`beforeunload`, `pagehide`, `visibilitychange`).
   - Khi mở lại Tab hoặc tải lại trang, khôi phục chính xác mã nguồn đang làm việc dở dang cùng video kết xuất gần nhất mà không bị ghi đè bởi template mặc định.
2. **Tiếp tục tối ưu thời gian Render & Triệt tiêu các chỉnh sửa / thử nghiệm không cần thiết**:
   - **Canonical AST Cache**: Chuẩn hoá cây cú pháp AST để mọi chỉnh sửa không làm thay đổi hình ảnh xuất ra (sửa/thêm `# comment`, thêm dòng trống, căn chỉnh khoảng trắng, đổi dấu nháy chuỗi, sửa docstring, hoặc sửa một lớp `Scene` khác không được chọn) đều đạt **Cache Hit 0.00 giây** thay vì phải chạy lại Manim.
   - **CairoRenderer Skip-Animations Fast-Forward**: Khắc phục điểm nghẽn nội tại của Manim CE (`CairoRenderer.update_frame` có `ignore_skipping=True` khiến Manim vẫn rasterize toàn bộ khung hình 1920×1080 của các `self.play` đã cache rồi vứt bỏ). Khi một phân đoạn hoạt ảnh đã nằm trong `partial_movie_files`, bỏ qua 100% bước vẽ Cairo và tua thẳng `Scene.play_internal` tới `t = self.duration`, giúp việc thử nghiệm/tinh chỉnh từng hiệu ứng đơn lẻ nhanh gấp 3–5 lần.
   - **Loại bỏ các vòng lặp kiểm tra & request dư thừa trên Web Client**:
     - Xoá 6 điểm gọi `await runAstCheck()` tuần tự ngay trước `await runFullCompileAndRender()`.
     - Dùng `AbortController` huỷ ngay request `/api/compile/check` đang chờ nếu người dùng nhấn Render, đồng thời huỷ đúng `state.checkDebounceTimer`.
     - Bỏ qua gọi API kiểm tra AST khi người dùng chỉ đang gõ trong dòng `# comment` hoặc khoảng trắng không ảnh hưởng tới mã thực thi.

---

## 2. PHẠM VI TỆP TIN CẦN CHỈNH SỬA

### 1. `compiler/renderer.py`
- Thêm `@functools.lru_cache(maxsize=4)` cho `resolve_manim_executable()` và `resolve_manim_python()` để loại bỏ I/O tìm kiếm nhị phân lặp lại.
- Tối ưu `needs_vietnamese_tex(code)`: trả về `False` tức thì nếu `code.isascii()` hoặc không chứa `TEX_BACKED_CLASSES`.
- Thêm hàm `_canonicalize_code_for_cache(code: str, scene_name: str | None = None) -> str`:
  - Phân tích AST, loại bỏ docstring ở đầu Module/Class/Function và loại bỏ các lớp `Scene` độc lập không phải `scene_name` (nếu không nằm trong chuỗi kế thừa).
  - Xuất mã chuẩn hoá qua `ast.unparse(tree)` để dùng trong `_compute_job_id`, giúp miễn nhiễm với mọi chỉnh sửa comment, khoảng trắng, định dạng.
  - Giữ kiểm tra tương thích ngược với `legacy_job_id` (băm chuỗi thô) để tái sử dụng các file `.mp4` đã có sẵn trong `.manim_builds/`.
- Nâng cấp `MANIM_RUNTIME_LAUNCHER`:
  - Khởi tạo lười (lazy-init) `_VN_TEX_TEMPLATE` chỉ khi chuỗi TeX có ký tự non-ASCII.
  - Bổ sung bộ tăng tốc `CairoRenderer` & `Scene.play_internal`: khi `skip_animations` bật (phân đoạn `self.play` đã có trong cache `partial_movie_files`), bỏ qua hoàn toàn `save_static_frame_data`, `render`, `update_frame` và nhảy thẳng tới trạng thái cuối `self.update_to_time(self.duration)`.
- Tách riêng điều kiện liên kết symlink `media_dir / "Tex"` (khi có `TEX_BACKED_CLASSES`) và `media_dir / "texts"` (khi có `Text`, `MarkupText`, `Code`, `Paragraph` hoặc TeX), đồng thời bỏ các lệnh `.mkdir()` dư thừa trong mỗi lần gọi.

### 2. `compiler/analyzer.py`
- Trong Phase 3 (`analyze_manim_source`), chỉ chạy `ast.parse` + `_LegacyManimGLTransformer` khi mã nguồn thực sự có chứa từ khoá ManimGL cũ (`LEGACY_MANIMGL_REPLACEMENTS`), tiết kiệm 1 lượt parse và duyệt cây AST cho 99% kịch bản chuẩn.

### 3. `web/index.html` & `web/app.js`
- Trong `web/index.html`: Thêm chỉ báo trạng thái lưu tự động `#autosaveStatusText` trên thanh trạng thái trình soạn thảo.
- Trong `web/app.js`:
  - Cài đặt cơ chế lưu trữ `STORAGE_KEY = "manim_studio_workspace_v1"` và `"manim_studio_autosave_code"`.
  - Đăng ký sự kiện `beforeunload`, `pagehide`, `visibilitychange` và lưu tức thời khi chỉnh sửa code, đổi chất lượng, đổi Scene, chọn Template, hoặc dùng AI Auto-Fix.
  - Khi khởi tạo `init()`, ưu tiên khôi phục mã nguồn và kết quả render đã lưu từ `localStorage`; nếu mã nguồn đang sửa dở (chưa render), chỉ chạy `runAstCheck()` mà không tự động ép render lại toàn bộ video khi mở Tab.
  - Loại bỏ 6 lệnh `await runAstCheck()` dư thừa trước `runFullCompileAndRender()`.
  - Bỏ qua gọi API `/api/compile/check` khi người dùng chỉ gõ trong `# comment` hoặc khoảng trắng cùng dòng; huỷ request check đang bay bằng `AbortController` khi nhấn Render.

### 4. `tests/test_compiler.py`
- Bổ sung các bài kiểm thử tự động:
  1. Kiểm tra `_canonicalize_code_for_cache` và `_compute_job_id`: thêm/sửa `# comment`, dòng trống, khoảng trắng, docstring phải cho cùng `job_id` và đạt `cache_hit = True` tức thì.
  2. Kiểm tra cơ chế lưu tự động mã nguồn trước khi đóng Tab (`beforeunload`, `pagehide`, `localStorage`) trong `web/app.js` và `web/index.html`.
  3. Kiểm tra bộ tăng tốc `CairoRenderer` skip-animations fast-forward trong `MANIM_RUNTIME_LAUNCHER`.

---

## 3. BÀN GIAO CHO CODER (AGENT 2)
Coder tiến hành thi công bám sát 100% kế hoạch này, sử dụng `qwen_coder_generate` cho các hàm chuẩn hoá AST và lưu trữ, sau đó ghi nhật ký vào `.bangiao/thay-doi.md`.
