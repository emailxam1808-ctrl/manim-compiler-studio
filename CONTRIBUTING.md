# Contributing to Manim Compiler Studio

Cảm ơn bạn đã quan tâm và muốn đóng góp cho **Ghét Manim Nhưng phải học — Manim Compiler Studio**!

## Quy trình đóng góp

1. **Fork repository** về tài khoản GitHub của bạn và clone về máy:
   ```bash
   git clone https://github.com/<your-username>/manim-compiler-studio.git
   cd manim-compiler-studio
   ```

2. **Tạo nhánh làm việc riêng** từ `main`:
   ```bash
   git checkout -b feature/ten-tinh-nang
   # hoặc
   git checkout -b fix/mo-ta-loi
   ```

3. **Cài đặt môi trường phát triển**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # Trên Windows: .venv\Scripts\activate
   pip install -r requirements.txt pyyaml
   ```

4. **Thực hiện thay đổi & đảm bảo chất lượng mã nguồn**:
   - Không đưa dữ liệu nhạy cảm (token, đường dẫn cá nhân, file `.mp4` tạm) vào commit.
   - Giữ giao diện `web/styles.css` và `web/index.html` theo quy tắc màu sắc nhất quán (không sử dụng CSS gradient theo test suite hiện hành).
   - Bổ sung unit test tương ứng trong `tests/test_compiler.py` cho mọi tính năng mới hoặc bản vá lỗi.

5. **Chạy toàn bộ kiểm thử trước khi mở Pull Request**:
   ```bash
   python -m unittest discover -s tests -v
   node --check web/app.js
   bash -n Chay_Mac.command start_public.command deploy_github_clawcloud.sh deploy_huggingface.sh
   ```

6. **Commit và mở Pull Request**:
   - Viết thông điệp commit ngắn gọn, rõ ràng (ví dụ: `feat(compiler): ...`, `fix(web): ...`, `docs: ...`).
   - Điền đầy đủ thông tin trong mẫu Pull Request khi gửi lên `main`.

## Báo lỗi & Đề xuất tính năng

- Mở **Bug Report** hoặc **Feature Request** trong tab [Issues](https://github.com/hoangftran1808-ctrl/manim-compiler-studio/issues) bằng mẫu có sẵn.
- Đính kèm phiên bản hệ điều hành, phiên bản Python/Manim và đoạn mã Manim tái hiện lỗi (nếu có).
