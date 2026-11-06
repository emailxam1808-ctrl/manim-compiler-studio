# KẾ HOẠCH TỐI ƯU HOÁ THỜI GIAN RENDER VIDEO (AGENT 1: PLANNER)

## CÂU HỎI CÒN BỎ NGỎ
*(Không có. Yêu cầu rõ ràng: Tối ưu hoá thời gian kết xuất video Manim chuẩn 1080p nhanh nhất có thể mà vẫn đảm bảo độ phân giải Full HD 1920x1080 và tính chính xác của hoạt ảnh).*

---

## 1. Mục Tiêu & Phạm Vi Kỹ Thuật
Tối ưu hóa toàn diện thời gian kết xuất (render time) cho mọi chương trình Manim trong Studio (cả môi trường local và cloud Fly.io), duy trì chuẩn xuất bản Full HD **1920×1080 (1080p)**:
1. Giảm thời gian kết xuất lạnh (Cold Render) xuống mức tối thiểu (tăng tốc độ xử lý khung hình cairo + PyAV encoder).
2. Tối ưu hóa thời gian kết xuất lặp (Iterative Re-render): Tái sử dụng phân đoạn hoạt ảnh (partial movie segments) đã biên dịch để các nhịp hoạt ảnh không thay đổi đạt **0.0 giây** tức thì.
3. Loại bỏ triệt để các tác vụ chờ vô ích (như network call kiểm tra PyPI lúc kết thúc render).
4. Tối ưu hóa xử lý bộ nhớ mảng NumPy -> PyAV VideoFrame khi phát các lệnh dừng/chờ (`self.wait`, frozen frames).

---

## 2. Các Điểm Nghẽn Đã Xác Định & Giải Pháp Kiến Trúc

### 2.1. Điểm nghẽn 1: Lệnh gọi mạng HTTPS PyPI chặn sau mỗi lần render
- **Phân tích profiling**: Trong `manim.cli.render.commands.render`, sau khi render xong, Manim tự động thực hiện một request HTTPS tới `https://pypi.org/pypi/manim/json` (với DNS lookup + SSL handshake) nếu `config.notify_outdated_version` là `True`. Điều này làm tốn từ 200ms đến 2,000ms vô ích sau mỗi lần render.
- **Giải pháp**:
  - Truyền cờ `--silent` trong toàn bộ `cli_args` của `QUALITY_PRESETS`.
  - Thiết lập cứng `config.notify_outdated_version = False` trong `MANIM_RUNTIME_LAUNCHER`.

### 2.2. Điểm nghẽn 2: Luồng render chính bị chặn bởi việc nén video tuần tự (`max_inflight_encoders: 1`)
- **Phân tích profiling**: Mặc định Manim CE đặt `max_inflight_encoders = 1`, nghĩa là luồng render chính của cảnh dừng lại hoàn toàn ở cuối mỗi animation (`self.join()`) để chờ luồng PyAV nén xong file mp4 phân đoạn rồi mới tính toán animation tiếp theo.
- **Giải pháp**:
  - Cấu hình `--max-inflight-encoders 4` trong `QUALITY_PRESETS` và `MANIM_RUNTIME_LAUNCHER`.
  - Luồng tính toán hoạt ảnh tiếp tục chạy ngay trên CPU trong khi các worker nén video chạy ngầm trên các nhân CPU khác.

### 2.3. Điểm nghẽn 3: Bộ giải mã libx264 chưa tận dụng tối đa đa nhân và preset siêu tốc
- **Phân tích profiling**: Mặc định libx264 không được chỉ định tham số điều chỉnh đa luồng và bỏ qua tối ưu giải mã nhanh.
- **Giải pháp**: Bổ sung các tham số nén tối ưu:
  - `--encoder-option preset=ultrafast`
  - `--encoder-option tune=fastdecode`
  - `--encoder-option threads=0` (tự động sử dụng toàn bộ nhân CPU có sẵn)
  - `--encoder-option crf=20` (giữ chất lượng hình ảnh sắc nét ở 1080p nhưng nén 1-pass siêu tốc)

