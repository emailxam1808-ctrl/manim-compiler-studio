---
name: Bug Report
about: Báo cáo lỗi khi cài đặt, biên dịch AST hoặc render video 1080p
title: "[Bug] "
labels: bug
assignees: ""
---

## Mô tả lỗi
Mô tả ngắn gọn và rõ ràng lỗi bạn gặp phải.

## Các bước tái hiện
1. Mở giao diện Playground hoặc chạy file khởi động (`Chay_Mac.command` / `Chay_Windows.bat` / `server.py`)
2. Dán mã nguồn hoặc thực hiện thao tác: `...`
3. Nhấn `Kết xuất` và thấy lỗi: `...`

## Mã nguồn Manim tái hiện (nếu có)
```python
from manim import *

class ReproScene(Scene):
    def construct(self):
        ...
```

## Kết quả mong đợi
Mô tả hành vi bạn kỳ vọng xảy ra.

## Log lỗi / Ảnh chụp màn hình
Dán thông báo chẩn đoán (`MC001`–`MC013`), log trong `.manim_builds/server.log` hoặc ảnh chụp màn hình tại đây.

## Môi trường
- Hệ điều hành: (ví dụ: macOS 15.x Apple Silicon / Windows 11 / Ubuntu 24.04 / Docker)
- Phiên bản Python: (ví dụ: 3.12)
- Phiên bản Manim Community: (ví dụ: v0.22.1)
- Trình duyệt: (ví dụ: Chrome / Safari / Edge)
