# NHẬT KÝ THAY ĐỔI (CODER) - GIAO DIỆN & PHỐI MÀU CÚ PHÁP CHUẨN VS CODE DARK+

## 1. TỔNG QUAN THI CÔNG
- Bám sát 100% bản vẽ thi công tại [`.bangiao/ke-hoach.md`](file:///Users/huyhoang/Downloads/manim-compiler-studio/.bangiao/ke-hoach.md).
- Không có câu hỏi bỏ ngỏ nào chưa được giải đáp.
- Kết hợp mô hình cục bộ `qwen_coder_generate` (Qwen2.5-Coder 7B) qua MCP để thiết kế bộ tokenizer nhận diện và phân loại token cú pháp Python/Manim.
- Tuân thủ tuyệt đối quy tắc cấm CSS gradient (Zero Gradients Policy).

---

## 2. CHI TIẾT THAY ĐỔI THEO TỪNG TỆP

### 2.1. Cấu trúc DOM ([`web/index.html`](file:///Users/huyhoang/Downloads/manim-compiler-studio/web/index.html))
- Tái cấu trúc khu vực `.code-editor-surface`:
  - Thêm thẻ chứa `<div class="editor-scroll-container">` bọc cấu trúc hai lớp đồng bộ:
    - Lớp dưới: `<pre id="codeHighlight" class="code-highlight mono" aria-hidden="true"><code id="codeHighlightBody"></code></pre>` hiển thị các thẻ `<span>` cú pháp được tô màu.
    - Lớp trên: `<textarea id="codeEditor" class="code-textarea mono">` giữ nguyên toàn vẹn tính năng nhập liệu native, con trỏ, phím tắt, undo/redo.

### 2.2. Bảng màu & Giao diện VS Code Dark+ ([`web/styles.css`](file:///Users/huyhoang/Downloads/manim-compiler-studio/web/styles.css))
- **Mặt biên soạn (Editor Surface)**:
  - Nền đen `#1e1e1e` (chuẩn VS Code Dark+).
  - Khung số dòng (Line gutter) nền `#1e1e1e`, viền phải `#2d2d2d`, số dòng `#858585`, số dòng đang chọn sáng `#c6c6c6` in đậm.
  - Vùng bôi đen văn bản (Selection) màu xanh đặc trưng VS Code `#264f78`.
  - Con trỏ gõ văn bản (Caret) màu xám bạc `#aeafad`.
- **Hệ thống token màu chuẩn VS Code Dark+**:
  - `.tok-keyword`: `#c586c0` (Hồng tím: `def`, `class`, `from`, `import`, `return`, `if`, `for`, `while`, v.v.)
  - `.tok-self`: `#569cd6` (Xanh dương: `self`, `cls`)
  - `.tok-builtin-const`: `#569cd6` (Xanh dương: `True`, `False`, `None`)
  - `.tok-type`: `#4ec9b0` (Xanh ngọc lam: `Scene`, `Circle`, `Square`, `Text`, `MathTex`, `Create`, `Transform`, v.v.)
  - `.tok-function`: `#dcdcaa` (Vàng nhạt: `construct`, `play`, `wait`, `add`, `scale`, `shift`, v.v.)
  - `.tok-param`: `#9cdcfe` (Xanh lam nhạt: `radius=`, `color=`, `run_time=`)
  - `.tok-var`: `#9cdcfe` (Xanh lam nhạt: `circle`, `square`, `colors`, v.v.)
  - `.tok-constant`: `#4fc1ff` (Xanh thiên thanh: `RED`, `BLUE`, `GREEN`, `YELLOW`, `WHITE`, `BLACK`, v.v.)
  - `.tok-number`: `#b5cea8` (Xanh rêu phấn: `0`, `1`, `1.2`, `2.0`, `0.5`, `30`, `1080`)
  - `.tok-string`: `#ce9178` (Nâu cam ấm: `"..."`, `'...'`, `"""..."""`)
  - `.tok-escape`: `#d7ba7d` (Vàng hổ phách: `\n`, `\t`, `\\`, `\"`)
  - `.tok-comment`: `#6a9955` (Xanh lá rừng in nghiêng: `# ...`)
  - `.tok-decorator`: `#dcdcaa` (Vàng nhạt: `@property`)
  - `.tok-operator`, `.tok-punct`: `#d4d4d4` (Xám sáng)
- **Thanh công cụ & Chân trang**: Phối màu tối đồng bộ với `#252526` và `#1e1e1e`.

### 2.3. Logic Tô Màu & Đồng Bộ Cuộn ([`web/app.js`](file:///Users/huyhoang/Downloads/manim-compiler-studio/web/app.js))
- Bổ sung `highlightPythonVSCode(code)`: Tokenizer nhanh, an toàn với escape HTML (`escapeHtml`), nhận diện đầy đủ chuỗi nhiều dòng, comment, hằng số màu Manim, từ khóa và kiểu đối tượng.
- Bổ sung `syncSyntaxHighlight()`: Đồng bộ nội dung innerHTML của `#codeHighlightBody` và đồng bộ `scrollTop`, `scrollLeft` với `#codeEditor`.
- Tự động gọi `syncSyntaxHighlight()` trong `renderLineGutter()`, sự kiện `input`, `scroll`, và phím `Tab`.
- Cập nhật số dòng active trong `updateCursorStatus()` (`active-gutter-line`).
- Tự động đồng bộ khi nhảy dòng `jumpToLine()`.

---

## 3. BÀN GIAO SANG TESTER
- Mã nguồn hoàn thiện, không lỗi cú pháp JS/CSS/HTML.
- Bàn giao sang **Agent 3: Tester** để thiết lập kiểm thử tự động độc lập và xác thực toàn diện.
