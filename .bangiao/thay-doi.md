# NHẬT KÝ THI CÔNG (CODER STAGE 2)

## 1. Tham Chiếu Bản Vẽ
- Bản kế hoạch gốc: [`.bangiao/ke-hoach.md`](file:///Users/huyhoang/Downloads/manim-compiler-studio/.bangiao/ke-hoach.md)
- Trạng thái `## CÂU HỎI CÒN BỎ NGỎ`: `Không có.` (Tiến hành thi công 100% theo kế hoạch).

## 2. Danh Mục Tác Vụ Đã Hoàn Thành

### 2.1. Backend: Chuẩn Hóa AST (`_canonicalize_code_for_cache`) & Tối Ưu Tốc Độ Render (`compiler/renderer.py`, `compiler/analyzer.py`, `compiler/__init__.py`)
1. **Canonical AST Cache Key (`_canonicalize_code_for_cache`)** (sinh mã chuẩn kết hợp `qwen_coder_generate` qua MCP):
   - Phân tích mã nguồn bằng `ast.parse(code)`.
   - Loại bỏ các `Scene` độc lập ở mức top-level không phải là `scene_name` mục tiêu.
   - Xóa các chuỗi docstring đầu module, đầu class và đầu hàm (`_DocstringAndDeadCodeStripper`).
   - Sử dụng `ast.unparse(tree)` để loại bỏ 100% chú thích `# comment`, dòng trống, khoảng trắng thừa và khác biệt dấu nháy đơn/kép.
   - Bổ sung `_compute_legacy_job_id` để giữ khả năng tương thích ngược 100% với toàn bộ kho video đã render trong `jobs/` trước đó.
2. **Bỏ Qua Toàn Bộ Bước Rasterize Khung Hình Cairo Thừa Khi `skip_animations=True` (`MANIM_RUNTIME_LAUNCHER`)**:
   - Vá trực tiếp `CairoRenderer.save_static_frame_data`, `CairoRenderer.render`, `CairoRenderer.update_frame`, và `Scene.play_internal` trong tiến trình con:
     - Khi một hoạt ảnh con (`self.play(...)`) đã có sẵn trong `partial_movie_files` (`self.skip_animations == True`), bỏ qua toàn bộ vòng lặp nội suy khung hình (`t` từ `0` đến `self.duration`) và bỏ qua việc vẽ bề mặt Cairo 1920x1080 (`ignore_skipping=True`), nhảy thẳng tới trạng thái cuối (`scene.update_to_time(scene.duration)`) trong `0.0001s`.
   - Khởi tạo lười (`_get_vn_tex_template()`) chỉ khi có chữ tiếng Việt trong `Tex`/`MathTex`.
3. **Tối Ưu Liên Kết Cache SVG (`media_dir / "texts"` & `media_dir / "Tex"`)**:
   - Tách riêng kiểm tra `has_tex` (`MathTex`/`Tex`) và `has_text` (`Text`/`MarkupText`) để mọi đối tượng `Text(...)` đều tái sử dụng kho SVG/Cairo toàn cục `_global_manim_cache/texts` ngay cả khi cảnh không dùng LaTeX.
4. **Tối Ưu `resolve_manim_executable`, `resolve_manim_python`, `needs_vietnamese_tex` và `_LegacyManimGLTransformer`**:
   - Gắn `@functools.lru_cache(maxsize=4)` cho hàm dò tìm đường dẫn nhị phân Manim/Python.
   - Thoát nhanh $O(1)$ với `code.isascii()` trong `needs_vietnamese_tex`.
   - Chỉ gọi `ast.parse` cho `_LegacyManimGLTransformer` trong `compiler/analyzer.py` khi mã nguồn thực sự chứa từ khóa ManimGL cũ (`CONFIG`, `ShowCreation`, `TexMobject`, `TextMobject`, `GraphScene`).

### 2.2. Frontend: Tự Động Lưu Source Code Trước Khi Đóng Tab & Cắt Bỏ Request Thừa (`web/app.js`, `web/index.html`)
1. **Tự Động Lưu Trước Khi Đóng Tab (`beforeunload`, `pagehide`, `visibilitychange`, `input`)**:
   - Lưu đồng bộ vào `localStorage` (`manim_studio_workspace_v1` và `manim_studio_autosave_code`) gồm: `code`, `selectedScene`, `quality`, `currentTemplateId`, `formulaBadge`, `cursorStart`, `cursorEnd`, `lastRenderedCode`, `lastRenderedScene`, `lastRenderedQuality`, `lastRenderedResult`, `savedAt`.
   - Hiển thị trạng thái lưu tự động theo thời gian thực tại `#autosaveStatusText` trên thanh trạng thái dưới trình soạn thảo (`web/index.html`).
   - Khi mở lại Tab (`init()`), tự động khôi phục mã nguồn, vị trí con trỏ và bản xem trước video 1080p gần nhất ngay lập tức (`0ms`), không ghi đè bằng template mặc định và không tự ý ép chạy render nặng nếu người dùng đang gõ dở mã chưa bấm Kết xuất.
2. **Loại Bỏ Các Lần Kiểm Tra / Thử Nghiệm Thừa**:
   - Xóa 6 lệnh `await runAstCheck()` dư thừa ngay trước `await runFullCompileAndRender()`.
   - Sửa lỗi hủy bộ đếm `clearTimeout(state.checkDebounceTimer)` và hủy request `/api/compile/check` đang bay bằng `AbortController` ngay khi nhấn Kết xuất.
   - Bỏ qua việc gọi API `/api/compile/check` khi người dùng chỉ đang gõ trong dòng chú thích `# comment` (`isSingleLineCommentOnlyEdit`).
   - Tái sử dụng ngay kết quả video đang hiển thị ở phía client nếu người dùng bấm Kết xuất lại khi chỉ mới sửa `# comment` hoặc khoảng trắng (`normalizeCodeClient`).
