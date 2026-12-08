# Hướng Dẫn Chi Tiết — Manim Compiler Studio

Tài liệu này hướng dẫn đầy đủ cách cài đặt, sử dụng giao diện Playground, tùy chỉnh cấu hình LaTeX tiếng Việt, sử dụng API tích hợp và xử lý sự cố thường gặp cho **Ghét Manim Nhưng phải học — 1080p Manim Compiler Studio**.

> Nếu bạn thích xem hướng dẫn cài đặt trực quan trên trình duyệt, có thể mở trực tiếp file [HuongDan_CaiDat_ChiTiet.html](../HuongDan_CaiDat_ChiTiet.html).

---

## 1. Kiến trúc hệ thống & Quy trình biên dịch 5 giai đoạn

Mỗi lần bạn nhấn **Kết xuất** (hoặc **Kiểm tra AST**), mã nguồn Python/Manim đi qua 5 pha xử lý độc lập trong `compiler/`:

1. **Phase 1 — Lexical & AST Parsing (`MC001`)**: Kiểm tra cú pháp Python 3.9–3.12 trước khi chạy Manim, chỉ rõ dòng/cột lỗi kèm gợi ý sửa.
2. **Phase 2 — Security Sandbox & Semantic Analysis (`MC002`–`MC009`)**:
   - Chặn các module hệ thống/mạng (`os`, `sys`, `subprocess`, `socket`, `open`, `eval`, `exec`, ...).
   - Tự động bổ sung `from manim import *` nếu thiếu (`MC003`) và tự động chuyển đổi API ManimGL cũ (`ShowCreation` → `Create`, `TextMobject` → `Text`, `TexMobject` → `MathTex`, `MC007`).
   - Xác thực lớp kế thừa `Scene` / `ThreeDScene` / `MovingCameraScene` / `LinearTransformationScene` / `VectorScene` / `ZoomedScene` và hàm `def construct(self):`.
   - Kiểm tra biến chưa khai báo trong scope (hỗ trợ đầy đủ nested `def`, comprehension, `lambda`, `:=` walrus, `match/case`, thuộc tính lớp, hàm trợ giúp).
3. **Phase 3 — Symbol Table & Timeline IR (`MC010`)**: Trích xuất danh sách Mobject/Animation và tính trước mốc thời gian từng nhịp `self.play(...)` / `self.wait(...)` để đồng bộ dòng code khi phát video.
4. **Phase 4 — Lowering & Resilient LaTeX (`MC011`, `MC013`)**:
   - Ánh xạ các hằng màu CSS phổ biến như `CYAN`, `MAGENTA`, `LIME` mà Manim CE không export mặc định (`MC013`) mà vẫn giữ nguyên số dòng gốc.
   - Tự động nhận diện `latex` + `dvisvgm`: nếu máy có TeX Live / TinyTeX / MiKTeX thì render công thức LaTeX gốc (hỗ trợ tiếng Việt `vntex`/T5); nếu chưa cài TeX hoặc gặp macro lạ thì tự động hạ bậc sang Unicode `Text` (`MC011`) để không làm gián đoạn quá trình xuất video.
5. **Phase 5 — Accelerated 1080p Rendering & Caching**:
   - **Canonical AST Cache (`SHA-256`)**: Thay đổi comment, khoảng trắng hoặc docstring sẽ trả video cache ngay lập tức (`0.0s`).
   - **3D Turbo Runtime Accelerator**: Tối ưu hóa phép chiếu `ThreeDCamera`, flat-face shading, z-sorting và `deepcopy` cho `ThreeDScene` / `Cylinder` / `Line3D` / `Sphere`.
   - **Multi-Core Parallel Chunking**: Tự động chia phân đoạn cân bằng tải theo chi phí khung hình và ghép nối lossless bằng FFmpeg trên máy có nhiều nhân CPU.
   - Tự động lưu cả video `.mp4` và mã nguồn `.py` vào `saved_animations/`.

---

## 2. Hướng dẫn sử dụng giao diện Playground

Sau khi khởi động máy chủ, truy cập: `http://127.0.0.1:8765/vi/playground` (hoặc `/en/playground` cho tiếng Anh).

