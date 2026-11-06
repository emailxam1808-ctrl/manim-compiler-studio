# KẾ HOẠCH THI CÔNG (PLANNER) - GIAO DIỆN & PHỐI MÀU CÚ PHÁP CHUẨN VS CODE CHO BỘ SOẠN THẢO CODE

## CÂU HỎI CÒN BỎ NGỎ
*(Không có - Yêu cầu rõ ràng: Sao chép giao diện và bảng màu cú pháp chuẩn VS Code Dark+ cho vùng nhập code Manim để phân biệt trực quan các thành phần code: từ khóa, lớp, hàm, biến, chuỗi, số, chú thích).*

---

## 1. MỤC TIÊU & YÊU CẦU DỰ ÁN
- **Mục tiêu**: Nâng cấp vùng nhập code trong ứng dụng Manim Strict Compiler Studio (`web/index.html`, `web/styles.css`, `web/app.js`) thành trình soạn thảo chuyên nghiệp mang giao diện và bảng màu đặc trưng của **Visual Studio Code (Dark+ / Default Dark Modern)**.
- **Yêu cầu chi tiết**:
  1. **Khung soạn thảo (Editor Surface)**:
     - Nền đen chuẩn VS Code Dark+ (`#1e1e1e`), đường phân cách và thanh số dòng (`#1e1e1e` / `#252526`, viền phải `#2d2d2d`).
     - Số dòng (line gutter): Màu xám mờ `#858585`, dòng đang hoạt động (active line) sáng nổi bật `#c6c6c6` và in đậm.
     - Dòng hiện tại (Current Line Highlight): Đánh dấu nền nhẹ `rgba(255, 255, 255, 0.04)`.
     - Vùng chọn văn bản (Selection): Màu xanh đặc trưng của VS Code `#264f78`.
     - Con trỏ nhấp nháy (Caret): Màu bạc sáng `#aeafad` hoặc xanh `#528bff`.
     - Font chữ: Font lập trình chuẩn VS Code (`"Cascadia Code", "Fira Code", "JetBrains Mono", Menlo, Monaco, "Courier New", monospace`), cỡ chữ `13.5px`, line-height `22px`.
  2. **Bảng màu phân biệt thành phần cú pháp (VS Code Dark+ Syntax Highlighting)**:
     - **Từ khóa điều khiển & định nghĩa** (`class`, `def`, `from`, `import`, `return`, `if`, `else`, `elif`, `for`, `while`, `in`, `is`, `not`, `and`, `or`, `as`, `try`, `except`, `finally`, `with`, `lambda`, `pass`, `raise`, `yield`): Hồng tím **`#c586c0`**.
     - **Biến đặc biệt & Hằng số nội tại** (`self`, `cls`, `True`, `False`, `None`): Xanh dương **`#569cd6`**.
     - **Lớp đối tượng & Kiểu dữ liệu Manim** (`Scene`, `ThreeDScene`, `Circle`, `Square`, `Text`, `MathTex`, `Dot`, `VGroup`, `Create`, `Transform`, `FadeIn`, `FadeOut`, `VMobject`, v.v.): Xanh ngọc lam **`#4ec9b0`**.
     - **Tên hàm & Phương thức gọi** (`construct`, `play`, `wait`, `add`, `remove`, `set_text`, `shift`, `scale`, `next_to`, `move_to`, v.v.): Vàng nhạt **`#dcdcaa`**.
     - **Tên biến & Tham số hàm** (`circle`, `square`, `radius=`, `color=`, `run_time=`, `side_length=`, v.v.): Xanh lam nhạt **`#9cdcfe`**.
     - **Hằng số màu sắc Manim** (`RED`, `BLUE`, `GREEN`, `YELLOW`, `WHITE`, `BLACK`, `PURPLE`, `ORANGE`, `PINK`, `CYAN`, `MAGENTA`, `LIME`, `BLUE_C`, v.v.): Xanh thiên thanh **`#4fc1ff`**.
     - **Số học** (số nguyên, số thực `0`, `1`, `1.2`, `2.0`, `0.5`, `30`, `1920`): Xanh rêu phấn **`#b5cea8`**.
     - **Chuỗi văn bản** (`"..."`, `'...'`, `"""..."""`, `r"..."`, `f"..."`): Nâu cam ấm **`#ce9178`**.
     - **Ký tự thoát chuỗi** (`\n`, `\t`, `\\`, `\"`, `\'`): Vàng hổ phách **`#d7ba7d`**.
     - **Chú thích** (`# ...`): Xanh lá rừng **`#6a9955`** (in nghiêng `italic`).
     - **Toán tử & Dấu câu** (`=`, `+`, `-`, `*`, `/`, `(`, `)`, `[`, `]`, `{`, `}`, `,`, `:`, `.`): Xám sáng **`#d4d4d4`**.
  3. **Kiến trúc kỹ thuật**:
     - Sử dụng mô hình lớp phủ đồng bộ hai tầng (Overlaid Syntax Layer): Lớp dưới `<pre id="codeHighlight"><code id="codeHighlightBody"></code></pre>` hiển thị các thẻ `<span>` tô màu, lớp trên `<textarea id="codeEditor">` trong suốt (`color: transparent; -webkit-text-fill-color: transparent`) giữ toàn vẹn 100% khả năng gõ, con trỏ, undo/redo native, copy/paste, tìm kiếm.
     - Đồng bộ tuyệt đối kích thước font, line-height, padding, scroll (`scrollTop`, `scrollLeft`) giữa textarea, pre và line gutter.
     - Không sử dụng CDN ngoài để đảm bảo ứng dụng hoạt động 100% offline, nhanh và an toàn tuyệt đối.
     - **Tuân thủ quy tắc nghiêm ngặt**: Tuyệt đối không dùng CSS Gradients (`linear-gradient` / `radial-gradient`).

