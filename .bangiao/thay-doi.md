# Nhật Ký Thi Công — Chuẩn Hóa Deploy ClawCloud Run Qua GHCR (Stage 2: Coder)

## Tập Tin Đã Tạo / Cập Nhật

1. **[.github/workflows/build-ghcr.yml](file:///Users/huyhoang/Downloads/manim-compiler-studio/.github/workflows/build-ghcr.yml)**
   - GitHub Actions workflow build Docker image kiến trúc `linux/amd64` từ [Dockerfile](file:///Users/huyhoang/Downloads/manim-compiler-studio/Dockerfile) bằng runner miễn phí và tự động gắn tag lowercase qua `docker/metadata-action@v5` lên `ghcr.io/<owner>/manim-compiler-studio:latest`.

2. **[deploy_github_clawcloud.sh](file:///Users/huyhoang/Downloads/manim-compiler-studio/deploy_github_clawcloud.sh)** (đã cấp `+x`)
   - Xác thực token GitHub (`repo` + `workflow`), tự tạo/kiểm tra public repo `manim-compiler-studio`, đẩy nhánh `main` qua `GIT_ASKPASS` tạm thời (tự xóa khi thoát), và in thông số tạo App trên ClawCloud Run (cổng `8765`, `2048 MB` RAM, Public Access).

3. **[README.md](file:///Users/huyhoang/Downloads/manim-compiler-studio/README.md)**
   - Cập nhật hướng dẫn deploy lên ClawCloud Run và ghi chú rõ chính sách Hugging Face Docker PRO mới phát hiện (HTTP 402).