### Các khu vực chính
- **Thanh công cụ trên cùng**:
  - **Sân chơi (Playground)**: Soạn thảo code Manim với trình soạn thảo phong cách **VS Code Dark+** và xem trước video 1080p ngay cạnh bên.
  - **Tạo (AI)**: Sinh khung mã Manim từ mô tả ngắn theo chủ đề Toán/Vật lý/Hình học.
  - **Thư viện & Ví dụ**: 9 mẫu toán học sẵn sàng chạy ngay (Hình học cơ bản, Hàm trùng phương $y = x^4 - 2x^2 - 1$, Chuỗi Fourier, Đường tròn lượng giác, Tích phân Riemann, Biến đổi tuyến tính, Chuỗi Taylor, Định lý Pythagoras, Đường cong hoa hồng tọa độ cực).
  - **Tác phẩm của tôi**: Quản lý toàn bộ video Full HD 1080p và file `.py` đã lưu tại `saved_animations/`.
- **Phím tắt hữu ích trong Editor**:
  - `Ctrl + Enter` (Windows/Linux) hoặc `⌘ + Enter` (macOS): Biên dịch & Kết xuất video ngay.
  - `Tab`: Thụt lề chuẩn 4 khoảng trắng.
- **Tự động lưu (Auto-Save)**: Mã nguồn đang viết luôn được lưu tự động vào `localStorage` của trình duyệt (bao gồm sự kiện `beforeunload`/`pagehide`), đảm bảo không mất code nếu lỡ đóng tab.
- **Chất lượng xuất video**:
  - `1080p · 30fps`: Xuất nhanh `1920×1080` 30 FPS — phù hợp khi đang chỉnh sửa liên tục.
  - `1080p · 60fps`: Xuất chuẩn mượt `1920×1080` 60 FPS — phù hợp bản cuối xuất bản/thuyết trình.
- **Các nút thao tác nhanh**:
  - **Kiểm tra AST**: Quét lỗi cú pháp & cảnh báo trong mili-giây mà chưa cần chạy Manim.
  - **Sửa bằng AI (Auto-Fix)**: Tự động vá các lỗi cơ bản (thiếu `from manim import *`, API ManimGL cũ, `run_time <= 0`, ...).
  - **Chụp ảnh 1080p (.png)**: Chụp khung hình hiện tại trên trình phát video.
  - **Xuất file .py / Tải Video 1080p (.mp4)**: Tải mã nguồn Python hoặc video Full HD về máy.

---

## 3. Tùy chọn dòng lệnh & Biến môi trường

### Khởi chạy qua `launch_studio.py` (Khuyên dùng)
```bash
# Khởi chạy chuẩn: tự tìm/tạo .venv, chạy server ngầm và tự mở trình duyệt
python launch_studio.py

# Chỉ kiểm tra môi trường và cổng dự kiến (không khởi chạy)
python launch_studio.py --dry-run

# Chỉ cài đặt môi trường .venv + Manim + FFmpeg rồi thoát
python launch_studio.py --install-only

# Chạy trực tiếp trên terminal hiện tại (không chạy nền) và không mở trình duyệt
python launch_studio.py --foreground --no-browser --port 8765
```

### Khởi chạy trực tiếp qua `server.py`
```bash
python server.py --host 127.0.0.1 --port 8765 --open-browser
```

### Biến môi trường hỗ trợ
| Biến môi trường | Mặc định | Mô tả |
|---|---|---|
| `MANIM_STUDIO_HOST` | `0.0.0.0` | Địa chỉ lắng nghe của HTTP server |
| `MANIM_STUDIO_PORT` | `8765` | Cổng TCP (tự động đọc `PORT` nếu biến này không được đặt) |
| `MANIM_OPEN_BROWSER` | `0` | Đặt `1` để `server.py` tự mở trình duyệt khi khởi chạy |
| `MANIM_EXECUTABLE` | Tự phát hiện | Đường dẫn tuyệt đối đến file thực thi `manim` hoặc `python` trong môi trường Manim |

---

## 4. Cài đặt LaTeX gốc (Tùy chọn)

Công cụ **không bắt buộc** cài LaTeX vì đã có cơ chế hạ bậc sang Unicode (`MC011`). Tuy nhiên, nếu bạn cần hiển thị công thức toán học chuẩn xuất bản bằng `MathTex` / `Tex` (kể cả tiếng Việt có dấu), hãy cài TeX:

