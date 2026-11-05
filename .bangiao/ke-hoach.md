# BẢN VẼ THI CÔNG — AGENT 1: PLANNER (KIẾN TRÚC SƯ)
**Dự án**: Tái tạo toàn diện `https://animg.app/vi/playground` (AnimG Studio 1080p Unlimited Edition)
**Nhánh Git**: `feature/manim-strict-compiler`

## CÂU HỎI CÒN BỎ NGỎ
- Không có câu hỏi bỏ ngỏ. Toàn bộ mã nguồn frontend của `https://animg.app/vi/playground` đã được dịch ngược bằng REA (`ev_54002a1031927e9bdcd6d19e9ed5163292dbd2ccc0f05baae072fb9b270c1b57` & `ev_b31bc28f5b372faedc9dd8daf084ca521d2de9a4f12b94a848a7d60fa85522be`) và yêu cầu của người dùng đã rõ ràng tuyệt đối.

---

## 1. Phân Tích Dịch Ngược `https://animg.app/vi/playground` (Bằng Chứng REA)
Từ các chunk Next.js đã trích xuất (`source-31-4f3b539cd9d200bbc7a2709c2ea34190573e99242465a4d6cf8e9c72fb4ce9d2.js`, `source-12-c5ed2ac4aa0f274ccb5d31efd18df183385059ec26080ce9626c4d446e6e287e.js`, `source-1-5abbc0970e1b22c2eb7b1c5be4d254ac4211b1ab73735054c76cb7b08d0be03c.js`, `6103-d61920d5689ee584.js`, và `4997a5e8c9801126.css`), ứng dụng gốc bao gồm:

1. **Header điều hướng (`<header>`)**:
   - Logo `AnimG` (`/logo.svg`: vòng tròn `#1a1a2e`, hai vành tròn đồng tâm `#3b82f6` và `#ffffff`, chữ `A` ở tâm) + nhãn `"AnimG"`.
   - Menu chính:
     - `Sân chơi` (`/playground` — Trình soạn thảo và chạy Manim trực tuyến)
     - `Tạo` (`/creator` — Tạo hoạt ảnh Manim từ mô tả văn bản / AI Prompt -> Đặc tả Spec -> Mã Python -> Video 1080p)
     - `Thư viện` (`/library` — Thư viện ví dụ hoạt ảnh toán học tái sử dụng, lọc theo Đối tượng & Thể loại)
     - `Ví dụ` (`/examples` — Các bài toán trực quan hóa kiến thức: Giải tích, Đại số tuyến tính, Lượng giác, Hình học, Chuỗi Fourier)
     - `Tác phẩm của tôi` (`My Animations` — Danh sách các video 1080p đã kết xuất và lưu trực tiếp trên máy tính người dùng)
     - Menu `Hỗ trợ` (`AnimG hoạt động thế nào`, `Tài liệu Manim`, `Kiểm tra Compiler Rules`).
   - Bộ chuyển đổi ngôn ngữ: `🇻🇳 Tiếng Việt` / `🇺🇸 English`.
