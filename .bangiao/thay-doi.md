# Nhật Ký Thi Công — Cấu Hình Deploy Miễn Phí 24/7 Hugging Face Spaces & Trình Khởi Động (Stage 2: Coder)

## Tập Tin Đã Tạo / Sửa Đổi

1. **[README.md](file:///Users/huyhoang/Downloads/manim-compiler-studio/README.md)**
   - Bổ sung YAML frontmatter Hugging Face Spaces (`sdk: docker`, `app_port: 8765`, `title: Ghet Manim Nhung Phai Hoc`, `pinned: false`) và hướng dẫn deploy.

2. **[Dockerfile](file:///Users/huyhoang/Downloads/manim-compiler-studio/Dockerfile)**
   - Bổ sung `ENV HOME=/tmp`, `ENV MPLCONFIGDIR=/tmp/matplotlib`, `ENV XDG_CACHE_HOME=/tmp/cache` và `chmod -R a+rX /app` để tương thích với container chạy UID `1000` trên Hugging Face Spaces.

3. **[server.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/server.py)**
   - Thêm hàm `resolve_bind_config()` hỗ trợ ưu tiên `MANIM_STUDIO_PORT`, kế đến `PORT` của cloud host, mặc định `8765`.

4. **[deploy_huggingface.sh](file:///Users/huyhoang/Downloads/manim-compiler-studio/deploy_huggingface.sh)** (đã cấp quyền `+x`)
   - Script đẩy tự động lên Hugging Face Docker Space qua REST API (`/api/whoami-v2`, `/api/repos/create`) và `GIT_ASKPASS` tạm thời (không lưu token vào git config hay lịch sử shell).

5. **[start_public.command](file:///Users/huyhoang/Downloads/manim-compiler-studio/start_public.command)** (đã cấp quyền `+x`)
   - Script khởi động nhanh trên macOS: mở `server.py` tại cổng `8765` kèm `cloudflared tunnel` miễn phí.
