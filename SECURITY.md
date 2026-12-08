# Security Policy

## Mô hình bảo mật của Manim Compiler Studio

**Manim Compiler Studio** được thiết kế ưu tiên chạy cục bộ (`127.0.0.1:8765`) cho nhu cầu học tập và biên dịch hoạt ảnh Manim cá nhân.

Trình phân tích tĩnh AST (`compiler/analyzer.py`, quy tắc `MC002`) chủ động chặn trước các thao tác hệ thống nguy hiểm trong mã người dùng gửi vào Playground:
- Cấm import các module hệ thống/mạng như `os`, `sys`, `subprocess`, `socket`, `shutil`, `pathlib`, `urllib`, `http`, `ctypes`, v.v.
- Cấm các hàm thực thi động như `open`, `eval`, `exec`, `__import__`, `compile`.

> **Lưu ý khi triển khai công khai (Public Server / Docker / Tunnel):** Nếu bạn mở máy chủ ra Internet công khai, hãy luôn chạy ứng dụng trong container tách biệt (`Dockerfile`), không gắn quyền root/host filesystem nhạy cảm và giới hạn tài nguyên CPU/RAM cho container.

## Báo cáo lỗ hổng bảo mật

Nếu bạn phát hiện lỗ hổng vượt sandbox AST hoặc vấn đề bảo mật khác:
1. **Không** đăng khai thác công khai trong Issues.
2. Gửi báo cáo trực tiếp qua email: `hoangftran1808@gmail.com` kèm mô tả chi tiết và bước tái hiện.
3. Chúng tôi sẽ phản hồi sớm nhất có thể để xác nhận và khắc phục.