2. **Bố cục Sân Chơi (`/vi/playground`)**:
   - Chia đôi màn hình (`flex-[1.5]` cột Trình soạn thảo mã bên trái | `flex-1` cột Xem trước bên phải; trên màn hình nhỏ có thanh tab `Mã` / `Xem trước`).
   - **Thanh công cụ Editor**:
     - Bên trái: Biểu tượng Scene + tên lớp Scene tự động nhận diện qua Regex `/class\s+(\w+)\s*\([^)]*\bScene\b[^)]*\)/` (hoặc `"Không tìm thấy cảnh"`), kèm bộ chọn nhanh bài toán mẫu và nút Sao chép mã / Định dạng / Tải `.py`.
     - Bên phải:
       - Chế độ Chất lượng 1080p: Luôn xuất ở độ phân giải **Full HD 1080p (`1920×1080`)** theo đúng yêu cầu (`1080p · 30fps` để lặp nhanh và `1080p · 60fps` siêu mượt).
       - Nút `Kết xuất` (`.btn-primary`, màu xanh `#00ED64`, chữ `#001E2B`, bo tròn `rounded-pill`).
   - **Cột Xem Trước (`#playground-preview-panel`)**:
     - Header: Tiêu đề `"Viết và chạy Manim online"`, phụ đề giải thích, và huy hiệu **`Pro · Render 1080p không giới hạn`** (loại bỏ hoàn toàn giới hạn lượt render miễn phí, loại bỏ nút `Mua 24 giờ với $1`, loại bỏ hộp thoại thanh toán Stripe/PayPal, loại bỏ watermark).
     - Khung Video 16:9 (`.card-base.aspect-video`):
       - Trình phát video 1080p với nút phủ `"Phát video"`, thanh điều khiển mượt mà, nút **Tải MP4 (1080p)**, nút **Chụp ảnh PNG (1080p)**, và thông tin chi tiết file đã lưu trên máy.
       - Lớp phủ khi đang kết xuất (`isRendering`): Vòng xoay xanh `#00ED64` + trạng thái `"Đang xử lý…"` + thanh tiến trình 5 pha của Manim Compiler.
       - Lớp phủ khi có lỗi (`renderError`): Hộp `.status-error` hiển thị `"Kết xuất thất bại"` kèm chi tiết dòng lỗi từ bộ biên dịch Manim và nút **"Sửa bằng AI" (`Sửa bằng AI`)** được mở khóa hoàn toàn miễn phí.
     - Khu vực **Mẹo nhanh (`quickTips`)**: 3 thẻ hướng dẫn (`Viết mã Manim`, `Kết xuất animation`, `Lặp nhanh`) kèm danh sách phím tắt và đồng bộ dòng lệnh theo thời gian phát video (`Timeline Beats`).
     - Thanh nổi phía dưới (`create-animation-cta`): `"Tạo animation với AnimG AI"` + nút `"Tạo ngay"` mở nhanh chế độ tạo hoạt ảnh từ văn bản.

---

## 2. Quy Định Thiết Kế Giao Diện & Màu Sắc (Strict Design Rules)
1. **Tuyệt đối KHÔNG sử dụng màu gradient hay màu loang**:
   - Cấm hoàn toàn `linear-gradient`, `radial-gradient`, `conic-gradient` và các hiệu ứng blur loang màu trong toàn bộ file `web/styles.css` và `web/index.html`.
2. **Bảng màu phẳng hiện đại, trẻ trung, năng động, hài hòa (Solid Modern Youth Palette)**:
   - `--brand-green`: `#00ED64` (Xanh lục điện tử năng động — màu chủ đạo của AnimG)
   - `--brand-green-hover`: `#00D659`
   - `--brand-green-dark`: `#00684A` (Xanh ngọc đậm cho nhãn trạng thái & điểm nhấn văn bản)
   - `--brand-green-soft`: `#E6FBF0` (Nền xanh bạc hà nhạt phẳng cho badge và trạng thái chọn)
   - `--ink` / `--brand-teal-deep`: `#001E2B` (Xanh mực đậm sắc nét cho chữ chính và khung code/video)
   - `--steel`: `#4B5E69` (Xám xanh trung tính cho chữ phụ)
   - `--canvas`: `#FFFFFF` (Trắng tinh khiết cho nền chính)
   - `--surface`: `#F6F9F8` (Nền xám bạc hà phẳng cho cột Xem trước và thẻ phụ)
   - `--surface-elevated`: `#EDF2F0`
   - `--hairline`: `#DCE3E6` (Viền mảnh sắc nét)
   - `--accent-coral`: `#FF5A36` (Cam san hô trẻ trung cho điểm nhấn AI / CTA)
   - `--accent-blue`: `#2563EB` (Xanh coban cho nhãn 1080p & thông số kỹ thuật)
3. **Chuyển động mượt mà (60fps Smooth Micro-interactions)**:
   - Mọi tương tác nút bấm, chuyển tab (`Sân chơi`, `Tạo bằng AI`, `Thư viện`, `Ví dụ`, `Tác phẩm đã lưu`), đóng/mở ngăn kéo đều sử dụng `transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1)` và `@keyframes fadeInSlideUp` mượt mà.

---

## 3. Kế Hoạch Thi Công Chi Tiết Theo Module

