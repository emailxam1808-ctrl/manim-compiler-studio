# Kết Quả Kiểm Thử Độc Lập

- **Lệnh chạy**: `/Users/huyhoang/.local/share/mamba/envs/manim/bin/python -m unittest discover -s tests -v`
- **Tổng số test**: 45
- **Trạng thái**: **PASS (45/45 OK, 6.985s)**
- **Phạm vi kiểm tra bổ sung (`test_happy_path_cross_platform_portable_tool_and_zip_builder`)**:
  - Giả lập thư mục `.venv\Scripts\manim.exe` & `python.exe` trên Windows: `resolve_manim_python()` định vị đúng `python.exe` mà không đọc nhầm header PE.
  - `_build_manim_subprocess_env()` trên Windows (`OS=Windows_NT`, `path_sep=";"`): tách và ghép `PATH` bằng `;`, thêm thư mục `Scripts`, TinyTeX Windows, MiKTeX, đặt `PYTHONUTF8=1` và `MANIM_VIETNAMESE_TEX=1`.
  - `launch_studio.venv_layout()`, `launch_studio.pick_launch_port()` (bỏ qua cổng TCP đang bận để chọn cổng kế tiếp), và chạy `launch_studio.py --dry-run` trả JSON mã thoát `0`.
  - `Chay_Mac.command` có quyền thực thi (`+x`) và vượt qua `bash -n`.
  - `build_drive_package.build_zip_package()` tạo file ZIP sạch, `zf.testzip() is None`, chứa đủ launcher/app runtime dưới `Manim-Studio-Tool/`, giữ CRLF cho `.bat`, giữ mode `0o755` cho `Chay_Mac.command`, và không chứa `.git/`, `.bangiao/`, `.manim_builds/`, `saved_animations/`, `__pycache__/`, `.DS_Store`, `.venv/` hay token bí mật nào.
