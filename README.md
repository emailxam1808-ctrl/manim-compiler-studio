---
title: Ghet Manim Nhung Phai Hoc
emoji: 📐
colorFrom: green
colorTo: green
sdk: docker
app_port: 8765
pinned: false
---

# Ghét Manim Nhưng phải học — 1080p Manim Compiler Studio

[![CI Checks](https://github.com/hoangftran1808-ctrl/manim-compiler-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/hoangftran1808-ctrl/manim-compiler-studio/actions/workflows/ci.yml)
[![Build GHCR Docker Image](https://github.com/hoangftran1808-ctrl/manim-compiler-studio/actions/workflows/build-ghcr.yml/badge.svg)](https://github.com/hoangftran1808-ctrl/manim-compiler-studio/actions/workflows/build-ghcr.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Manim Community](https://img.shields.io/badge/Manim%20CE-v0.18%2B-00ED64)](https://docs.manim.community/)
[![Resolution 1080p](https://img.shields.io/badge/Output-1080p%20Full%20HD-001E2B)](http://127.0.0.1:8765/vi/playground)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)

**Manim Compiler Studio** là trình biên dịch và môi trường sân chơi (Playground) chạy cục bộ hoặc trên Docker dành cho [Manim Community](https://www.manim.community/), cho phép viết mã Python hoạt ảnh toán học/3D và xuất video **Full HD `1920×1080`** không giới hạn thời lượng, không watermark, tích hợp kiểm tra tĩnh AST (`MC001`–`MC013`), tự động sửa lỗi và tăng tốc kết xuất 3D đa nhân.

![Giao diện Manim Compiler Studio Playground](./docs/preview.png)

---

## Mục lục

- [Tính năng nổi bật](#tính-năng-nổi-bật)
- [Yêu cầu hệ thống](#yêu-cầu-hệ-thống)
- [Hướng dẫn cài đặt & khởi chạy nhanh](#hướng-dẫn-cài-đặt--khởi-chạy-nhanh)
  - [1. Chạy 1-Click trên macOS](#1-chạy-1-click-trên-macos)
  - [2. Chạy 1-Click trên Windows](#2-chạy-1-click-trên-windows)
  - [3. Cài đặt thủ công bằng Python (Developer / Linux)](#3-cài-đặt-thủ-công-bằng-python-developer--linux)
  - [4. Chạy bằng Docker / Docker Compose](#4-chạy-bằng-docker--docker-compose)
  - [5. Chia sẻ nhanh & Triển khai Cloud](#5-chia-sẻ-nhanh--triển-khai-cloud)
- [Hướng dẫn sử dụng Playground](#hướng-dẫn-sử-dụng-playground)
- [Kiến trúc biên dịch & Mã chẩn đoán (`MC001`–`MC013`)](#kiến-trúc-biên-dịch--mã-chẩn-đoán-mc001mc013)
- [Danh sách REST API](#danh-sách-rest-api)
- [Cấu trúc thư mục dự án](#cấu-trúc-thư-mục-dự-án)
- [Kiểm thử & Đóng gói Portable ZIP](#kiểm-thử--đóng-gói-portable-zip)
- [Khắc phục sự cố thường gặp](#khắc-phục-sự-cố-thường-gặp)
- [Đóng góp & Giấy phép](#đóng-góp--giấy-phép)

---

## Tính năng nổi bật

- **Kết xuất Full HD `1920×1080` không giới hạn**: Chọn nhanh giữa **1080p · 30 FPS** (nhanh khi thử nghiệm) và **1080p · 60 FPS** (mượt chuẩn xuất bản), không giới hạn timeout `300s`, không đóng dấu watermark.
- **Trình biên dịch tĩnh 5 giai đoạn (`AST` → `Sandbox` → `Timeline IR` → `Lowering` → `MP4`)**:
  - Phát hiện lỗi cú pháp, biến chưa khai báo, lỗi chữ ký `construct(self)`, hoặc lệnh hệ thống không an toàn (`MC001`–`MC013`) trước khi khởi chạy Manim.
  - Tự động tương thích mã **ManimGL** cũ (`ShowCreation`, `TextMobject`, `TexMobject`), tự thêm `from manim import *`, tự ánh xạ hằng màu CSS (`CYAN`, `MAGENTA`, `LIME`).
- **Tương thích LaTeX thông minh & Tiếng Việt**:
  - Nếu máy có TeX Live / TinyTeX / MiKTeX, tự động dùng TeX gốc kèm hỗ trợ tiếng Việt (`vntex`/T5).
  - Nếu máy chưa cài LaTeX hoặc công thức lỗi macro, tự động hạ bậc sang Unicode `Text` (`MC011`) để luôn xuất được video.
- **Tăng tốc render & 3D Turbo đa nhân**:
  - **Canonical AST Cache (`SHA-256`)**: Bỏ qua comment/khoảng trắng để trả kết quả tức thì từ bộ nhớ đệm.
  - **3D Turbo + Load-Balanced Parallel Chunking**: Tối ưu hóa `ThreeDScene` (`ThreeDCamera`, `Cylinder`, `Line3D`, `Sphere`, z-sorting) và tự động phân tải song song trên nhiều nhân CPU.
- **Trình soạn thảo chuẩn VS Code Dark+**:
  - Tô màu cú pháp Python mượt mà, hiển thị số dòng, tự động lưu mã nguồn trước khi đóng tab (`localStorage`).
  - Đồng bộ trực tiếp từng nhịp `self.play` / `self.wait` giữa video và dòng code.
  - Hỗ trợ song ngữ **Tiếng Việt / English**, đi kèm **9 mẫu toán học sẵn có** và thư mục lưu trữ tự động cả `.mp4` lẫn `.py` tại `saved_animations/`.
- **Khởi chạy 1-Click đa nền tảng**: Hỗ trợ tự cài đặt `.venv` + `manim` + `ffmpeg` và chạy nền độc lập trên cả **macOS (Intel & Apple Silicon M1–M4)** và **Windows 10/11**.

---

## Yêu cầu hệ thống

| Thành phần | Yêu cầu tối thiểu | Khuyên dùng |
|---|---|---|
| Hệ điều hành | macOS 12+, Windows 10/11, Ubuntu 20.04+ / Docker | macOS 14+ / Windows 11 / Linux 64-bit |
| Python | Python `3.9+` | Python `3.11` – `3.12` |
| RAM | `2 GB` | `4 GB+` (đặc biệt khi render `ThreeDScene` 1080p) |
| Thư viện hệ thống | FFmpeg (tự cài qua `imageio-ffmpeg`) | macOS: `brew install cairo pango pkg-config ffmpeg` |
| LaTeX (tùy chọn) | Không bắt buộc (có Unicode fallback) | TeX Live / TinyTeX / MiKTeX + `vntex` |

---

## Hướng dẫn cài đặt & khởi chạy nhanh

### 1. Chạy 1-Click trên macOS

1. Tải mã nguồn về máy (nhấn **Code → Download ZIP** rồi giải nén, hoặc dùng `git clone`):
   ```bash
   git clone https://github.com/hoangftran1808-ctrl/manim-compiler-studio.git
   cd manim-compiler-studio
   ```
2. Nhấp đúp vào file **[`Chay_Mac.command`](./Chay_Mac.command)** (hoặc chạy `./Chay_Mac.command` trong Terminal).
3. Nếu macOS hiển thị cảnh báo Gatekeeper (*"Apple không thể xác minh..."*):
   - Chọn **Xong (Done)** → mở **Cài đặt hệ thống → Quyền riêng tư & Bảo mật** → cuộn xuống cuối và nhấn **Vẫn mở (Open Anyway)**.
   - Hoặc chạy nhanh 1 dòng trong Terminal tại thư mục dự án:
     ```bash
     xattr -dr com.apple.quarantine . && chmod +x Chay_Mac.command && ./Chay_Mac.command
     ```
4. Lần chạy đầu tự tạo `.venv` và cài `manim` + `ffmpeg` (~2–5 phút). Khi hoàn tất, trình duyệt sẽ tự động mở **`http://127.0.0.1:8765/vi/playground`**.

### 2. Chạy 1-Click trên Windows

1. Tải và giải nén toàn bộ thư mục mã nguồn (không chạy trực tiếp bên trong file `.zip`).
2. Nhấp đúp vào file **[`Chay_Windows.bat`](./Chay_Windows.bat)**.
   - Nếu hiện **Windows SmartScreen**, chọn **More info → Run anyway**.
   - Nếu máy chưa có Python `>= 3.9`, script sẽ hỗ trợ cài tự động qua `winget` hoặc mở trang tải Python (nhớ tick **"Add python.exe to PATH"**).
3. Lần đầu tự thiết lập `.venv` + Manim + FFmpeg (~2–5 phút), sau đó tự động khởi chạy máy chủ nền và mở **`http://127.0.0.1:8765/vi/playground`**.

### 3. Cài đặt thủ công bằng Python (Developer / Linux)

```bash
git clone https://github.com/hoangftran1808-ctrl/manim-compiler-studio.git
cd manim-compiler-studio

python3 -m venv .venv
source .venv/bin/activate        # Trên Windows PowerShell: .venv\Scripts\Activate.ps1

pip install --upgrade pip
pip install -r requirements.txt

# Khởi chạy qua launcher (tự chạy nền + mở trình duyệt):
python launch_studio.py

# Hoặc chạy trực tiếp HTTP server trên terminal hiện tại:
python server.py --host 127.0.0.1 --port 8765 --open-browser
```

Sau đó mở trình duyệt tại: **`http://127.0.0.1:8765/vi/playground`** (hoặc `/en/playground`).

### 4. Chạy bằng Docker / Docker Compose

Image Docker dựa trên `manimcommunity/manim:v0.18.0`, đã tích hợp đầy đủ FFmpeg, TeX Live, `dvisvgm` và gói tiếng Việt `vntex`.

- **Chạy trực tiếp từ GitHub Container Registry (GHCR)**:
  ```bash
  docker run -d --name manim-studio \
    -p 8765:8765 \
    -v "$(pwd)/saved_animations:/app/saved_animations" \
    ghcr.io/hoangftran1808-ctrl/manim-compiler-studio:latest
  ```
- **Hoặc tự build và chạy với Docker Compose**:
  ```bash
  docker compose up -d --build
  ```
- Truy cập: **`http://127.0.0.1:8765/vi/playground`**.

### 5. Chia sẻ nhanh & Triển khai Cloud

- **Chia sẻ tạm thời từ máy Mac (Cloudflare Quick Tunnel, 0 đồng)**:
  Chạy [`start_public.command`](./start_public.command) để khởi động `server.py` tại cổng `8765` kèm đường hầm công khai `cloudflared` (nếu đã cài `cloudflared`).
- **Triển khai Docker Image qua GitHub Actions (GHCR)**:
  Workflow [`.github/workflows/build-ghcr.yml`](./.github/workflows/build-ghcr.yml) tự động build image `linux/amd64` lên `ghcr.io/<username>/manim-compiler-studio:latest` mỗi khi đẩy code lên nhánh `main` (có thể dùng với các nền tảng chạy container cổng `8765` như Render, Fly.io qua [`fly.toml`](./fly.toml), máy chủ VPS, hoặc cấu hình tham chiếu ClawCloud Run trong [`deploy_github_clawcloud.sh`](./deploy_github_clawcloud.sh) với tối thiểu `2048 MB RAM` / `1 CPU`).
- **Hugging Face Docker Spaces**:
  Hỗ trợ cấu hình sẵn trong `README.md` (`sdk: docker`, `app_port: 8765`) và script [`deploy_huggingface.sh`](./deploy_huggingface.sh).

---

## Hướng dẫn sử dụng Playground

Xem tài liệu hướng dẫn đầy đủ tại **[`docs/GUIDE.md`](./docs/GUIDE.md)** hoặc mở bản hướng dẫn trực quan **[`HuongDan_CaiDat_ChiTiet.html`](./HuongDan_CaiDat_ChiTiet.html)** và **[`HuongDan_CaiDat_Va_SuDung.txt`](./HuongDan_CaiDat_Va_SuDung.txt)**.

### Quy trình nhanh 4 bước
1. Truy cập `http://127.0.0.1:8765/vi/playground`.
2. Chọn 1 trong **9 mẫu toán học** trên thanh công cụ hoặc dán mã nguồn Manim của bạn vào trình soạn thảo.
3. Chọn chất lượng **`1080p · 30fps`** hoặc **`1080p · 60fps`**, sau đó nhấn **Kết xuất** (hoặc tổ hợp phím **`Ctrl/⌘ + Enter`**).
4. Xem trực tiếp kết quả video Full HD, theo dõi từng nhịp hoạt ảnh đồng bộ theo dòng lệnh, hoặc tải về file `.mp4`, `.py`, `.png`. Mọi tác phẩm đều được lưu tự động trong thư mục `saved_animations/`.

### Đoạn mã thử nghiệm nhanh
```python
from manim import *

class QuickHelloScene(Scene):
    def construct(self):
        title = Text("Manim Compiler Studio · 1080p", font_size=40, color=GREEN)
        circle = Circle(radius=1.5, color=BLUE)
        square = Square(side_length=2.4, color=YELLOW)

        self.play(Write(title.to_edge(UP)), run_time=1.0)
        self.play(Create(circle), run_time=1.0)
        self.play(Transform(circle, square), run_time=1.2)
        self.wait(0.5)
```

---

## Kiến trúc biên dịch & Mã chẩn đoán (`MC001`–`MC013`)

| Mã | Mức độ | Giai đoạn | Ý nghĩa |
|---|---|---|---|
| `MC001` | Error | `lexical_ast` | Lỗi cú pháp / thụt lề Python |
| `MC002` | Error | `semantic_sandbox` | Vi phạm sandbox (cấm `os`, `sys`, `subprocess`, `socket`, `open`, `eval`, `exec`, ...) |
| `MC003` | Warning | `semantic_sandbox` | Thiếu import Manim — tự động bổ sung `from manim import *` |
| `MC004` | Error | `semantic_sandbox` | Không tìm thấy lớp kế thừa `Scene` / `ThreeDScene` / ... |
| `MC005` | Error | `semantic_sandbox` | Thiếu phương thức `def construct(self):` |
| `MC006` | Error | `semantic_sandbox` | Sai chữ ký tham số của `construct(self)` |
| `MC007` | Warning | `semantic_sandbox` | Phát hiện ký hiệu ManimGL cũ — tự động chuyển đổi sang Manim CE |
| `MC008` | Error | `semantic_sandbox` | Lời gọi `self.play()` rỗng hoặc `run_time` / `self.wait()` `<= 0` |
| `MC009` | Error | `semantic_sandbox` | Định danh (biến/hàm) chưa được khai báo trong scope |
| `MC010` | Warning | `ir_lowering` | Timeline rỗng (không có `play`/`wait`/`add`) |
| `MC011` | Warning | `ir_lowering` | Tự động hạ bậc `MathTex`/`Tex` sang Unicode `Text` khi thiếu TeX |
| `MC012` | Error | `manim_runtime` | Ngoại lệ phát sinh trong quá trình chạy Manim runtime |
| `MC013` | Warning | `ir_lowering` | Tự động ánh xạ hằng màu CSS (`CYAN`, `MAGENTA`, `LIME`, ...) sang mã hex |

---

## Danh sách REST API

| Phương thức | Endpoint | Mô tả |
|---|---|---|
| `GET` | `/vi/playground`, `/en/playground`, `/` | Giao diện Web Playground & SPA routes |
| `GET` | `/api/health` | Kiểm tra trạng thái engine, phiên bản Manim, chế độ LaTeX và danh sách quy tắc `MC001`–`MC013` |
| `GET` | `/api/templates`, `/api/library` | Lấy danh sách 9 mẫu hoạt ảnh toán học tích hợp |
| `GET` | `/api/saved-animations` | Liệt kê các video 1080p và mã nguồn `.py` đã lưu |
| `GET` | `/api/artifacts/<rel_path>` | Phát trực tuyến video `.mp4` (hỗ trợ HTTP `Range`) hoặc tải mã nguồn `.py` |
| `POST` | `/api/compile/check` | Phân tích tĩnh AST, bảng ký hiệu và timeline IR (không render video) |
| `POST` | `/api/compile/start` | Tạo tác vụ biên dịch & render bất đồng bộ (trả `job_id`) |
| `GET` | `/api/compile/status/<job_id>` | Theo dõi tiến độ và nhận kết quả của job render |
| `POST` | `/api/compile/render` | Biên dịch và render đồng bộ trả trực tiếp đường dẫn video 1080p |
| `POST` | `/api/compile/fix` | Tự động sửa lỗi cú pháp/import/API Manim (`Auto-Fix`) |
| `POST` | `/api/creator/generate` | Sinh khung mã nguồn Manim từ mô tả prompt |

---

## Cấu trúc thư mục dự án

```text
manim-compiler-studio/
├── compiler/                     # Bộ biên dịch 5 giai đoạn & runtime accelerator
│   ├── __init__.py               # Public API của gói compiler
│   ├── analyzer.py               # Phân tích AST, sandbox, symbol table, timeline IR & auto-fix
│   ├── diagnostics.py            # Định nghĩa quy tắc MC001–MC013 và cấu trúc dữ liệu kết quả
│   ├── renderer.py               # Điều phối Manim 1080p, cache SHA-256, 3D Turbo & parallel chunking
│   └── templates.py              # 9 mẫu hoạt ảnh toán học & bộ sinh mẫu theo chủ đề
├── web/                          # Giao diện Web Studio (Zero-dependency Vanilla HTML/CSS/JS)
│   ├── index.html                # Bố cục Playground, Creator, Thư viện & Tác phẩm của tôi
│   ├── styles.css                # Giao diện hiện đại & theme editor VS Code Dark+
│   └── app.js                    # Syntax highlighter tối ưu, auto-save, async polling & timeline sync
├── tests/
│   └── test_compiler.py          # Bộ 46 unit & integration tests toàn diện
├── docs/
│   ├── GUIDE.md                  # Hướng dẫn chi tiết sử dụng, API & xử lý sự cố
│   └── preview.png               # Ảnh chụp giao diện Playground
├── .github/
│   ├── workflows/
│   │   ├── ci.yml                # CI kiểm tra cú pháp & static compiler tests
│   │   └── build-ghcr.yml        # Tự động build & push Docker image lên GHCR
│   ├── ISSUE_TEMPLATE/           # Mẫu báo lỗi (Bug Report) & đề xuất tính năng
│   └── PULL_REQUEST_TEMPLATE.md  # Checklist tiêu chuẩn cho Pull Request
├── server.py                     # HTTP Server đa luồng (ThreadingHTTPServer) cổng 8765
├── launch_studio.py              # Trình khởi chạy đa nền tảng (tự tạo .venv, chạy ngầm, mở trình duyệt)
├── build_drive_package.py        # Công cụ đóng gói bản ZIP portable sạch cho Windows & macOS
├── Chay_Mac.command              # Nút khởi chạy 1-Click cho macOS
├── Chay_Windows.bat              # Nút khởi chạy 1-Click cho Windows
├── start_public.command          # Khởi chạy cục bộ kèm Cloudflare Quick Tunnel trên macOS
├── Dockerfile                    # Cấu hình container Manim CE + TeX Live + vntex
├── docker-compose.yml            # Cấu hình chạy nhanh bằng Docker Compose
├── fly.toml                      # Cấu hình tham chiếu cho Fly.io
├── requirements.txt              # Phụ thuộc Python tối thiểu (manim, imageio-ffmpeg)
├── HuongDan_CaiDat_ChiTiet.html  # Trang hướng dẫn cài đặt trực quan cho người dùng cuối
├── HuongDan_CaiDat_Va_SuDung.txt # Bản hướng dẫn cài đặt dạng văn bản thuần
├── CONTRIBUTING.md               # Quy trình đóng góp mã nguồn
├── CODE_OF_CONDUCT.md            # Quy tắc ứng xử cộng đồng
├── SECURITY.md                   # Chính sách bảo mật & báo cáo lỗ hổng
└── LICENSE                       # Giấy phép mã nguồn mở MIT
```

---

## Kiểm thử & Đóng gói Portable ZIP

### Chạy toàn bộ bộ kiểm thử (46 tests)
```bash
python -m unittest discover -s tests -v
```

### Tạo gói nén Portable ZIP (Windows & macOS)
```bash
python build_drive_package.py --output ./Manim-Studio-Tool-Win-Mac.zip
```

---

## Khắc phục sự cố thường gặp

- **macOS chặn `Chay_Mac.command`**: Vào *System Settings → Privacy & Security → Open Anyway*, hoặc chạy `xattr -dr com.apple.quarantine . && chmod +x Chay_Mac.command && ./Chay_Mac.command`.
- **Lỗi cài `pycairo`/`manimpango` trên macOS**: Cài trước thư viện đồ họa bằng `brew install cairo pango pkg-config ffmpeg`.
- **Lỗi thiếu `ffmpeg`**: Chạy `pip install imageio-ffmpeg` hoặc cài FFmpeg vào `PATH` hệ thống.
- **Công thức tiếng Việt trong `Tex`/`MathTex` báo lỗi trên máy chưa có LaTeX**: Công cụ tự động hạ bậc sang Unicode `Text` (`MC011`); nếu muốn dùng TeX gốc, cài TeX Live / MiKTeX kèm gói `vntex`.
- **Xem log máy chủ chạy nền**: Kiểm tra tệp `.manim_builds/server.log`.

Chi tiết thêm xem tại **[`docs/GUIDE.md`](./docs/GUIDE.md)**.

---

## Đóng góp & Giấy phép

- Mọi đóng góp, báo lỗi hoặc đề xuất tính năng đều được hoan nghênh — vui lòng xem [CONTRIBUTING.md](./CONTRIBUTING.md), [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md) và [SECURITY.md](./SECURITY.md).
- Dự án phát hành theo giấy phép **[MIT License](./LICENSE)**.
- **Tác giả**: Hoang Tran (`hoangftran1808@gmail.com`).
