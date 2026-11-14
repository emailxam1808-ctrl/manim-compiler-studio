# Bản Vẽ Thi Công — Chuẩn Hóa Deploy Miễn Phí 24/7 Lên Hugging Face Spaces & Trình Khởi Động (Stage 1: Planner)

## Phạm Vi Thực Hiện Tự Động
Mọi thành phần cấu hình, tương thích container Hugging Face Spaces (Docker, UID 1000, cổng `8765`), script deploy 1 bước và script bật nhanh trên Mac sẽ được hoàn thiện và kiểm thử đầy đủ.
Phần tạo tài khoản Hugging Face và nhập Access Token thuộc quyền xác thực của người dùng (không vượt qua bước đăng ký/xác minh người dùng).

## Các Tập Tin Sửa / Tạo Mới
1. **[README.md](file:///Users/huyhoang/Downloads/manim-compiler-studio/README.md)**
   - Khai báo YAML frontmatter chuẩn Hugging Face Spaces (`sdk: docker`, `app_port: 8765`, `title: Ghet Manim Nhung phai hoc`, `pinned: false`).
   - Ghi rõ hướng dẫn deploy 1 bước bằng `./deploy_huggingface.sh` và lưu ý không tốn phí.
2. **[Dockerfile](file:///Users/huyhoang/Downloads/manim-compiler-studio/Dockerfile)**
   - Bổ sung `ENV HOME=/tmp MPLCONFIGDIR=/tmp/matplotlib XDG_CACHE_HOME=/tmp/cache` và `chmod -R a+rX /app` để container chạy ổn định dưới UID `1000` (tiêu chuẩn của Hugging Face Spaces) hoặc `root`.
3. **[server.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/server.py)**
   - Thêm hàm `resolve_bind_config()` đọc `MANIM_STUDIO_PORT` hoặc biến môi trường `PORT` mặc định của nền tảng cloud (fallback `8765`).
4. **[deploy_huggingface.sh](file:///Users/huyhoang/Downloads/manim-compiler-studio/deploy_huggingface.sh)**
   - Tự động gọi `https://huggingface.co/api/whoami-v2`, tạo/kiểm tra Space Docker qua `https://huggingface.co/api/repos/create`, đẩy mã nguồn bằng `GIT_ASKPASS` tạm thời (tự xoá khi thoát, không ghi token vào `.git/config`).
5. **[start_public.command](file:///Users/huyhoang/Downloads/manim-compiler-studio/start_public.command)**
   - Script nhấp đúp trên macOS để tự bật `server.py` + Cloudflare Quick Tunnel miễn phí khi dùng trên máy Mac.
6. **[tests/test_compiler.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/tests/test_compiler.py)**
   - Kiểm tra cấu hình HF Spaces (`README.md`, `Dockerfile`), `resolve_bind_config()`, và kiểm tra cú pháp `bash -n` cho hai script shell.
