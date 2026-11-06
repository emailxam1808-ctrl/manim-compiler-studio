# NHẬT KÝ THI CÔNG (CODER STAGE 2 - BỔ SUNG NATIVE TEX LIVE 2026 & FIX MC011/MC012)

## 1. Cài đặt công cụ hệ thống (Native TeX Live 2026 + `dvisvgm` + 23 gói LaTeX Manim)
- Cài đặt bộ biên dịch TeX Live 2026 (`TinyTeX`) tại `/Users/huyhoang/Library/TinyTeX/bin/universal-darwin/`.
- Cập nhật `tlmgr` và cài đặt đầy đủ 23 gói LaTeX mà `TexTemplate` mặc định của Manim Community Edition (`v0.22.1`) yêu cầu khi biên dịch `MathTex`, `Tex`, `Axes(axis_config={"include_numbers": True})`, `DecimalNumber`, và `get_axis_labels()`:
  - `dvisvgm` (`v3.6`), `standalone`, `preview`, `doublestroke`, `relsize`, `fundus-calligra`, `wasysym`, `physics`, `jknapltx`, `rsfs`, `microtype`, `babel-english`, `babel-vietnamese`, `vntex`, `cm-super`, `adjustbox`, `collectbox`, `currfile`, `filemod`, `gincltex`, `hyphen-english`, `svn-prov`.
- Liên kết (symlink) toàn bộ thực thi `latex`, `pdflatex`, `xelatex`, `lualatex`, `dvisvgm`, `tlmgr` vào `/Users/huyhoang/.local/bin/` và `/Users/huyhoang/.local/share/mamba/envs/manim/bin/`, đồng thời cấu hình `/Users/huyhoang/.zshenv`.

## 2. Các tệp mã nguồn đã cập nhật
1. `compiler/analyzer.py`:
   - Bổ sung `EXTRA_LATEX_BIN_DIRS` và hàm `ensure_latex_environment()` để luôn nạp đường dẫn `/Users/huyhoang/Library/TinyTeX/bin/universal-darwin`, `/Users/huyhoang/.local/share/mamba/envs/manim/bin`, và `/Users/huyhoang/.local/bin` vào `os.environ["PATH"]`.
   - Hàm `has_system_latex()` trả về `True` khi phát hiện `latex` và `dvisvgm` thực thụ, giúp giữ nguyên 100% các lệnh `MathTex(...)` và `Tex(...)` mà không phát cảnh báo `[MC011]`.
   - Bổ sung `DashedVMobject`, `Angle`, `RightAngle`, `TexTemplate`, `TexFontTemplates` vào tập từ điển `KNOWN_MOBJECT_TYPES` / `KNOWN_MANIM_GLOBALS`.
2. `compiler/renderer.py`:
   - Cập nhật `env["PATH"]` trong `compile_and_render()` bao gồm `~/Library/TinyTeX/bin/universal-darwin` để mọi tiến trình con `manim render` và các hàm nội bộ của Manim (`Axes` có `include_numbers=True`, `get_axis_labels`, `DecimalNumber`) gọi trực tiếp `latex` + `dvisvgm`, triệt tiêu hoàn toàn lỗi `[MC012] FileNotFoundError: [Errno 2] No such file or directory: 'latex'`.
3. `compiler/templates.py`:
   - Bổ sung mẫu `quartic_function_analysis` (**Khảo Sát Hàm Trùng Phương $y = f(x) = x^4 - 2x^2 - 1$**) sử dụng `Axes(..., axis_config={"include_numbers": True})`, `x_label=MathTex("x", font_size=28)`, `y_label=MathTex("y", font_size=28)`, `equation = MathTex(r"y = f(x) = x^4 - 2x^2 - 1")`, `label_max = MathTex(r"(0, -1)", font_size=22, color=RED)`, `label_min1 = MathTex(r"(-1, -2)", font_size=22, color=GREEN)`, `label_min2 = MathTex(r"(1, -2)", font_size=22, color=GREEN)`.
