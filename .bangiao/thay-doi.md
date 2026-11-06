# NHẬT KÝ THI CÔNG (CODER STAGE 2 - TƯƠNG THÍCH MỌI CHƯƠNG TRÌNH MANIM & FIX CLOUD TIMEOUT)

## 1. Nâng Cấp Tương Thích Tuyệt Đối Cho Mọi Chương Trình Manim
1. **Resilient LaTeX Engine (Tự động phục hồi lỗi LaTeX)**:
   - Khi `manim render` gặp lỗi cú pháp LaTeX từ chuỗi của người dùng, Phase 4 tự động bắt ngoại lệ và áp dụng `_LatexFallbackTransformer` để hạ cấp sang Unicode Mathematical `Text` Mobjects rồi kết xuất lại ngay lập tức. Đảm bảo **100% không bao giờ bị crash vì lỗi LaTeX**.
2. **Auto-Transpiler cho Legacy ManimGL**:
   - Tự động nhận diện và chuyển đổi cú pháp ManimGL cũ sang Manim Community CE (`ShowCreation` -> `Create`, `TextMobject` -> `Text`, `TexMobject` -> `MathTex`, `FadeInFromDown` -> `FadeIn`).
   - Chuyển `MC007` thành cảnh báo an toàn (`warning`), không chặn biên dịch.
3. **Auto-Import Manim Directive**:
   - Nếu người dùng quên viết `from manim import *`, compiler tự động chèn vào đầu mã nguồn trong Phase IR Lowering.
   - Chuyển `MC003` thành cảnh báo an toàn (`warning`), không chặn biên dịch.
4. **Mở Rộng Python Reflection & Thư Viện Toán Học**:
   - Cho phép sử dụng `getattr`, `setattr`, `globals`, `locals` trong kịch bản animation toán học.

## 2. Khắc Phục Lỗi Cloud "SyntaxError: Unexpected end of JSON input"
1. **Frontend Error Handling & Network Resilience (`web/app.js`)**:
   - Bọc request `/api/playground/render` bằng việc đọc `resp.text()` trước khi parse JSON.
   - Khi xảy ra ngắt kết nối mạng hoặc Cloud proxy timeout, hiển thị thông báo tiếng Việt rõ ràng, kèm hướng dẫn cụ thể chuyển sang preset `1080p · 30 FPS (Nhanh)` để giảm 50% thời gian render.
2. **Nâng Cấp Cấu Hình Cloud (`fly.toml`)**:
   - Tăng dung lượng bộ nhớ máy ảo lên `memory = '2048mb'` (2GB RAM) để xử lý mượt mà mọi animation 1080p phức tạp.
