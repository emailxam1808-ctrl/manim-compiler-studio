# Bản Vẽ Thi Công — Chuẩn Hóa Deploy Lên ClawCloud Run Qua GHCR (Stage 1: Planner)

## Kiến Trúc Triển Khai ClawCloud Run
ClawCloud Run (`https://run.claw.cloud`) chạy container Docker (kiến trúc `linux/amd64`) từ Container Registry (`ghcr.io` hoặc Docker Hub) thông qua App Launchpad (`Image -> Port 8765 -> Public URL`). Vì máy Mac chưa cài Docker Desktop và chưa kết nối GitHub remote, giải pháp an toàn & 0 đồng là:
1. Tạo GitHub Actions workflow `.github/workflows/build-ghcr.yml` để GitHub build Docker image (`linux/amd64`) miễn phí trên cloud và đẩy lên `ghcr.io/<username>/manim-compiler-studio:latest`.
2. Tạo script `deploy_github_clawcloud.sh` để đẩy nhanh toàn bộ mã nguồn lên GitHub repo công khai qua `GIT_ASKPASS` tạm thời (an toàn, không lưu token).
3. Cập nhật [README.md](file:///Users/huyhoang/Downloads/manim-compiler-studio/README.md) loại bỏ thông tin cũ về Hugging Face Docker miễn phí (vốn đã yêu cầu PRO HTTP 402) và hướng dẫn đầy đủ quy trình ClawCloud Run (cổng `8765`, RAM tối thiểu `2048 MB`).

## Tập Tin Dự Kiến Sửa / Tạo
1. **[.github/workflows/build-ghcr.yml](file:///Users/huyhoang/Downloads/manim-compiler-studio/.github/workflows/build-ghcr.yml)**
2. **[deploy_github_clawcloud.sh](file:///Users/huyhoang/Downloads/manim-compiler-studio/deploy_github_clawcloud.sh)**
3. **[README.md](file:///Users/huyhoang/Downloads/manim-compiler-studio/README.md)**
4. **[tests/test_compiler.py](file:///Users/huyhoang/Downloads/manim-compiler-studio/tests/test_compiler.py)**
