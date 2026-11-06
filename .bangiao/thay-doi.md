# NHẬT KÝ THI CÔNG (CODER STAGE 2 - TÍNH NĂNG XUẤT SOURCE CODE PYTHON .PY)

## 1. Mục Tiêu Thực Hiện
Bổ sung đầy đủ chức năng xuất / tải mã nguồn Python (.py) cho người dùng ở các vị trí trực quan nhất trên giao diện và backend:
1. **Video Actions Bar**: Thêm nút `btnExportSource` ("Xuất Source Code (.py)") nằm ngay dưới video 1080p, cạnh nút "Chụp ảnh 1080p (.png)" và "Tải Video 1080p (.mp4)".
2. **Editor Header Bar**: Thêm nút `btnExportCodeTop` ("Xuất file .py") ở thanh công cụ góc trên của trình soạn thảo, ngay cạnh nút "Sao chép mã" (`btnCopyCode`).
3. **Thư viện Hoạt Ảnh Đã Lưu (Saved Animations)**: Thêm nút `btn-download-saved-py` ("Tải Code .py") cho từng animation đã lưu trên đĩa máy tính.
4. **Backend Artifact Storage & Endpoint**:
   - `compiler/renderer.py`: Lưu file `{target_scene}.py` vào `.manim_builds/{job_id}/{target_scene}.py` cùng với video `.mp4`.
   - `compiler/diagnostics.py`: Bổ sung trường `source_code_url: str | None` trong `CompilationResult`.
   - `server.py`: Xử lý endpoint `/api/artifacts/{job_id}/{scene}.py` trả về MIME `text/x-python; charset=utf-8` và header `Content-Disposition: attachment; filename="{scene}.py"`.

## 2. Các Tệp Đã Chỉnh Sửa
- `compiler/diagnostics.py`: Thêm trường `source_code_url` vào `CompilationResult` và hàm `to_dict()`.
- `compiler/renderer.py`: Tự động tạo và lưu trữ `{target_scene}.py` vào thư mục artifact `job_dir` cho cả lần render mới lẫn cache hit; bổ sung `source_code_url` vào kết quả và `source_url` vào `saved_animations/index.json`.
- `server.py`: Cập nhật handler `/api/artifacts/` để tải file `.py` trực tiếp qua HTTP.
- `web/index.html`: Thêm nút `btnExportCodeTop` ở Header Editor và `btnExportSource` ở Video Actions Bar.
- `web/app.js`: Nâng cấp hàm `downloadPythonSource()` tự động đặt tên file `{SceneName}.py` chuẩn hóa, gắn sự kiện cho các nút mới và thêm chức năng tải code trong thẻ Saved Animations.
- `tests/test_compiler.py`: Thêm bài kiểm thử `test_happy_path_export_source_code_and_py_artifact_endpoint`.
