---
title: Ghet Manim Nhung Phai Hoc
emoji: 📐
colorFrom: green
colorTo: green
sdk: docker
app_port: 8765
pinned: false
---

# Ghét Manim Nhưng phải học — 1080p Manim Studio

Trình biên dịch & kết xuất hoạt ảnh toán học Manim Community Full HD `1920×1080`, tích hợp kiểm tra cú pháp AST trước khi render, tự động fallback Unicode khi cần và giao diện chỉnh sửa kiểu VS Code Dark+.

## 1. Deploy Lên ClawCloud Run (Khuyên Dùng Khi Cần Tắt Máy Mac)

ClawCloud Run (`https://run.claw.cloud`) hỗ trợ deploy container qua **App Launchpad** từ image GHCR (`linux/amd64`):

1. Tạo GitHub Classic PAT có quyền `repo` + `workflow` tại `https://github.com/settings/tokens/new`.
2. Chạy script sau trong thư mục dự án:
   ```bash
   ./deploy_github_clawcloud.sh
   ```
3. Đợi GitHub Actions (`.github/workflows/build-ghcr.yml`) build xong image `ghcr.io/<username>/manim-compiler-studio:latest` và đảm bảo Package visibility ở chế độ **Public**.
4. Trên **ClawCloud Run → App Launchpad**, tạo app mới với:
   - **Image Name**: `ghcr.io/<username>/manim-compiler-studio:latest`
   - **Container Port**: `8765`
   - **Memory / CPU**: tối thiểu `2048 MB` / `1 CPU` (do render Manim 1080p cần ~500 MB – 1.5 GB RAM)
   - **Internet Access**: Bật **Public Access**, sau đó mở `<domain-của-bạn>/vi/playground`

> Lưu ý: Hugging Face Docker Spaces hiện yêu cầu gói PRO trả phí (`HTTP 402`), chỉ Static HTML/JS Spaces miễn phí.

## 2. Chạy Trực Tiếp Trên Máy Mac (0 Đồng, Không Giới Hạn)

Nhấp đúp [start_public.command](file:///Users/huyhoang/Downloads/manim-compiler-studio/start_public.command) để khởi động `server.py` tại `http://127.0.0.1:8765/vi/playground` kèm Cloudflare Quick Tunnel công khai.
