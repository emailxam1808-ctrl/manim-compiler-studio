# NHẬT KÝ THI CÔNG — AGENT 2: CODER (KỸ SƯ THI CÔNG)

## 1. Trạng Thái Thi Công
- Đã kiểm tra `.bangiao/ke-hoach.md`: Không có câu hỏi bỏ ngỏ.
- Đã sử dụng mô hình cục bộ `qwen_coder_generate` (`Qwen2.5-Coder 7B` qua MCP `qwen-coder`) để xây dựng hàm ánh xạ mô tả toán học tiếng Việt/tiếng Anh sang Đặc tả (`Specification`) và mẫu Scene Manim.
- Đã hoàn thành 100% các hạng mục tái tạo `https://animg.app/vi/playground` (phiên bản mở khóa hoàn toàn Pro 1080p Không Giới Hạn).

## 2. Chi Tiết Thay Đổi Theo File
1. `compiler/renderer.py`:
   - Cấu hình `QUALITY_PRESETS` luôn kết xuất ở độ phân giải **Full HD 1080p (`1920x1080`)** cho mọi chế độ (`1080p · 30 FPS` để lặp nhanh và `1080p · 60 FPS` siêu mượt mặc định).
   - Bổ sung thư mục lưu trữ bền vững `/Users/huyhoang/Downloads/manim-compiler-studio/saved_animations/` và hàm `_persist_to_saved_animations` để tự động lưu mọi video 1080p `.mp4` cùng file `.py` vào máy tính người dùng.
2. `compiler/templates.py` & `compiler/__init__.py`:
   - Cập nhật mẫu `ShapeTransformation` mặc định chuẩn xác theo mã nguồn gốc của `animg.app/vi/playground`.
   - Bổ sung phân loại `subject` và `audience` (`educators`, `students`, `youtube`) cho kho thư viện bài toán.
   - Bổ sung hàm `generate_manim_from_prompt(prompt, subject, model)` phục vụ tính năng **Tạo bằng AI (`Creator`)**.
3. `server.py`:
   - Phục vụ `/logo.svg` chuẩn của AnimG.
   - Thêm `/api/playground/usage` (luôn trả về `plan: "pro"`, `unlimited: true`, `remaining: 999999`, `resolution: "1920x1080"`, `watermark: false`).
   - Thêm `/api/creator/generate`, `/api/saved-animations`, `/api/library` và hỗ trợ toàn bộ đường dẫn `/vi/playground`, `/playground`, `/creator`, `/library`, `/examples`.
4. `web/index.html`, `web/styles.css`, `web/app.js`:
   - Dựng lại giao diện chuẩn xác của `https://animg.app/vi/playground` kết hợp các tab `Sân chơi`, `Tạo (AI)`, `Thư viện`, `Ví dụ`, `Tác phẩm của tôi (1080p)` và chuyển đổi song ngữ `🇻🇳 Tiếng Việt` / `🇺🇸 English`.
   - Thiết kế bảng màu phẳng hiện đại, trẻ trung, năng động (`#00ED64`, `#00684A`, `#001E2B`, `#FFFFFF`, `#F6F9F8`, `#FF5A36`, `#2563EB`) — **hoàn toàn không sử dụng bất kỳ thuộc tính `gradient` nào**.