### 3.1. Backend & Engine Kết Xuất 1080p Không Giới Hạn (`compiler/` & `server.py`)
1. **`compiler/renderer.py`**:
   - Nâng cấp `QUALITY_PRESETS` để **mọi chế độ xuất đều đạt chuẩn Full HD 1080p (`1920x1080`)**:
     - `"high"` (mặc định): `-qh` (`1920x1080 @ 60 FPS`) — Siêu mượt 60 khung hình/giây.
     - `"standard_1080p"` / `"low"`: `--resolution 1920,1080 --frame_rate 30 -qk` (hoặc `-qh --frame_rate 30`) — Vẫn giữ nguyên độ phân giải **1920×1080 (1080p)** ở 30 FPS để lặp nhanh mà không bao giờ hạ xuống 480p.
     - `"medium"`: `-qh` (`1920x1080 @ 60 FPS`).
   - Lưu trữ bền vững trên máy người dùng tại thư mục `/Users/huyhoang/Downloads/manim-compiler-studio/saved_animations/`:
     - Mỗi lần render thành công sẽ lưu bản sao video MP4 1080p (`<timestamp>_<SceneName>_1080p.mp4`), mã nguồn Python (`<SceneName>.py`), và metadata vào `saved_animations/index.json` để người dùng có thể truy cập trực tiếp từ Finder hoặc tab **Tác phẩm của tôi (`My Animations`)**.
2. **`compiler/templates.py`**:
   - Mở rộng kho dữ liệu bao gồm:
     - Mẫu mặc định chính xác từ `animg.app/vi/playground` (`ShapeTransformation`: `Circle` -> `Square` -> `Triangle`).
     - Toàn bộ các bài toán trong **Thư viện (`Library`)** và **Ví dụ (`Examples`)** của `animg.app/vi`:
       1. *Biến đổi Hình học (`ShapeTransformation`)*
       2. *Đạo hàm & Độ dốc tiếp tuyến (`DerivativeTangentSlope`)*
       3. *Tích phân Tổng Riemann (`RiemannIntegralCalculus`)*
       4. *Định lý Pythagoras trực quan (`PythagoreanProof`)*
       5. *Đường tròn lượng giác & Sóng Sin (`UnitCircleSineWave`)*
       6. *Biến đổi tuyến tính Ma trận 2×2 (`LinearTransformationMatrix`)*
       7. *Chuỗi Fourier Sóng vuông (`FourierSquareWave`)*
       8. *Nhân số phức & Công thức Euler (`ComplexEulerRotation`)*
       9. *Xấp xỉ Chuỗi Taylor (`TaylorSeriesApproximation`)*
       10. *Đồ thị Thuật toán & Quy hoạch động (`GraphShortestPath`)*
   - Bổ sung bộ sinh mã **AI Animation Creator (`generate_manim_from_prompt`)** kết hợp từ khóa toán học thông minh + mô hình cục bộ `Qwen2.5-Coder` (nếu khả dụng) để chuyển mô tả tiếng Việt/tiếng Anh của người dùng thành **Đặc tả (`Specification`)** + **Mã nguồn Python Manim chuẩn** + **Kết xuất 1080p**.
3. **`server.py`**:
   - Cung cấp đầy đủ các API tương thích 100% với `animg.app/vi/playground` và mở rộng:
     - `GET /logo.svg`: Trả về logo SVG chuẩn của AnimG.
     - `GET /api/playground/usage`: Luôn trả về `{"plan": "pro", "unlimited": true, "remaining": 999999, "passStatus": "active", "resolution": "1920x1080", "watermark": false}`.
     - `POST /api/playground/render` & `POST /api/compile/render`: Biên dịch nghiêm ngặt và kết xuất video MP4 chuẩn **1080p (`1920x1080`)**, lưu vào `saved_animations/`.
     - `POST /api/playground/fix-code` & `POST /api/compile/fix`: Sửa lỗi tự động bằng AST + AI mà không kiểm tra trả phí.
     - `POST /api/creator/generate`: Nhận `{ prompt, subject, model }` từ màn hình **Tạo (`Creator`)**, trả về `{ title, specification, code, scene_name }`.
     - `GET /api/saved-animations`: Trả về danh sách các video 1080p đã lưu trong `/Users/huyhoang/Downloads/manim-compiler-studio/saved_animations/`.

### 3.2. Frontend (`web/index.html`, `web/styles.css`, `web/app.js`)
- Dựng lại giao diện chuẩn xác của `https://animg.app/vi/playground` kèm các khu vực điều hướng tích hợp (`Sân chơi`, `Tạo bằng AI`, `Thư viện & Ví dụ`, `Tác phẩm đã lưu (1080p)`):
  - **Không dùng bất kỳ thuộc tính `gradient` nào** trong CSS.
  - Phông chữ hiện đại (`DM Sans` / `Inter` cho UI và `Source Code Pro` / `JetBrains Mono` cho trình soạn thảo mã).
  - Trình soạn thảo mã Python có đánh số dòng, tô sáng dòng đang phát theo video, phát hiện lỗi AST theo thời gian thực, thanh chọn mẫu nhanh và nút **Kết xuất 1080p**.