---

## 2. PHÂN CÔNG THI CÔNG TRONG DÂY CHUYỀN 4 AGENT

### Giai đoạn 2: Coder (Kỹ sư thi công)
1. **HTML ([`web/index.html`](file:///Users/huyhoang/Downloads/manim-compiler-studio/web/index.html))**:
   - Tái cấu trúc vùng `.code-editor-surface`: Thêm thẻ `<div class="editor-scroll-container">` bao bọc `<pre id="codeHighlight" class="code-highlight mono"><code id="codeHighlightBody"></code></pre>` và `<textarea id="codeEditor">`.
2. **CSS ([`web/styles.css`](file:///Users/huyhoang/Downloads/manim-compiler-studio/web/styles.css))**:
   - Thiết lập giao diện màu tối đặc trưng VS Code Dark+ cho vùng soạn thảo: `#1e1e1e`, `#252526`, `#2d2d2d`.
   - Thiết lập hệ thống token class màu: `.tok-keyword`, `.tok-self`, `.tok-type`, `.tok-function`, `.tok-param`, `.tok-var`, `.tok-constant`, `.tok-number`, `.tok-string`, `.tok-escape`, `.tok-comment`, `.tok-operator`, `.tok-punct`.
   - Đồng bộ hoàn hảo `font-family`, `font-size`, `line-height`, `padding`, `tab-size: 4`, `white-space: pre`.
3. **JS ([`web/app.js`](file:///Users/huyhoang/Downloads/manim-compiler-studio/web/app.js))**:
   - Gọi Local AI `qwen_coder_generate` sinh bộ tokenizer phân tích cú pháp Python & Manim theo chuẩn VS Code Dark+.
   - Cài đặt hàm `highlightPythonCode(source)` chuyển mã nguồn thành HTML tokens.
   - Kết nối sự kiện `input`, `scroll`, `keyup`, `click` để render thời gian thực không độ trễ và đồng bộ thanh cuộn với line gutter.
   - Cập nhật dòng active highlight theo vị trí con trỏ chuột.
   - Ghi nhật ký thi công vào [`.bangiao/thay-doi.md`](file:///Users/huyhoang/Downloads/manim-compiler-studio/.bangiao/thay-doi.md).

### Giai đoạn 3: Tester (Kiểm thử độc lập)
1. Tạo test kiểm thử trong [`tests/test_compiler.py`](file:///Users/huyhoang/Downloads/manim-compiler-studio/tests/test_compiler.py):
   - Kiểm tra cấu trúc DOM lớp phủ cú pháp trong `web/index.html`.
   - Kiểm tra các class token chuẩn VS Code trong `web/styles.css`.
   - Quét đảm bảo không vi phạm quy tắc cấm CSS gradient.
   - Chạy toàn bộ 30+ tests hiện có và kiểm tra 100% pass.
2. Ghi nhận kết quả vào [`.bangiao/ket-qua-test.md`](file:///Users/huyhoang/Downloads/manim-compiler-studio/.bangiao/ket-qua-test.md).

### Giai đoạn 4: Reviewer (Giám sát & Ký duyệt)
1. Kiểm tra `git diff`.
2. Rà soát độc lập bằng Local AI `qwen_coder_review` (Qwen2.5-Coder 7B).
3. Xuất phán quyết ra [`.bangiao/danh-gia.md`](file:///Users/huyhoang/Downloads/manim-compiler-studio/.bangiao/danh-gia.md) (`PHAN QUYET: CHOT`).
4. Commit trên nhánh `feature/manim-strict-compiler` và deploy cập nhật lên Fly.io `https://manimlocal.fly.dev`.
