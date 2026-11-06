# BÁO CÁO KẾT QUẢ KIỂM THỬ (TESTER STAGE 3 - NATIVE TEX LIVE 2026 & QUARTIC FUNCTION)

## 1. Lệnh Thực Thi Kiểm Thử
```bash
/Users/huyhoang/.local/share/mamba/envs/manim/bin/python -m unittest discover -s tests -v
```

## 2. Kết Quả Tổng Quan
- **Tổng số bài kiểm thử (Tests)**: `18 / 18 PASSED` (`OK`)
- **Thời gian chạy**: `5.201s`
- **Số lỗi (`MC011` / `MC012` khi render `MathTex` + `Axes(include_numbers=True)`)**: `0`

## 3. Chi Tiết 18 Kịch Bản Kiểm Thử
1. `test_happy_path_quartic_function_native_latex_and_axes_numbers`: **PASSED** — Biên dịch và xuất video MP4 1080p thực tế cho bài toán **Khảo sát hàm trùng phương $y = f(x) = x^4 - 2x^2 - 1$** với `Axes(axis_config={"include_numbers": True})`, `x_label=MathTex("x")`, `y_label=MathTex("y")`, `equation=MathTex(r"y = f(x) = x^4 - 2x^2 - 1")`, `label_max=MathTex(r"(0, -1)")`, `label_min1=MathTex(r"(-1, -2)")`, `label_min2=MathTex(r"(1, -2)")` bằng `latex` + `dvisvgm` thực thụ, không phát sinh bất kỳ cảnh báo `[MC011]` hay lỗi `[MC012]` nào.
2. `test_edge_case_mathtex_unicode_lowering_mc011`: **PASSED** — Xác nhận `has_system_latex() == True` giữ nguyên `MathTex(...)` và kiểm tra độc lập bộ hạ cấp `_LatexFallbackTransformer`.
3. `test_happy_path_all_math_templates_pass_static_compiler`: **PASSED** — Toàn bộ 9 mẫu toán học (bao gồm `quartic_function_analysis`) vượt qua trình biên dịch tĩnh với 0 lỗi.
4. `test_happy_path_real_manim_render_and_cache_hit`: **PASSED**
5. `test_happy_path_timeline_ir_and_symbol_table_extraction`: **PASSED**
6. `test_1080p_presets_and_saved_animations_persistence`: **PASSED**
7. `test_edge_case_deterministic_auto_fix`: **PASSED**
8. `test_edge_case_multi_scene_selection`: **PASSED**
9. `test_failure_mc001_syntax_error`: **PASSED**
10. `test_failure_mc002_sandbox_security_violation`: **PASSED**
11. `test_failure_mc003_missing_manim_import`: **PASSED**
12. `test_failure_mc004_missing_scene_subclass`: **PASSED**
13. `test_failure_mc005_and_mc006_invalid_construct`: **PASSED**
14. `test_failure_mc007_legacy_manimgl_api`: **PASSED**
15. `test_failure_mc008_invalid_play_or_runtime`: **PASSED**
16. `test_failure_mc009_undefined_identifier`: **PASSED**
17. `test_http_server_endpoints`: **PASSED**
18. `test_strict_no_gradient_css_design_rule`: **PASSED**

---
# BỔ SUNG (2026-11-06 10:25)
- `20 / 20 PASSED` (`OK`, 2.93s).
- `test_edge_case_css_color_alias_and_nested_scope_mc013`: PASSED — tái hiện `CYAN`, `set_color_by_gradient(CYAN, TEAL)`, `for tau in ...` trong hàm lồng, `for tv in ...` + gọi hàm định nghĩa sau, `MathTex(r"\text{Pha nạp: } ...")`; 0 MC009, 1 MC013, render thật MP4 1920x1080.
- `test_failure_mc009_still_catches_real_typos_in_nested_scopes`: PASSED — lỗi gõ sai thật trong hàm lồng vẫn bị bắt.
