# Nhật Ký Thi Công - Đóng Gói Công Cụ Đa Nền Tảng (Windows & macOS)

## Các File Đã Chỉnh Sửa
1. `compiler/renderer.py`:
   - Bổ sung `_is_executable_file()` tương thích Windows & POSIX.
   - Cập nhật `resolve_manim_python()` hỗ trợ `.exe`, `python3.exe`, symlink target và tránh đọc nhầm PE/Mach-O binary dưới dạng text shebang.
   - Cập nhật `resolve_manim_executable()` ưu tiên `MANIM_EXECUTABLE`, thư mục `.venv/Scripts|bin` cục bộ, `sys.executable.parent` và fallback `importlib.util.find_spec("manim")`.
   - Thêm `_build_manim_subprocess_env()` dùng `os.pathsep` thay cho dấu `:` cứng, hỗ trợ đường dẫn TinyTeX/MiKTeX Windows & macOS, gắn `PYTHONUTF8=1` và `PYTHONIOENCODING=utf-8`.
   - Bổ sung `encoding="utf-8", errors="replace"` cho `subprocess.Popen` trong `_run_manim_subprocess()` tránh lỗi `cp1252` trên Windows.
2. `compiler/analyzer.py`:
   - Bổ sung đường dẫn Windows TinyTeX/MiKTeX và `os.defpath` trong `ensure_latex_environment()`.
3. `server.py`:
   - Thêm `main()` hỗ trợ `--host`, `--port`, `--open-browser` / `MANIM_OPEN_BROWSER=1` và cấu hình `stdout`/`stderr` UTF-8 an toàn cho Windows console, giữ nguyên 100% contract `resolve_bind_config()` và `create_server()`.
4. `start_public.command` & `.gitignore`:
   - Thay đường dẫn cứng `/Users/huyhoang/...` bằng `$DIR/.venv/bin/python` và `$HOME/...` trong `start_public.command`.
   - Bổ sung `.venv/`, `*.zip`, `.pytest_cache/` vào `.gitignore`.

## Các File Mới Được Tạo
1. `requirements.txt`: Khai báo `manim>=0.18.0` và `imageio-ffmpeg>=0.5.1`.
2. `launch_studio.py`: Trình khởi chạy & tự cài đặt 1-click đa nền tảng (tự tạo `.venv`, cài Manim + FFmpeg tích hợp nếu thiếu, tự phát hiện server đang chạy hoặc chọn cổng trống từ `8765`, bật `server.py` tại `127.0.0.1` và tự mở trình duyệt tới `/vi/playground`).
3. `Chay_Windows.bat`: Trình khởi chạy 1-click cho Windows 10/11 (tự tìm `.venv` / `py -3` / `python`, tự hỗ trợ `winget install Python.Python.3.12` nếu thiếu Python).
4. `Chay_Mac.command`: Trình khởi chạy 1-click cho macOS Intel & Apple Silicon (tránh dialog Xcode CLT, hỗ trợ `.venv` / mamba / Homebrew, tự giữ Terminal khi có lỗi).
5. `HuongDan_CaiDat_Va_SuDung.txt`: Hướng dẫn cài đặt và xử lý SmartScreen / Gatekeeper bằng tiếng Việt.
6. `build_drive_package.py`: Script đóng gói sạch thành ZIP (`/Users/huyhoang/Downloads/Manim-Studio-Tool-Win-Mac.zip`), loại bỏ toàn bộ `.git/`, `.bangiao/`, `.manim_builds/`, `saved_animations/`, `__pycache__/`, `.venv/`, `.DS_Store`, ép CRLF cho `.bat` và giữ quyền `+x` cho script macOS, kèm `zipfile.testzip()`.
