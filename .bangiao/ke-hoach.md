# KẾ HOẠCH THI CÔNG: TÍNH NĂNG XUẤT SOURCE CODE (PYTHON .PY) CHO ANIMG 1080P MANIM STUDIO

## CÂU HỎI CÒN BỎ NGỎ
*(Không có. Yêu cầu rõ ràng: người dùng muốn tính năng xuất source code Python (.py) từ phần mềm).*

---

## 1. Mục Tiêu & Yêu Cầu Thiết Kế
1. **Trải nghiệm người dùng trực quan, dễ tìm thấy chức năng xuất source code**:
   - **Vị trí 1 (Video Actions Bar)**: Đặt nút "Xuất Source Code (.py)" ngay cạnh nút "Chụp ảnh 1080p (.png)" và "Tải Video 1080p (.mp4)" ở khu vực điều khiển video chính. Người dùng sau khi xem video có thể bấm 1 click để tải ngay mã nguồn Python tạo ra video đó.
   - **Vị trí 2 (Editor Toolbar Header)**: Thêm nút "Xuất file .py" trực quan cạnh nút "Sao chép mã" (`btnCopyCode`) ở góc trên của trình soạn thảo.
   - **Vị trí 3 (Thư viện Hoạt Ảnh Đã Lưu - Saved Animations)**: Thêm nút "Tải Code .py" bên cạnh nút "Tải MP4" và "Tải vào Editor" cho từng animation được lưu trên máy.
2. **Backend & Lưu trữ đĩa**:
   - Đảm bảo backend lưu trữ file `.py` kèm theo mọi job render trong `.manim_builds/{job_id}/{scene_name}.py` và `saved_animations/{scene_name}_{job_id}.py`.
   - Bổ sung endpoint tải file nguồn: `/api/artifacts/{job_id}/{scene_name}.py` với header `Content-Disposition: attachment; filename="{scene_name}.py"`.
3. **Quy tắc thiết kế UI**:
   - Sử dụng gam màu phẳng hiện đại, năng động (`#00ED64`, `#001E2B`, `#2563EB`, `#FFFFFF`, v.v.).
   - Tuyệt đối **KHÔNG** sử dụng bất kỳ gradient nào (`linear-gradient`, `radial-gradient`, `conic-gradient`).
4. **Kiểm thử**:
   - Kiểm tra tải file .py từ frontend (Blob download) và từ backend endpoint qua HTTP GET.
   - Toàn bộ test suite unittest phải đạt 100% PASSED.

---

## 2. Kế Hoạch Thay Đổi Tệp Cụ Thể
1. `compiler/renderer.py`:
   - Khi render hoàn tất hoặc cache hit, lưu thêm file `{target_scene}.py` vào `job_dir` (`.manim_builds/{job_id}/{target_scene}.py`).
2. `server.py`:
   - Cập nhật `/api/artifacts/` để phục vụ cả file `.py` (MIME `text/x-python; charset=utf-8`) kèm `Content-Disposition: attachment` bên cạnh file `.mp4`.
3. `web/index.html`:
   - Thêm nút `btnExportSourceCode` ("Xuất Code Python (.py)") vào `video-action-buttons` ở Video Actions Bar.
   - Thêm nút `btnEditorExportPy` ("Xuất .py") vào `editor-header-actions` cạnh `btnCopyCode`.
4. `web/app.js`:
   - Cập nhật logic tải file: lấy tên scene chuẩn xác, lưu tên file `{scene_name}.py`.
   - Gắn sự kiện cho các nút xuất code mới.
   - Bổ sung nút "Tải Code .py" trong danh sách `Saved Animations`.
5. `tests/test_compiler.py`:
   - Bổ sung unit test kiểm tra việc tạo file `.py` trong artifact directory và endpoint tải `.py` từ HTTP server.
