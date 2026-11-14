# Kế Hoạch Thi Công: Đóng Gói Manim Studio Chạy Độc Lập Trên Windows & macOS (Tự Mở Localhost)

## CÂU HỎI CÒN BỎ NGỎ
- Không có. Yêu cầu đã rõ ràng: đóng gói `manim-compiler-studio` thành bộ công cụ chạy cục bộ trên cả **Windows** và **macOS** (sẵn sàng tải lên Google Drive gửi bạn bè), có trình khởi chạy 1-click tự kiểm tra/cài đặt môi trường (`manim`, `imageio-ffmpeg`), tự bật server và tự mở trình duyệt tới `http://127.0.0.1:<port>/vi/playground`.

## Mục Tiêu & Phạm Vi
1. **Khắc phục triệt để các lỗi phụ thuộc hệ điều hành (`compiler/renderer.py`, `server.py`)**:
   - `resolve_manim_executable()` & `resolve_manim_python()`: hỗ trợ đầy đủ đường dẫn Windows (`Scripts/manim.exe`, `Scripts/python.exe`, `sys.executable`), macOS/Linux (`bin/manim`, `bin/python3`), biến môi trường `MANIM_EXECUTABLE`, fallback `.venv` cục bộ trong repo, và kiểm tra quyền thực thi phù hợp cả Windows lẫn POSIX.
   - `compile_and_render()`: sửa nối `PATH` dùng `os.pathsep` thay vì hardcoded `:`, bổ sung đường dẫn TinyTeX/MiKTeX đa nền tảng và thư mục chứa `ffmpeg` (kể cả từ `imageio_ffmpeg` hoặc `.venv/Scripts|bin`), đảm bảo Windows không văng lỗi khi tạo symlink chia sẻ cache media (`fallback` an toàn).
   - `server.py`: giữ nguyên contract `resolve_bind_config()` & `create_server()` cho server/Docker, đồng thời hỗ trợ tham số `--open-browser` / `--local-only` và biến môi trường liên quan phục vụ chế độ công cụ desktop.
2. **Trình khởi chạy 1-click & tự động cài đặt (`launch_studio.py`, `Chay_Windows.bat`, `Chay_Mac.command`)**:
   - `launch_studio.py`:
     - Chọn Python tương thích (`>=3.9`), ưu tiên `.venv` cục bộ, env `manim` có sẵn (nếu đã cài), hoặc tạo `.venv` tự động qua `python -m venv .venv` rồi cài `manim` + `imageio-ffmpeg`.
     - Tự cấp `ffmpeg(.exe)` vào `.venv/(Scripts|bin)` từ `imageio_ffmpeg.get_ffmpeg_exe()` nếu máy chưa có `ffmpeg` trong `PATH`.
     - Nếu `http://127.0.0.1:8765/api/health` đang chạy sẵn Manim Studio -> mở thẳng trình duyệt mà không báo lỗi đụng cổng; nếu cổng `8765` bị app khác chiếm -> tự dò cổng trống tiếp theo; mặc định bind `127.0.0.1` khi chạy như desktop tool.
     - Đợi `/api/health` trả `ok: true` rồi tự mở trình duyệt (`webbrowser.open`) tới `http://127.0.0.1:<port>/vi/playground`.
   - `Chay_Windows.bat`: tự tìm `py -3` / `python`, gợi ý/tự cài Python qua `winget` nếu chưa có, rồi gọi `launch_studio.py`.
   - `Chay_Mac.command`: tự tìm `python3` / mamba env / Homebrew Python, thông báo rõ nếu thiếu Python/Gatekeeper, rồi gọi `launch_studio.py`.
   - Cập nhật `start_public.command` an toàn đa máy (ưu tiên `.venv` hoặc `launch_studio.py`, vẫn giữ fallback hợp lệ để không làm gãy test cũ).
   - Tạo `HuongDan_CaiDat_Va_SuDung.txt` tiếng Việt dễ hiểu cho bạn bè tải từ Google Drive.
3. **Đóng gói ZIP sạch để upload Google Drive (`build_drive_package.py`)**:
   - Tạo script đóng gói ZIP (xuất ra `/Users/huyhoang/Downloads/Manim-Studio-Tool-Win-Mac.zip` mặc định) loại bỏ hoàn toàn `.git/`, `.bangiao/`, `.manim_builds/`, `saved_animations/`, `__pycache__/`, `.venv/`, `.DS_Store`, `*.zip` và kiểm tra tính toàn vẹn (`zipfile.testzip()`).
4. **Kiểm thử & Nghiệm thu**:
   - Bổ sung test trong `tests/test_compiler.py` cho Windows/macOS path resolution, `os.pathsep`, `launch_studio.py`, `build_drive_package.py` & launcher scripts.
   - Chạy toàn bộ test suite (`unittest`), chạy rà soát bằng `qwen_coder_review`, xuất `.bangiao/ket-qua-test.md` và `.bangiao/danh-gia.md`.