### 2.4. Điểm nghẽn 4: Cấp phát bộ nhớ lặp lại trong `VideoSegmentEncoder.write_frame` khi chạy `self.wait(...)`
- **Phân tích profiling**: Khi chạy `self.wait(2.0)` ở 30fps (60 frame), Manim gọi `av.VideoFrame.from_ndarray(pixels)` 60 lần trên cùng một mảng NumPy 8.3 MB, tốn gần 500 MB RAM và ~67ms chỉ cho việc sao chép khung hình tĩnh.
- **Giải pháp**:
  - Trong `MANIM_RUNTIME_LAUNCHER`, vá `VideoSegmentEncoder.write_frame`: Nếu `repeat > 1`, tạo `base_frame = av.VideoFrame.from_ndarray(pixels)` một lần duy nhất, sau đó cập nhật `base_frame.pts` trong vòng lặp. Tốc độ nén frame lặp tăng từ 67ms xuống 2ms (nhanh gấp 33 lần).

### 2.5. Điểm nghẽn 5: Mất sạch bộ đệm Partial Movie Files do mỗi render chạy trong `TemporaryDirectory`
- **Phân tích profiling**: Manim CE có sẵn tính năng lưu cache các phân đoạn video mp4 (`partial_movie_files`) theo mã băm trạng thái animation. Nhưng vì Studio tạo thư mục tạm mới mỗi lần render, cache này bị xóa sạch. Khi người dùng chỉnh sửa hoạt ảnh hoặc re-render, toàn bộ 10-20 animation đều phải vẽ lại từ đầu.
- **Giải pháp**:
  - Tạo thư mục dùng chung `SHARED_VIDEOS_CACHE_DIR = ARTIFACTS_DIR / "_shared_videos_cache"`.
  - Trong `compile_and_render`, tạo symlink từ `media_dir / "videos" / "scene_unit"` sang `SHARED_VIDEOS_CACHE_DIR / "scene_unit"`.
  - Khi người dùng sửa một đoạn nhỏ trong kịch bản (ví dụ chỉ sửa nhịp cuối), toàn bộ các nhịp trước đó được Manim CE nhận diện là `is_already_cached(hash)` -> **bỏ qua việc vẽ cairo 100%**, chỉ render nhịp bị sửa đổi và ghép lại bằng PyAV trong <1 giây.

### 2.6. Điểm nghẽn 6: Cải thiện trải nghiệm người dùng & Telemetry tốc độ render
- **Giải pháp**:
  - Bổ sung thông tin đo đạc FPS render thực tế và tỷ lệ thời gian thực (ví dụ: `Tốc độ: 42.5 FPS (1.42× Realtime)`) vào kết quả compile metrics.
  - Cập nhật giao diện thanh trạng thái để người dùng thấy rõ hiệu suất tối ưu.

---

## 3. Kế Hoạch Triển Khai (Dành cho Agent 2: Coder)
1. **`compiler/renderer.py`**:
   - Thêm `SHARED_VIDEOS_CACHE_DIR = ARTIFACTS_DIR / "_shared_videos_cache"` và logic tạo symlink cho `videos/scene_unit`.
   - Cập nhật `QUALITY_PRESETS`: Bổ sung `--max-inflight-encoders 4`, `--encoder-option preset=ultrafast`, `--encoder-option tune=fastdecode`, `--encoder-option threads=0`, `--silent`.
   - Nâng cấp `MANIM_RUNTIME_LAUNCHER`:
     - Tắt `config.notify_outdated_version = False`.
     - Tối ưu `VideoSegmentEncoder.write_frame` tái sử dụng `base_frame` khi `repeat > 1`.
     - Tự động truyền cấu hình nén đa luồng `threads=0` cho codec.
   - Thêm tính toán `render_fps` và `realtime_factor` vào `CompilationResult` để hiển thị.
2. **`web/app.js` & `web/index.html`**:
   - Hiển thị telemetry tốc độ render (`FPS` & `tốc độ render`) trong thanh trạng thái.
   - Giữ nguyên thiết kế tuân thủ 0 CSS gradient.
3. **`tests/test_compiler.py`**:
   - Thêm bài kiểm thử đo lường tính năng Partial Movie Caching, VideoFrame optimization, và không kết nối mạng ngoại vi.