- **macOS**: Cài [MacTeX](https://tug.org/mactex/) hoặc TinyTeX (`brew install --cask mactex-no-gui`), sau đó cài gói tiếng Việt: `tlmgr install vntex`.
- **Windows**: Cài [MiKTeX](https://miktex.org/download) hoặc TinyTeX; công cụ tự động quét đường dẫn `MiKTeX` và `TinyTeX` trong `APPDATA` / `LOCALAPPDATA`.
- **Docker**: Ảnh container trong `Dockerfile` đã tích hợp sẵn TeX Live, `dvisvgm` và `vntex`.

---

## 5. Ví dụ gọi REST API trực tiếp

### Kiểm tra tình trạng máy chủ
```bash
curl -s http://127.0.0.1:8765/api/health | python3 -m json.tool
```

### Kiểm tra AST không cần render
```bash
curl -s -X POST http://127.0.0.1:8765/api/compile/check \
  -H "Content-Type: application/json" \
  -d '{"code": "from manim import *\nclass Demo(Scene):\n    def construct(self):\n        self.play(Create(Circle()))\n"}' \
  | python3 -m json.tool
```

### Bắt đầu render bất đồng bộ và theo dõi tiến độ
```bash
# 1. Tạo job
curl -s -X POST http://127.0.0.1:8765/api/compile/start \
  -H "Content-Type: application/json" \
  -d '{"code": "from manim import *\nclass Demo(Scene):\n    def construct(self):\n        self.play(Create(Circle()))\n", "quality": "low"}'

# 2. Kiểm tra trạng thái theo job_id trả về
curl -s http://127.0.0.1:8765/api/compile/status/<job_id>
```

---

## 6. Đóng gói bản Portable gửi bạn bè (ZIP)

Bạn có thể tạo gói ZIP sạch (đã tự động loại trừ `.git/`, `.venv/`, `.manim_builds/`, `saved_animations/`, chuẩn hóa line-ending CRLF cho `Chay_Windows.bat` và quyền thực thi `+x` cho `Chay_Mac.command`):

```bash
python build_drive_package.py --output ./Manim-Studio-Tool-Win-Mac.zip
```

---

## 7. Khắc phục sự cố (Troubleshooting)

1. **macOS báo "Apple không thể xác minh `Chay_Mac.command`"** (macOS Sequoia+):
   - Nhấn **Xong (Done)** (không bấm *Chuyển vào Thùng rác*).
   - Vào **Cài đặt hệ thống → Quyền riêng tư & Bảo mật**, cuộn xuống cuối và nhấn **Vẫn mở (Open Anyway)**.
   - Hoặc chạy 1 dòng trong Terminal tại thư mục dự án:
     ```bash
     xattr -dr com.apple.quarantine . && chmod +x Chay_Mac.command && ./Chay_Mac.command
     ```
2. **Lỗi biên dịch `pycairo` / `manimpango` trên macOS**:
   ```bash
   brew install cairo pango pkg-config ffmpeg
   ```
   Sau đó chạy lại `./Chay_Mac.command`.
3. **Lỗi "Failed to fetch" sau khi đóng cửa sổ Terminal/CMD**:
   - Hãy khởi chạy bằng `Chay_Mac.command` / `Chay_Windows.bat` (hoặc `python launch_studio.py`), trình khởi chạy sẽ tách `server.py` thành tiến trình nền độc lập (detached daemon) và ghi log tại `.manim_builds/server.log`.
4. **Cổng `8765` đã có ứng dụng khác sử dụng**:
   - `launch_studio.py` tự động kiểm tra nếu cổng `8765` đang chạy sẵn Manim Studio thì mở lại trang hiện có; nếu là dịch vụ khác thì tự động dò cổng trống kế tiếp (`8766`–`8799`).
5. **Tắt máy chủ đang chạy nền**:
   - **macOS / Linux**: `kill $(cat .manim_builds/server.pid)` (hoặc `lsof -ti :8765 | xargs kill`).
   - **Windows**: Tìm tiến trình `python.exe` trong Task Manager hoặc xem PID trong `.manim_builds\server.pid` rồi chạy `taskkill /PID <pid> /F`.
