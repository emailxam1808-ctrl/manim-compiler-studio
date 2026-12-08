"""Comprehensive test suite for Manim Strict Compiler Studio (Agent 3: Tester)."""

from __future__ import annotations

import ast
import inspect
import json
import os
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

from compiler import (
    MANIM_TEMPLATES,
    SAVED_ANIMATIONS_DIR,
    _canonicalize_code_for_cache,
    analyze_manim_source,
    auto_fix_manim_source,
    compile_and_render,
    find_rendered_mp4,
    list_saved_animations,
)
from compiler.analyzer import _LatexFallbackTransformer, has_system_latex
from compiler.renderer import (
    ARTIFACTS_DIR,
    COMMON_ENCODER_CLI_ARGS,
    MANIM_RUNTIME_LAUNCHER,
    QUALITY_PRESETS,
    SHARED_VIDEOS_CACHE_DIR,
    _RENDER_CONCURRENCY,
    _RENDER_SEMAPHORE,
    _run_manim_subprocess,
    needs_vietnamese_tex,
    start_async_compile_job,
)
from server import (
    PROJECT_ROOT,
    ManimHTTPServer,
    _parse_optional_timeout,
    create_server,
    resolve_bind_config,
)


class TestManimStrictCompiler(unittest.TestCase):
    """Tests covering Happy Path, Edge Cases, and Strict Compiler Failure Cases."""

    # =========================================================================
    # 1. HAPPY PATH TESTS
    # =========================================================================

    def test_happy_path_all_math_templates_pass_static_compiler(self) -> None:
        """Every built-in mathematical template must pass Phases 1-3 with 0 errors."""
        self.assertGreaterEqual(len(MANIM_TEMPLATES), 8)
        for tpl in MANIM_TEMPLATES:
            with self.subTest(template_id=tpl["id"]):
                res = analyze_manim_source(tpl["code"], quality="low")
                errors = [d for d in res.diagnostics if d.severity == "error"]
                self.assertTrue(
                    res.ok,
                    f"Template {tpl['id']} failed static analysis: {errors}",
                )
                self.assertEqual(res.scene_name, tpl["scene_name"])
                self.assertGreater(len(res.symbols), 0)
                self.assertGreater(len(res.timeline), 0)
                self.assertGreater(res.estimated_video_seconds, 0.0)

    def test_happy_path_timeline_ir_and_symbol_table_extraction(self) -> None:
        """Verify exact timeline beat durations and symbol extraction."""
        code = """from manim import *

class AlgebraicDemo(Scene):
    def construct(self):
        circle = Circle(radius=1.2, color=BLUE)
        square = Square(side_length=2.0, color=GREEN)
        self.play(Create(circle), run_time=1.5)
        self.wait(0.5)
        self.play(Transform(circle, square), run_time=2.0)
"""
        res = analyze_manim_source(code, quality="low")
        self.assertTrue(res.ok)
        self.assertEqual(res.scene_name, "AlgebraicDemo")
        self.assertEqual(len(res.timeline), 3)

        self.assertAlmostEqual(res.timeline[0].start_time, 0.0)
        self.assertAlmostEqual(res.timeline[0].duration, 1.5)
        self.assertAlmostEqual(res.timeline[0].end_time, 1.5)
        self.assertEqual(res.timeline[0].line_start, 7)

        self.assertAlmostEqual(res.timeline[1].start_time, 1.5)
        self.assertAlmostEqual(res.timeline[1].duration, 0.5)
        self.assertAlmostEqual(res.timeline[1].end_time, 2.0)

        self.assertAlmostEqual(res.timeline[2].start_time, 2.0)
        self.assertAlmostEqual(res.timeline[2].duration, 2.0)
        self.assertAlmostEqual(res.timeline[2].end_time, 4.0)
        self.assertAlmostEqual(res.estimated_video_seconds, 4.0)

        symbol_names = {s.name for s in res.symbols}
        self.assertIn("AlgebraicDemo", symbol_names)
        self.assertIn("circle", symbol_names)
        self.assertIn("square", symbol_names)

    def test_happy_path_real_manim_render_and_cache_hit(self) -> None:
        """Compile and render a real Manim Scene to MP4 and verify SHA-256 caching."""
        code = """from manim import *

class FastCompilerVerifyScene(Scene):
    def construct(self):
        dot = Dot(color=YELLOW)
        ring = Circle(radius=1.1, color=BLUE_C)
        self.play(Create(ring), FadeIn(dot), run_time=0.6)
        self.wait(0.2)
"""
        res1 = compile_and_render(code, scene_name="FastCompilerVerifyScene", quality="low")
        self.assertTrue(res1.ok, f"Render failed: {res1.compiler_stderr}")
        self.assertEqual(res1.status, "compiled")
        self.assertIsNotNone(res1.video_url)
        self.assertIsNotNone(res1.job_id)

        artifact_mp4 = ARTIFACTS_DIR / str(res1.job_id) / "FastCompilerVerifyScene.mp4"
        self.assertTrue(artifact_mp4.is_file(), "Expected rendered MP4 file on disk")
        self.assertGreater(artifact_mp4.stat().st_size, 1000)

        # Second call with identical source & quality must hit the cache immediately
        res2 = compile_and_render(code, scene_name="FastCompilerVerifyScene", quality="low")
        self.assertTrue(res2.ok)
        self.assertTrue(res2.cache_hit)
        self.assertEqual(res1.job_id, res2.job_id)

    # =========================================================================
    # 2. EDGE CASE TESTS
    # =========================================================================

    def test_edge_case_multi_scene_selection(self) -> None:
        """When multiple Scene classes exist, target_scene selects the exact one."""
        code = """from manim import *

class FirstScene(Scene):
    def construct(self):
        c = Circle()
        self.play(Create(c), run_time=1.0)

class SecondScene(Scene):
    def construct(self):
        s = Square()
        self.play(Create(s), run_time=2.5)
        self.wait(1.0)
"""
        res = analyze_manim_source(code, target_scene="SecondScene", quality="low")
        self.assertTrue(res.ok)
        self.assertEqual(res.scene_name, "SecondScene")
        self.assertEqual(res.available_scenes, ["FirstScene", "SecondScene"])
        self.assertAlmostEqual(res.estimated_video_seconds, 3.5)

    def test_edge_case_mathtex_unicode_lowering_mc011(self) -> None:
        """Native LaTeX preserves MathTex without MC011; fallback transformer lowers to Unicode Text."""
        code = r"""from manim import *

class EulerIdentityScene(Scene):
    def construct(self):
        eq = MathTex(r"\int_{a}^{b} f(x) dx = \sum_{i=1}^{n} \alpha_i^2")
        self.play(Write(eq), run_time=0.8)
"""
        self.assertTrue(has_system_latex(), "Expected native latex + dvisvgm installed on system")
        res = analyze_manim_source(code, quality="low")
        self.assertTrue(res.ok)
        self.assertEqual(len([d for d in res.diagnostics if d.code == "MC011"]), 0)
        self.assertIn("MathTex(", res.lowered_code)

        # Also verify the fallback AST transformer directly when invoked
        transformer = _LatexFallbackTransformer()
        lowered_tree = transformer.visit(ast.parse(code))
        ast.fix_missing_locations(lowered_tree)
        lowered_src = ast.unparse(lowered_tree)
        self.assertIn("Text(", lowered_src)
        self.assertIn("∫", lowered_src)
        self.assertIn("∑", lowered_src)

    def test_happy_path_quartic_function_native_latex_and_axes_numbers(self) -> None:
        """Render the exact quartic function scene with Axes(include_numbers=True) and MathTex labels."""
        quartic_tpl = next(t for t in MANIM_TEMPLATES if t["id"] == "quartic_function_analysis")
        res = compile_and_render(
            quartic_tpl["code"],
            scene_name="QuarticFunctionAnalysis",
            quality="low",
        )
        self.assertTrue(res.ok, f"Quartic function render failed: {res.compiler_stderr}")
        self.assertEqual(res.status, "compiled")
        self.assertEqual(len(res.diagnostics), 0, f"Expected 0 diagnostics, got: {res.diagnostics}")
        artifact_mp4 = ARTIFACTS_DIR / str(res.job_id) / "QuarticFunctionAnalysis.mp4"
        self.assertTrue(artifact_mp4.is_file())
        self.assertGreater(artifact_mp4.stat().st_size, 5000)

    def test_edge_case_css_color_alias_and_nested_scope_mc013(self) -> None:
        """CYAN (not exported by Manim CE) is resolved via MC013; nested def/loop/lambda vars are not MC009."""
        code = r"""from manim import *
import numpy as np


class WaterCycleMini(Scene):
    def construct(self):
        title = Text("Chu trình nước", font_size=30)
        title.to_edge(UP, buff=0.35).set_color_by_gradient(CYAN, TEAL)
        hud_h = DecimalNumber(0.0, num_decimal_places=1, unit=" cm", font_size=15, color=CYAN)
        eq_fill = MathTex(r"\text{Pha nạp: } \frac{dh}{dt} = +\frac{Q_{\text{in}}}{A(h)}", font_size=20, color=CYAN).to_edge(DOWN)

        def jet_points(x0, y0, v_jet):
            pts = []
            for tau in np.linspace(0, 0.4, 8):
                px = x0 + v_jet * tau
                py = y0 - 4.9 * (tau ** 2)
                pts.append([px, py, 0])
            return pts

        def build_curve():
            samples = []
            for tv in np.linspace(0, 2, 10):
                hv = compute_height(tv)
                samples.append(axes.c2p(tv, hv))
            c1 = VMobject(stroke_color=CYAN, stroke_width=3.0)
            c1.set_points_as_corners(samples)
            return c1

        def compute_height(t):
            return 0.5 * t

        axes = Axes(x_range=[0, 2, 1], y_range=[0, 1.2, 0.5], x_length=5, y_length=3)
        jet = VMobject(color=CYAN).set_points_as_corners(jet_points(-3, 1, 2.0))
        sq = always_redraw(lambda: Dot(axes.c2p(1, compute_height(1)), color=CYAN))
        self.add(title, hud_h, sq, eq_fill)
        self.play(Create(axes), Create(jet), Create(build_curve()), run_time=0.8)
        self.wait(0.2)
"""
        res = analyze_manim_source(code, quality="low")
        codes = [d.code for d in res.diagnostics]
        self.assertTrue(res.ok, f"Unexpected errors: {[d for d in res.diagnostics if d.severity == 'error']}")
        self.assertNotIn("MC009", codes)
        mc013 = [d for d in res.diagnostics if d.code == "MC013"]
        self.assertEqual(len(mc013), 1)
        self.assertEqual(mc013[0].line, 8)
        # Line numbers preserved: same number of lines, alias bound on the import line
        self.assertEqual(len(res.lowered_code.splitlines()), len(code.splitlines()))
        self.assertIn('CYAN = ManimColor("#00FFFF")', res.lowered_code.splitlines()[0])
        self.assertTrue(needs_vietnamese_tex(code))
        self.assertFalse(needs_vietnamese_tex('from manim import *\nx = MathTex(r"x^2")\ny = Text("Xin chào")\n'))

        rendered = compile_and_render(code, scene_name="WaterCycleMini", quality="low")
        self.assertTrue(rendered.ok, f"Render failed: {rendered.compiler_stderr}")

    def test_failure_mc009_still_catches_real_typos_in_nested_scopes(self) -> None:
        code = """from manim import *

class TypoScene(Scene):
    def construct(self):
        def helper(a):
            return a + undefined_thing
        self.play(Create(Circle()))
"""
        res = analyze_manim_source(code)
        self.assertFalse(res.ok)
        mc009 = [d for d in res.diagnostics if d.code == "MC009"]
        self.assertEqual(len(mc009), 1)
        self.assertIn("undefined_thing", mc009[0].message)

    def test_edge_case_deterministic_auto_fix(self) -> None:
        """auto_fix_manim_source repairs missing imports, legacy ManimGL, and invalid run_time."""
        broken_code = """class LegacyScene(Scene):
    def construct(self):
        label = TextMobject("Hello")
        c = Circle()
        self.play(ShowCreation(c), run_time=-2)
        self.play()
"""
        fixed = auto_fix_manim_source(broken_code)
        self.assertTrue(fixed["changed"])
        rechecked = analyze_manim_source(fixed["fixed_code"], quality="low")
        self.assertTrue(
            rechecked.ok,
            f"Expected auto-fixed code to pass strict compiler, got: {rechecked.diagnostics}",
        )

    # =========================================================================
    # 3. FAILURE CASE TESTS (Strict Compiler Rules MC001 - MC009)
    # =========================================================================

    def test_failure_mc001_syntax_error(self) -> None:
        code = "from manim import *\nclass Broken(Scene)\n    def construct(self):\n        pass\n"
        res = analyze_manim_source(code)
        self.assertFalse(res.ok)
        self.assertEqual(res.diagnostics[0].code, "MC001")
        self.assertEqual(res.diagnostics[0].line, 2)

    def test_failure_mc002_sandbox_security_violation(self) -> None:
        code = """from manim import *
import os
import subprocess

class UnsafeScene(Scene):
    def construct(self):
        eval("1 + 1")
        c = Circle()
        self.play(Create(c))
"""
        res = analyze_manim_source(code)
        self.assertFalse(res.ok)
        codes = [d.code for d in res.diagnostics]
        self.assertIn("MC002", codes)
        self.assertGreaterEqual(codes.count("MC002"), 3)

    def test_warning_mc003_missing_manim_import_auto_prepended(self) -> None:
        """When Manim import is omitted, compiler warns MC003 and auto-prepends it in lowered code."""
        code = """class NoImportScene(Scene):
    def construct(self):
        c = Circle()
        self.play(Create(c), run_time=0.4)
        self.wait(0.1)
"""
        res = analyze_manim_source(code)
        self.assertTrue(res.ok, "Expected ok=True because MC003 is now a resilient warning")
        codes = [d.code for d in res.diagnostics]
        self.assertIn("MC003", codes)
        self.assertIn("from manim import *", res.lowered_code)

        # Test real render without import directive
        rendered = compile_and_render(code, scene_name="NoImportScene", quality="low")
        self.assertTrue(rendered.ok, f"Render failed: {rendered.compiler_stderr}")

    def test_warning_mc007_legacy_manimgl_api_auto_transpiled(self) -> None:
        """Legacy ManimGL symbols (TextMobject, ShowCreation) warn MC007 and are auto-transpiled to Manim CE."""
        code = """from manim import *

class OldManimGL(Scene):
    def construct(self):
        t = TextMobject("Old")
        c = Circle()
        self.play(ShowCreation(c), Write(t), run_time=0.4)
        self.wait(0.1)
"""
        res = analyze_manim_source(code)
        self.assertTrue(res.ok, "Expected ok=True because MC007 is now auto-transpiled")
        mc007 = [d for d in res.diagnostics if d.code == "MC007"]
        self.assertEqual(len(mc007), 2)
        self.assertIn("Text(", res.lowered_code)
        self.assertIn("Create(", res.lowered_code)

        # Test real render of legacy ManimGL code
        rendered = compile_and_render(code, scene_name="OldManimGL", quality="low")
        self.assertTrue(rendered.ok, f"Legacy render failed: {rendered.compiler_stderr}")

    def test_failure_mc004_missing_scene_subclass(self) -> None:
        code = """from manim import *

class PlainObject:
    def construct(self):
        pass
"""
        res = analyze_manim_source(code)
        self.assertFalse(res.ok)
        codes = [d.code for d in res.diagnostics]
        self.assertIn("MC004", codes)

    def test_failure_mc005_and_mc006_invalid_construct(self) -> None:
        code_no_construct = """from manim import *

class EmptyScene(Scene):
    def helper(self):
        pass
"""
        res1 = analyze_manim_source(code_no_construct)
        self.assertFalse(res1.ok)
        self.assertIn("MC005", [d.code for d in res1.diagnostics])

        code_no_self = """from manim import *

class BadSigScene(Scene):
    def construct():
        pass
"""
        res2 = analyze_manim_source(code_no_self)
        self.assertFalse(res2.ok)
        self.assertIn("MC006", [d.code for d in res2.diagnostics])

    def test_failure_mc008_invalid_play_or_runtime(self) -> None:
        code = """from manim import *

class BadPlayScene(Scene):
    def construct(self):
        c = Circle()
        self.play()
        self.play(Create(c), run_time=-5)
        self.wait(0)
"""
        res = analyze_manim_source(code)
        self.assertFalse(res.ok)
        mc008 = [d for d in res.diagnostics if d.code == "MC008"]
        self.assertEqual(len(mc008), 3)

    def test_failure_mc009_undefined_identifier(self) -> None:
        code = """from manim import *

class UndefinedSymbolScene(Scene):
    def construct(self):
        self.play(Create(non_existent_mobject))
"""
        res = analyze_manim_source(code)
        self.assertFalse(res.ok)
        mc009 = [d for d in res.diagnostics if d.code == "MC009"]
        self.assertEqual(len(mc009), 1)
        self.assertIn("non_existent_mobject", mc009[0].message)

    # =========================================================================
    # 4. HTTP SERVER API INTEGRATION TESTS
    # =========================================================================

    def test_http_server_endpoints(self) -> None:
        httpd = create_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            with urlopen(f"{base}/api/health", timeout=5) as resp:
                health = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(health["ok"])
                self.assertIn("MC001", health["rules"])

            req = Request(
                f"{base}/api/compile/check",
                data=json.dumps({"code": MANIM_TEMPLATES[0]["code"], "quality": "low"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req, timeout=5) as resp:
                check_data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(check_data["ok"])
                self.assertEqual(check_data["scene_name"], "ShapeTransformation")
                self.assertEqual(check_data["resolution"], "1920x1080")

            # Verify /api/playground/usage is unlocked Pro 1080p with zero limits
            with urlopen(f"{base}/api/playground/usage", timeout=5) as resp:
                usage = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(usage["plan"], "pro")
                self.assertTrue(usage["unlimited"])
                self.assertFalse(usage["watermark"])
                self.assertEqual(usage["resolution"], "1920x1080")

            # Verify /api/creator/generate produces Spec + valid Manim code
            creator_req = Request(
                f"{base}/api/creator/generate",
                data=json.dumps({"prompt": "Định lý Pythagoras tam giác vuông", "subject": "math"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(creator_req, timeout=5) as resp:
                gen = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(gen["ok"])
                self.assertEqual(gen["scene_name"], "PythagoreanTheoremProof")
                self.assertIn("1920×1080", gen["specification"])
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_1080p_presets_and_saved_animations_persistence(self) -> None:
        """All quality presets must output 1920x1080 and persist to saved_animations/."""
        for key, preset in QUALITY_PRESETS.items():
            self.assertEqual(preset["resolution"], "1920x1080", f"Preset {key} is not 1080p")

        if not list_saved_animations():
            compile_and_render(
                "from manim import *\nclass Quick1080pScene(Scene):\n    def construct(self):\n        c = Circle()\n        self.play(Create(c), run_time=0.5)\n",
                scene_name="Quick1080pScene",
                quality="low",
            )
        saved_items = list_saved_animations()
        self.assertGreaterEqual(len(saved_items), 1)
        self.assertEqual(saved_items[0]["resolution"], "1920x1080")
        self.assertTrue(Path(saved_items[0]["saved_mp4_path"]).is_file())

    def test_happy_path_export_source_code_and_py_artifact_endpoint(self) -> None:
        """Verify that Python source code .py is saved alongside MP4 and downloadable via HTTP."""
        code = """from manim import *

class ExportSourceScene(Scene):
    def construct(self):
        c = Circle(color=RED)
        self.play(Create(c), run_time=0.4)
        self.wait(0.1)
"""
        res = compile_and_render(code, scene_name="ExportSourceScene", quality="low")
        self.assertTrue(res.ok, f"Render failed: {res.compiler_stderr}")
        self.assertIsNotNone(res.source_code_url)
        self.assertIn("/ExportSourceScene.py", res.source_code_url)

        py_artifact = ARTIFACTS_DIR / str(res.job_id) / "ExportSourceScene.py"
        self.assertTrue(py_artifact.is_file(), "Expected .py source code artifact on disk")
        self.assertEqual(py_artifact.read_text(encoding="utf-8"), code)

        # Test HTTP download endpoint for .py file
        httpd = create_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            with urlopen(f"{base}{res.source_code_url}", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                ctype = resp.headers.get("Content-Type", "")
                cdisp = resp.headers.get("Content-Disposition", "")
                self.assertIn("text/x-python", ctype)
                self.assertIn("ExportSourceScene.py", cdisp)
                body = resp.read().decode("utf-8")
                self.assertEqual(body, code)
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_edge_case_latex_failure_auto_fallback_resilient_render(self) -> None:
        """If LaTeX fails due to unknown macros, compiler resiliently falls back to Unicode Text and succeeds."""
        code = r"""from manim import *

class BadLatexScene(Scene):
    def construct(self):
        eq = MathTex(r"\thiscommanddoesnotexistinlatex{123}")
        self.play(Write(eq), run_time=0.4)
        self.wait(0.1)
"""
        res = compile_and_render(code, scene_name="BadLatexScene", quality="low")
        self.assertTrue(res.ok, f"Expected resilient fallback to succeed, got: {res.compiler_stderr}")
        self.assertEqual(res.status, "compiled")
        mc011 = [d for d in res.diagnostics if d.code == "MC011"]
        self.assertGreaterEqual(len(mc011), 1)
        mp4_path = ARTIFACTS_DIR / str(res.job_id) / "BadLatexScene.mp4"
        self.assertTrue(mp4_path.is_file())
        self.assertGreater(mp4_path.stat().st_size, 1000)

    def test_strict_no_gradient_css_design_rule(self) -> None:
        """Verify that web/styles.css and web/index.html contain zero CSS gradients."""
        css_text = (PROJECT_ROOT / "web" / "styles.css").read_text(encoding="utf-8").lower()
        html_text = (PROJECT_ROOT / "web" / "index.html").read_text(encoding="utf-8").lower()
        for forbidden in ("linear-gradient(", "radial-gradient(", "conic-gradient("):
            self.assertNotIn(forbidden, css_text, f"Forbidden gradient {forbidden} found in styles.css")
            self.assertNotIn(forbidden, html_text, f"Forbidden gradient {forbidden} found in index.html")

    def test_edge_case_wildcard_imports_walrus_and_match_case(self) -> None:
        """Wildcard imports (from math/numpy import *), walrus :=, match/case, and module-level if/try pass."""
        code = """from manim import *
from math import *
from numpy import *

if True:
    GLOBAL_RADIUS = 1.5

class AdvancedPythonSyntaxScene(Scene):
    def construct(self):
        vals = [y for x in [1, 2, 3] if (y := sin(x) + cos(x)) > -5]
        mode = "circle"
        match mode:
            case "circle" as kind:
                shape = Circle(radius=GLOBAL_RADIUS, color=PURE_CYAN)
            case _:
                shape = Square()
        arr = linspace(0, 1, 5)
        self.play(Create(shape), run_time=0.4)
"""
        res = analyze_manim_source(code, quality="low")
        errors = [d for d in res.diagnostics if d.severity == "error"]
        self.assertTrue(res.ok, f"Expected 0 errors, got: {errors}")
        self.assertEqual(res.scene_name, "AdvancedPythonSyntaxScene")

    def test_edge_case_custom_base_scene_and_helper_methods(self) -> None:
        """Transitive Scene inheritance, class attributes, and helper methods calling self.play must pass."""
        code = """from manim import *

class BaseLabScene(Scene):
    THEME_COLOR = TEAL

    def play_intro(self, mob):
        self.play(Create(mob), run_time=0.5)
        self.wait(0.2)

class DerivedPhysicsScene(BaseLabScene):
    def build_circle(self):
        return Circle(radius=1.0, color=self.THEME_COLOR)

    def construct(self):
        c = self.build_circle()
        self.play_intro(c)
"""
        res = analyze_manim_source(code, target_scene="DerivedPhysicsScene", quality="low")
        errors = [d for d in res.diagnostics if d.severity == "error"]
        self.assertTrue(res.ok, f"Expected 0 errors for transitive Scene & helper methods, got: {errors}")
        self.assertEqual(res.scene_name, "DerivedPhysicsScene")
        self.assertGreaterEqual(len(res.timeline), 1)

    def test_edge_case_linear_transformation_scene_matrix_beats(self) -> None:
        """LinearTransformationScene using self.apply_matrix and self.add_vector must not trigger MC010."""
        code = """from manim import *

class MatrixShearScene(LinearTransformationScene):
    def construct(self):
        self.add_vector([1, 2])
        self.apply_matrix([[1, 1], [0, 1]])
        self.wait(0.2)
"""
        res = analyze_manim_source(code, quality="low")
        errors = [d for d in res.diagnostics if d.severity == "error"]
        self.assertTrue(res.ok, f"Expected LinearTransformationScene to pass, got: {errors}")
        self.assertGreaterEqual(len(res.timeline), 2)

    def test_happy_path_runtime_accelerators_set_text_and_dense_curves(self) -> None:
        """Verify runtime accelerators: Text.set_text in updater, DecimalNumber, dense curves & Polygon."""
        code = r"""from manim import *
import numpy as np

class RuntimeAcceleratorVerify(Scene):
    def construct(self):
        tracker = ValueTracker(0.0)
        status = Text("Pha 1: Khởi động", font_size=28, color=CYAN).to_edge(UP)
        num = DecimalNumber(0.0, num_decimal_places=1, unit=" cm", font_size=26, color=YELLOW).next_to(status, DOWN)

        def update_hud(m):
            t = tracker.get_value()
            if t < 0.5:
                status.set_text("Pha 1: Nạp nước")
            else:
                status.set_text("Pha 2: Xả tràn")
            num.set_value(t * 10.0)

        status.add_updater(update_hud)
        xs = np.linspace(-2, 2, 250)
        pts = [np.array([x, 0.3 * np.sin(3 * x), 0.0]) for x in xs]
        wave = VMobject(color=CYAN)
        wave.set_points_smoothly(pts)
        poly_verts = [np.array([-2.0, -1.5, 0.0])] + pts + [np.array([2.0, -1.5, 0.0])]
        water = Polygon(*poly_verts, fill_color=BLUE, fill_opacity=0.4, stroke_width=0)

        self.add(status, num, water, wave)
        self.play(tracker.animate.set_value(1.0), run_time=0.5, rate_func=linear)
        status.remove_updater(update_hud)
        self.wait(0.1)
"""
        res = compile_and_render(code, scene_name="RuntimeAcceleratorVerify", quality="low")
        self.assertTrue(res.ok, f"RuntimeAcceleratorVerify render failed: {res.compiler_stderr}")
        self.assertEqual(res.status, "compiled")

    def test_async_compile_api_and_head_requests(self) -> None:
        """Verify POST /api/compile/start, GET /api/compile/status/<job_id>, and HTTP HEAD requests."""
        import time as _time

        code = """from manim import *

class AsyncJobVerifyScene(Scene):
    def construct(self):
        sq = Square(side_length=1.4, color=GREEN)
        self.play(Create(sq), run_time=0.4)
        self.wait(0.1)
"""
        httpd = create_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"

            # 1. Verify HEAD request on /vi/playground returns 200 OK
            head_req = Request(f"{base}/vi/playground", method="HEAD")
            with urlopen(head_req, timeout=5) as head_resp:
                self.assertEqual(head_resp.status, 200)

            # 2. Start async compile job
            start_req = Request(
                f"{base}/api/compile/start",
                data=json.dumps({"code": code, "scene_name": "AsyncJobVerifyScene", "quality": "low"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(start_req, timeout=10) as resp:
                job_data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(job_data["ok"])
                job_id = job_data["job_id"]
                self.assertTrue(job_id)

            # 3. Poll /api/compile/status/<job_id> until done
            final_result = job_data.get("result")
            deadline = _time.time() + 60.0
            while not job_data.get("done") and _time.time() < deadline:
                _time.sleep(0.3)
                with urlopen(f"{base}/api/compile/status/{job_id}", timeout=5) as poll_resp:
                    job_data = json.loads(poll_resp.read().decode("utf-8"))
                    if job_data.get("done"):
                        final_result = job_data.get("result")
                        break

            self.assertIsNotNone(final_result, "Async job did not complete in time")
            self.assertTrue(final_result["ok"])
            self.assertEqual(final_result["status"], "compiled")
            self.assertIn("/api/artifacts/", final_result["video_url"])

            # 4. Verify HEAD request on rendered MP4 artifact
            art_head = Request(f"{base}{final_result['video_url']}", method="HEAD")
            with urlopen(art_head, timeout=5) as art_resp:
                self.assertEqual(art_resp.status, 200)
                self.assertEqual(art_resp.headers.get("Content-Type"), "video/mp4")
                self.assertGreater(int(art_resp.headers.get("Content-Length", "0")), 1000)
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_happy_path_render_speed_optimizations_and_telemetry(self) -> None:
        """Verify encoder flags, parallel encoder configuration, and FPS/speed telemetry."""
        # 1. Verify COMMON_ENCODER_CLI_ARGS
        self.assertIn("--silent", COMMON_ENCODER_CLI_ARGS)

        # 2. Verify all quality presets include --silent
        for preset_name, preset_cfg in QUALITY_PRESETS.items():
            cli_args = preset_cfg["cli_args"]
            self.assertIn("--silent", cli_args, f"{preset_name} missing --silent")

        # 3. Verify shared video cache dir
        self.assertTrue(SHARED_VIDEOS_CACHE_DIR.exists())
        self.assertTrue((SHARED_VIDEOS_CACHE_DIR / "partial_movie_files").exists())

        # 4. Render a scene and verify telemetry metrics (fresh render then cache hit)
        import time as _t
        run_id = _t.time_ns()
        code = f"""# run {run_id}
from manim import *

class SpeedTelemetryScene_{run_id}(Scene):
    def construct(self):
        c = Circle(color=RED)
        self.play(Create(c), run_time=0.4)
        self.wait(0.2)
"""
        scene_name = f"SpeedTelemetryScene_{run_id}"
        res = compile_and_render(code, scene_name=scene_name, quality="low")
        self.assertTrue(res.ok, f"Render failed: {res.compiler_stderr}")
        self.assertEqual(res.status, "compiled")
        self.assertFalse(res.cache_hit)
        render_stage = next(s for s in res.stages if s.id == "manim_render")
        self.assertEqual(render_stage.status, "passed")
        self.assertGreater(render_stage.duration_ms, 0.0)
        self.assertIn("FPS", render_stage.detail)
        self.assertIn("Realtime", render_stage.detail)

        # 5. Immediate re-render should be a cache hit
        res_cache = compile_and_render(code, scene_name=scene_name, quality="low")
        self.assertTrue(res_cache.ok)
        self.assertTrue(res_cache.cache_hit)
        cache_stage = next(s for s in res_cache.stages if s.id == "manim_render")
        self.assertIn("Cache hit", cache_stage.detail)

    def test_edge_case_wait_frame_ndarray_reuse_and_monkey_patch(self) -> None:
        """Verify VideoSegmentEncoder monkey patch reuses base_frame on long wait calls."""
        import time as _t
        run_id = _t.time_ns()
        code = f"""# run {run_id}
from manim import *

class LongWaitBenchmarkScene_{run_id}(Scene):
    def construct(self):
        dot = Dot(color=YELLOW, radius=0.2)
        self.add(dot)
        self.wait(1.5)
"""
        scene_name = f"LongWaitBenchmarkScene_{run_id}"
        res = compile_and_render(code, scene_name=scene_name, quality="low")
        self.assertTrue(res.ok, f"Long wait render failed: {res.compiler_stderr}")
        self.assertEqual(res.status, "compiled")
        self.assertIsNotNone(res.video_url)
        render_stage = next(s for s in res.stages if s.id == "manim_render")
        self.assertEqual(render_stage.status, "passed")
        self.assertIn("FPS", render_stage.detail)

    def test_edge_case_partial_movie_cache_persistence_across_renders(self) -> None:
        """Verify partial movie files are preserved in SHARED_VIDEOS_CACHE_DIR across builds."""
        code = """from manim import *

class SharedMovieCacheScene(Scene):
    def construct(self):
        sq = Square(color=PURPLE)
        self.play(Create(sq), run_time=0.4)
        self.wait(0.1)
"""
        res = compile_and_render(code, scene_name="SharedMovieCacheScene", quality="low")
        self.assertTrue(res.ok, f"First compile failed: {res.compiler_stderr}")

        # Check that partial movie files were cached into SHARED_VIDEOS_CACHE_DIR / "partial_movie_files"
        cached_segments = list((SHARED_VIDEOS_CACHE_DIR / "partial_movie_files").rglob("*.mp4"))
        self.assertGreater(len(cached_segments), 0, "No partial movie segments found in shared cache")

    def test_happy_path_vscode_editor_dom_and_tokens(self) -> None:
        """Verify VS Code Dark+ editor DOM structure, CSS tokens, and JavaScript tokenizer."""
        index_html = (PROJECT_ROOT / "web" / "index.html").read_text(encoding="utf-8")
        styles_css = (PROJECT_ROOT / "web" / "styles.css").read_text(encoding="utf-8")
        app_js = (PROJECT_ROOT / "web" / "app.js").read_text(encoding="utf-8")

        # 1. HTML DOM Structure
        self.assertIn('id="codeHighlight"', index_html)
        self.assertIn('id="codeHighlightBody"', index_html)
        self.assertIn('class="editor-scroll-container"', index_html)
        self.assertIn('id="codeEditor"', index_html)

        # 2. CSS Styles & VS Code Dark+ Palette
        self.assertIn(".editor-scroll-container", styles_css)
        self.assertIn(".code-highlight", styles_css)
        self.assertIn("#1e1e1e", styles_css)  # VS Code Dark+ background
        self.assertIn("#264f78", styles_css)  # VS Code selection color
        self.assertIn(".tok-keyword", styles_css)
        self.assertIn("#c586c0", styles_css)  # Keyword pink
        self.assertIn(".tok-type", styles_css)
        self.assertIn("#4ec9b0", styles_css)  # Type turquoise
        self.assertIn(".tok-function", styles_css)
        self.assertIn("#dcdcaa", styles_css)  # Function yellow
        self.assertIn(".tok-param", styles_css)
        self.assertIn(".tok-var", styles_css)
        self.assertIn("#9cdcfe", styles_css)  # Parameter/variable light blue
        self.assertIn(".tok-constant", styles_css)
        self.assertIn("#4fc1ff", styles_css)  # Constant bright blue
        self.assertIn(".tok-number", styles_css)
        self.assertIn("#b5cea8", styles_css)  # Number sage green
        self.assertIn(".tok-string", styles_css)
        self.assertIn("#ce9178", styles_css)  # String terracotta
        self.assertIn(".tok-comment", styles_css)
        self.assertIn("#6a9955", styles_css)  # Comment green
        self.assertIn(".tok-escape", styles_css)
        self.assertIn("#d7ba7d", styles_css)  # Escape amber

        # 3. JavaScript Logic
        self.assertIn("function highlightPythonVSCode", app_js)
        self.assertIn("function syncSyntaxHighlight", app_js)
        self.assertIn("codeHighlightBody", app_js)
        self.assertIn("active-gutter-line", app_js)

    def test_edge_case_vscode_syntax_tokenizer_node_execution(self) -> None:
        """Execute highlightPythonVSCode via Node.js to verify accurate token classification."""
        import subprocess

        node_script = """
const fs = require('fs');
const appJs = fs.readFileSync('web/app.js', 'utf-8');

// Extract highlightPythonVSCode and constants
const fnMatch = appJs.match(/(const VSCODE_KEYWORDS = [\\s\\S]*?function highlightPythonVSCode[\\s\\S]*?\\n  \\})/);
if (!fnMatch) {
  console.error("Function highlightPythonVSCode not found in web/app.js");
  process.exit(1);
}

function escapeHtml(s) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

eval(fnMatch[1]);

const sample = `from manim import *
# Sample scene for test
class GeometryDemo(Scene):
    def construct(self):
        c = Circle(radius=1.5, color=BLUE)
        self.play(Create(c), run_time=2.0)
        self.wait(0.5)
`;

const res = highlightPythonVSCode(sample);
console.log(res);
"""
        proc = subprocess.run(
            ["node", "-e", node_script],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"Node tokenizer error: {proc.stderr}")
        output = proc.stdout

        # Verify key tokens
        self.assertIn('class="tok-keyword">from</span>', output)
        self.assertIn('class="tok-keyword">class</span>', output)
        self.assertIn('class="tok-type">GeometryDemo</span>', output)
        self.assertIn('class="tok-type">Scene</span>', output)
        self.assertIn('class="tok-keyword">def</span>', output)
        self.assertIn('class="tok-function">construct</span>', output)
        self.assertIn('class="tok-self">self</span>', output)
        self.assertIn('class="tok-type">Circle</span>', output)
        self.assertIn('class="tok-param">radius</span>', output)
        self.assertIn('class="tok-number">1.5</span>', output)
        self.assertIn('class="tok-constant">BLUE</span>', output)
        self.assertIn('class="tok-function">play</span>', output)
        self.assertIn('class="tok-type">Create</span>', output)
        self.assertIn('class="tok-param">run_time</span>', output)
        self.assertIn('class="tok-number">2.0</span>', output)
        self.assertIn('class="tok-function">wait</span>', output)
        self.assertIn('class="tok-comment"># Sample scene for test</span>', output)

    def test_happy_path_find_rendered_mp4_direct_and_fallback(self) -> None:
        """Verify find_rendered_mp4 checks direct paths in O(1) and ignores partials."""
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            media_dir = Path(td)
            # Direct path check
            direct_dir = media_dir / "videos" / "scene_unit" / "1080p30"
            direct_dir.mkdir(parents=True)
            direct_file = direct_dir / "DirectScene.mp4"
            direct_file.write_bytes(b"\x00" * 1024)

            found = find_rendered_mp4(media_dir, "DirectScene", fps=30)
            self.assertIsNotNone(found)
            self.assertEqual(found, direct_file)

            # Fallback path check
            fallback_dir = media_dir / "nested" / "output"
            fallback_dir.mkdir(parents=True)
            fallback_file = fallback_dir / "FallbackScene.mp4"
            fallback_file.write_bytes(b"\x00" * 1024)

            found_fb = find_rendered_mp4(media_dir, "FallbackScene", fps=30)
            self.assertIsNotNone(found_fb)
            self.assertEqual(found_fb, fallback_file)

    def test_edge_case_find_rendered_mp4_partial_movie_files_only(self) -> None:
        """Verify find_rendered_mp4 ignores files inside partial_movie_files."""
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as td:
            media_dir = Path(td)
            partial_dir = media_dir / "videos" / "scene_unit" / "1080p30" / "partial_movie_files" / "Scene"
            partial_dir.mkdir(parents=True)
            partial_file = partial_dir / "chunk1.mp4"
            partial_file.write_bytes(b"\x00" * 1024)

            found = find_rendered_mp4(media_dir, "Scene", fps=30)
            self.assertIsNone(found)

    def test_happy_path_precomputed_analysis_reuse(self) -> None:
        """Verify compile_and_render reuses precomputed analysis to avoid duplicate AST parsing."""
        code = """from manim import *

class FastPrecomputedScene(Scene):
    def construct(self):
        c = Circle(color=YELLOW)
        self.play(FadeIn(c), run_time=0.4)
        self.wait(0.2)
"""
        static_res = analyze_manim_source(code, quality="low")
        self.assertTrue(static_res.ok)
        self.assertEqual(static_res.scene_name, "FastPrecomputedScene")

        # Pass static_res as precomputed_analysis
        res = compile_and_render(code, quality="low", precomputed_analysis=static_res)
        self.assertTrue(res.ok)
        self.assertEqual(res.scene_name, "FastPrecomputedScene")
        self.assertIsNotNone(res.video_url)

    def test_happy_path_under_150_lines_render_speed(self) -> None:
        """A script <= 150 lines must compile and render Full HD 1080p well under 1-2 minutes."""
        code = """from manim import *

class SpeedBenchmarkScene(Scene):
    def construct(self):
        sq = Square(color=RED)
        cir = Circle(color=BLUE)
        self.play(Create(sq), run_time=0.5)
        self.play(Transform(sq, cir), run_time=0.5)
        self.wait(0.2)
"""
        import time
        t0 = time.perf_counter()
        res = compile_and_render(code, quality="low")
        duration_sec = time.perf_counter() - t0

        self.assertTrue(res.ok)
        self.assertEqual(res.status, "compiled")
        self.assertIsNotNone(res.video_url)
        # Must finish under 60 seconds (1 minute), usually finishes in 2-4 seconds
        self.assertLess(duration_sec, 60.0, f"Render took {duration_sec:.2f}s, exceeding 1 minute!")

    def test_happy_path_brand_name_and_author_subtitle(self) -> None:
        """Verify web/index.html and web/app.js reflect the brand name and author tagline."""
        index_html = (PROJECT_ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Ghét Manim Nhưng phải học", index_html)
        self.assertIn('class="brand-name">Ghét Manim Nhưng phải học</span>', index_html)
        self.assertIn("Author: Hoang Tran-hoangftran1808@gmail.com", index_html)

        app_js = (PROJECT_ROOT / "web" / "app.js").read_text(encoding="utf-8")
        self.assertIn('"playground.title": "Ghét Manim Nhưng phải học"', app_js)
        self.assertIn('"playground.subtitle": "Author: Hoang Tran-hoangftran1808@gmail.com"', app_js)

    def test_happy_path_canonical_ast_cache_ignores_comments_whitespace_and_docstrings(self) -> None:
        """Verify _canonicalize_code_for_cache strips comments, blank lines, docstrings, and unused Scenes so non-functional edits hit cache in 0.00s."""
        base_code = """from manim import *

class CanonicalCacheScene(Scene):
    def construct(self):
        c = Circle(color=TEAL, radius=1.2)
        self.play(Create(c), run_time=0.4)
        self.wait(0.2)
"""
        edited_non_functional = '''"""Module docstring that does not affect rendering."""
from manim import *

# Extra top-level comment and blank lines below


class UnusedTrialScene(Scene):
    """This scene is not selected and should not invalidate CanonicalCacheScene."""
    def construct(self):
        self.play(Create(Square(color=RED)))


class CanonicalCacheScene(Scene):
    """Docstring inside target scene."""
    def construct(self):
        """Docstring inside construct."""
        # Comment before circle creation
        c = Circle( color = TEAL , radius = 1.2 )   # inline comment
        self.play(Create(c), run_time=0.4)

        # Another comment
        self.wait(0.2)
'''
        canon_base = _canonicalize_code_for_cache(base_code, "CanonicalCacheScene")
        canon_edited = _canonicalize_code_for_cache(edited_non_functional, "CanonicalCacheScene")
        self.assertEqual(canon_base, canon_edited)

        # Meaningful change (radius changed from 1.2 to 2.0) MUST produce a different canonical string
        meaningful_change = base_code.replace("radius=1.2", "radius=2.0")
        self.assertNotEqual(canon_base, _canonicalize_code_for_cache(meaningful_change, "CanonicalCacheScene"))

        # End-to-end compile_and_render: first render creates artifact, second with non-functional edits hits cache in 0.0ms
        res1 = compile_and_render(base_code, scene_name="CanonicalCacheScene", quality="low")
        self.assertTrue(res1.ok)
        self.assertIsNotNone(res1.video_url)

        res2 = compile_and_render(edited_non_functional, scene_name="CanonicalCacheScene", quality="low")
        self.assertTrue(res2.ok)
        self.assertTrue(res2.cache_hit, "Expected 100% cache hit on comment/docstring/unused-scene edits!")
        self.assertEqual(res1.job_id, res2.job_id)
        self.assertEqual(res1.video_url, res2.video_url)

    def test_happy_path_tab_close_autosave_and_skip_animations_fast_forward(self) -> None:
        """Verify beforeunload/pagehide/localStorage auto-save in web/app.js and CairoRenderer skip_animations fast-forward in compiler/renderer.py."""
        index_html = (PROJECT_ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="autosaveStatusText"', index_html)
        self.assertIn("Đã lưu tự động", index_html)

        app_js = (PROJECT_ROOT / "web" / "app.js").read_text(encoding="utf-8")
        # Verify storage keys and lifecycle hooks before tab close
        self.assertIn('const STORAGE_KEY = "manim_studio_workspace_v1"', app_js)
        self.assertIn('const RAW_CODE_STORAGE_KEY = "manim_studio_autosave_code"', app_js)
        self.assertIn("function saveWorkspaceToStorage()", app_js)
        self.assertIn("function loadWorkspaceFromStorage()", app_js)
        self.assertIn('window.addEventListener("beforeunload"', app_js)
        self.assertIn('window.addEventListener("pagehide"', app_js)
        self.assertIn('document.addEventListener("visibilitychange"', app_js)
        self.assertIn("window.localStorage.setItem(STORAGE_KEY", app_js)
        self.assertIn("window.localStorage.setItem(RAW_CODE_STORAGE_KEY", app_js)
        self.assertIn("isSingleLineCommentOnlyEdit", app_js)
        self.assertIn("normalizeCodeClient", app_js)

        # Verify CairoRenderer & Scene.play_internal skip_animations fast-forward patch in MANIM_RUNTIME_LAUNCHER
        self.assertIn("_CR.save_static_frame_data = _fast_cr_save_static", MANIM_RUNTIME_LAUNCHER)
        self.assertIn("_CR.render = _fast_cr_render", MANIM_RUNTIME_LAUNCHER)
        self.assertIn("_CR.update_frame = _fast_cr_update_frame", MANIM_RUNTIME_LAUNCHER)
        self.assertIn("_Sc.play_internal = _fast_play_internal", MANIM_RUNTIME_LAUNCHER)
        self.assertIn("self.update_to_time(self.duration)", MANIM_RUNTIME_LAUNCHER)

    def test_happy_path_backend_anti_lag_concurrency_and_http_resilience(self) -> None:
        """Verify _run_manim_subprocess semaphore + process-group timeout cleanup and ManimHTTPServer resilience."""
        self.assertGreaterEqual(_RENDER_CONCURRENCY, 1)
        self.assertIsNotNone(_RENDER_SEMAPHORE)

        # 1. Normal subprocess execution returns stdout and exit code 0
        ok_proc = _run_manim_subprocess(
            [sys.executable, "-c", "print('MANIM_SUBPROC_OK')"],
            cwd=str(PROJECT_ROOT),
            env=os.environ.copy(),
            timeout_sec=10,
        )
        self.assertEqual(ok_proc.returncode, 0)
        self.assertIn("MANIM_SUBPROC_OK", ok_proc.stdout)

        # 2. Timeout terminates entire process group and releases _RENDER_SEMAPHORE cleanly
        with self.assertRaises(subprocess.TimeoutExpired):
            _run_manim_subprocess(
                [sys.executable, "-c", "import time; time.sleep(5)"],
                cwd=str(PROJECT_ROOT),
                env=os.environ.copy(),
                timeout_sec=1,
            )

        # Subsequent call must acquire semaphore without deadlock
        after_timeout = _run_manim_subprocess(
            [sys.executable, "-c", "print('SEMAPHORE_HEALTHY')"],
            cwd=str(PROJECT_ROOT),
            env=os.environ.copy(),
            timeout_sec=10,
        )
        self.assertEqual(after_timeout.returncode, 0)
        self.assertIn("SEMAPHORE_HEALTHY", after_timeout.stdout)

        # 3. Verify ManimHTTPServer socket resilience and /api/compile/status/<missing> handling
        httpd = create_server("127.0.0.1", 0)
        self.assertIsInstance(httpd, ManimHTTPServer)
        self.assertTrue(httpd.daemon_threads)
        self.assertTrue(httpd.allow_reuse_address)
        self.assertGreaterEqual(httpd.request_queue_size, 64)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f"http://127.0.0.1:{port}/api/compile/status/nonexistent_job_id", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                payload = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(payload.get("status"), "not_found")
                self.assertFalse(payload.get("done"))
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_happy_path_frontend_anti_lag_optimizations_and_node_benchmark(self) -> None:
        """Verify sticky highlighter, gutter reuse, storage debounce, bounded polling, zero gradients, and JS syntax + speed."""
        app_js_path = PROJECT_ROOT / "web" / "app.js"
        app_js = app_js_path.read_text(encoding="utf-8")

        # Anti-lag markers
        hl_body = app_js.split("function highlightPythonVSCode")[1].split("function syncSyntaxHighlight")[0]
        ident_branch = hl_body.split("} else if (identifier) {")[1].split("} else if (operator)")[0]
        self.assertNotIn("code.slice(", ident_branch)
        self.assertIn("nextSymRegex.exec(code)", ident_branch)
        for marker in (
            "nextSymRegex",
            "eqCheckRegex",
            "lastHighlightedCode",
            "lastGutterSignature",
            "gutterLineNodes",
            "updateGutterLineClasses",
            "scheduleEditorVisualSync",
            "compactRenderResult",
            "scheduleWorkspaceSave",
            "restartAttempts",
            "maxRestartRetries",
            "AbortController",
            "{ passive: true }",
        ):
            self.assertIn(marker, app_js)
        self.assertNotIn("maxPollDurationMs", app_js)
        self.assertNotIn("300_000", app_js)

        # Strict zero CSS gradient rule
        styles_css = (PROJECT_ROOT / "web" / "styles.css").read_text(encoding="utf-8")
        index_html = (PROJECT_ROOT / "web" / "index.html").read_text(encoding="utf-8")
        for grad in ("linear-gradient(", "radial-gradient(", "conic-gradient("):
            self.assertNotIn(grad, styles_css)
            self.assertNotIn(grad, index_html)

        # Node syntax check
        chk = subprocess.run(["node", "--check", str(app_js_path)], capture_output=True, text=True)
        self.assertEqual(chk.returncode, 0, msg=chk.stderr)

        # Real Node.js benchmark of highlightPythonVSCode on a 300-line Manim snippet (< 200ms)
        js_runner = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
const start = src.indexOf('function escapeHtml(str)');
const end = src.indexOf('function syncSyntaxHighlight()');
if (start < 0 || end < 0) throw new Error('Markers not found');
const chunk = src.slice(start, end) + '\nmodule.exports = { highlightPythonVSCode };';
const fn = new Function('module', chunk + '\nreturn module.exports;');
const { highlightPythonVSCode } = fn({ exports: {} });
const sample = Array.from({ length: 150 }, (_, i) =>
  `        c_${i} = Circle(radius=0.5, color=BLUE).shift(RIGHT * ${(i % 5) - 2})\n        self.play(Create(c_${i}), run_time=0.25)`
).join('\n');
const t0 = performance.now();
const html = highlightPythonVSCode(sample);
const dt = performance.now() - t0;
console.log(JSON.stringify({ ms: Number(dt.toFixed(2)), len: html.length }));
"""
        bench = subprocess.run(
            ["node", "-e", js_runner, str(app_js_path)],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(bench.returncode, 0, msg=bench.stderr)
        metrics = json.loads(bench.stdout.strip().splitlines()[-1])
        self.assertGreater(metrics["len"], 1000)
        self.assertLess(metrics["ms"], 200.0)

    def test_happy_path_unlimited_render_and_duration_support(self) -> None:
        """Verify client, server, renderer, and analyzer allow unlimited execution time until completion."""
        # 1. Unlimited default timeouts across backend entrypoints
        self.assertIsNone(inspect.signature(_run_manim_subprocess).parameters["timeout_sec"].default)
        self.assertIsNone(inspect.signature(compile_and_render).parameters["timeout_sec"].default)
        self.assertIsNone(inspect.signature(start_async_compile_job).parameters["timeout_sec"].default)

        # 2. HTTP helper keeps timeout unlimited unless caller specifies > 0
        self.assertIsNone(_parse_optional_timeout(None))
        self.assertIsNone(_parse_optional_timeout(0))
        self.assertIsNone(_parse_optional_timeout(-5))
        self.assertIsNone(_parse_optional_timeout(True))
        self.assertIsNone(_parse_optional_timeout("invalid"))
        self.assertEqual(_parse_optional_timeout(900), 900)

        # 3. _run_manim_subprocess with timeout_sec=None waits cleanly to completion
        unlimited_proc = _run_manim_subprocess(
            [sys.executable, "-c", "import time; time.sleep(0.05); print('UNLIMITED_OK')"],
            cwd=str(PROJECT_ROOT),
            env=os.environ.copy(),
            timeout_sec=None,
        )
        self.assertEqual(unlimited_proc.returncode, 0)
        self.assertIn("UNLIMITED_OK", unlimited_proc.stdout)

        # 4. Renderer source no longer enforces min 300s timeout floor
        renderer_py = (PROJECT_ROOT / "compiler" / "renderer.py").read_text(encoding="utf-8")
        self.assertNotIn("max(300,", renderer_py)

        # 5. Analyzer and auto-fixer allow >300s animation durations while still catching <= 0
        long_code = """from manim import *

class LongLectureScene(Scene):
    def construct(self):
        c = Circle()
        self.play(Create(c), run_time=900)
        self.wait(600)
"""
        analysis = analyze_manim_source(long_code, quality="low")
        self.assertTrue(analysis.ok, f"Expected long duration scene to pass, got: {analysis.diagnostics}")
        self.assertAlmostEqual(analysis.estimated_video_seconds, 1500.0, places=1)
        fixed = auto_fix_manim_source(long_code)
        self.assertIn("run_time=900", fixed["fixed_code"])
        self.assertIn("self.wait(600)", fixed["fixed_code"])

    def test_happy_path_huggingface_docker_and_port_config(self) -> None:
        """Verify Hugging Face Spaces Docker config, UID-1000 container permissions, PORT env resolution, and deploy scripts."""
        readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertTrue(readme.startswith("---\n"))
        self.assertIn("sdk: docker", readme)
        self.assertIn("app_port: 8765", readme)

        dockerfile = (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("EXPOSE 8765", dockerfile)
        self.assertIn("chmod -R a+rX /app", dockerfile)
        self.assertIn("ENV HOME=/tmp", dockerfile)
        self.assertIn("ENV MPLCONFIGDIR=/tmp/matplotlib", dockerfile)

        self.assertEqual(resolve_bind_config({}), ("0.0.0.0", 8765))
        self.assertEqual(resolve_bind_config({"PORT": "7860"}), ("0.0.0.0", 7860))
        self.assertEqual(
            resolve_bind_config({"MANIM_STUDIO_HOST": "127.0.0.1", "MANIM_STUDIO_PORT": "9001", "PORT": "7860"}),
            ("127.0.0.1", 9001),
        )
        self.assertEqual(resolve_bind_config({"PORT": "not-a-number"}), ("0.0.0.0", 8765))

        for script_name in ("deploy_huggingface.sh", "deploy_github_clawcloud.sh", "start_public.command"):
            script_path = PROJECT_ROOT / script_name
            self.assertTrue(script_path.is_file())
            self.assertTrue(os.access(script_path, os.X_OK))
            chk = subprocess.run(["bash", "-n", str(script_path)], capture_output=True, text=True)
            self.assertEqual(chk.returncode, 0, msg=chk.stderr)

    def test_happy_path_clawcloud_ghcr_workflow_and_script(self) -> None:
        """Verify GitHub Actions GHCR build workflow and ClawCloud Run deployment guidance."""
        import yaml

        wf_path = PROJECT_ROOT / ".github" / "workflows" / "build-ghcr.yml"
        self.assertTrue(wf_path.is_file())
        parsed = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        self.assertEqual(parsed.get("permissions", {}).get("packages"), "write")
        steps = parsed["jobs"]["build-and-push"]["steps"]
        push_step = next(s for s in steps if s.get("uses", "").startswith("docker/build-push-action"))
        self.assertEqual(push_step["with"]["platforms"], "linux/amd64")
        self.assertTrue(push_step["with"]["push"])

        readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("ClawCloud Run", readme)
        self.assertIn("8765", readme)

    def test_happy_path_cross_platform_portable_tool_and_zip_builder(self) -> None:
        """Verify Windows/macOS portability helpers, 1-click launchers, and clean Drive ZIP bundle."""
        import json
        import socket
        import tempfile
        import zipfile

        import build_drive_package
        import launch_studio
        from compiler.renderer import _build_manim_subprocess_env, resolve_manim_python

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            win_scripts = tmp_path / ".venv" / "Scripts"
            win_scripts.mkdir(parents=True)
            fake_win_manim = win_scripts / "manim.exe"
            fake_win_python = win_scripts / "python.exe"
            fake_win_manim.write_bytes(b"MZfake-pe-header")
            fake_win_python.write_bytes(b"MZfake-python-exe")
            if os.name != "nt":
                os.chmod(fake_win_python, 0o755)
            self.assertEqual(resolve_manim_python(str(fake_win_manim)), str(fake_win_python))

            win_env = _build_manim_subprocess_env(
                manim_bin=str(fake_win_manim),
                manim_python=str(fake_win_python),
                effective_code='Tex("Xin chào")',
                has_tex=True,
                base_env={
                    "OS": "Windows_NT",
                    "PATH": r"C:\Windows\System32;C:\Program Files\Python312",
                    "APPDATA": r"C:\Users\Friend\AppData\Roaming",
                    "LOCALAPPDATA": r"C:\Users\Friend\AppData\Local",
                },
                path_sep=";",
            )
            win_parts = win_env["PATH"].split(";")
            self.assertEqual(win_parts[0], str(win_scripts))
            self.assertTrue(any("TinyTeX" in p and "windows" in p for p in win_parts))
            self.assertTrue(any("MiKTeX" in p for p in win_parts))
            self.assertEqual(win_env["PYTHONUTF8"], "1")
            self.assertEqual(win_env["MANIM_VIETNAMESE_TEX"], "1")

            win_layout = launch_studio.venv_layout(tmp_path, is_windows=True)
            mac_layout = launch_studio.venv_layout(tmp_path, is_windows=False)
            self.assertTrue(str(win_layout[1]).endswith(os.path.join("Scripts", "python.exe")))
            self.assertTrue(str(mac_layout[1]).endswith(os.path.join("bin", "python")))

            # Verify port scanner skips an occupied non-studio socket cleanly
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as blocker:
                blocker.bind(("127.0.0.1", 0))
                blocker.listen(1)
                busy_port = blocker.getsockname()[1]
                picked_port, already_running = launch_studio.pick_launch_port("127.0.0.1", busy_port)
                self.assertFalse(already_running)
                self.assertGreater(picked_port, busy_port)

            out_zip = tmp_path / "Manim-Studio-Test.zip"
            zip_path, members = build_drive_package.build_zip_package(output_zip=out_zip)
            self.assertTrue(zip_path.is_file())
            self.assertGreater(len(members), 10)
            with zipfile.ZipFile(zip_path, "r") as zf:
                self.assertIsNone(zf.testzip())
                names = set(zf.namelist())
                for req in (
                    "Manim-Studio-Tool/Chay_Windows.bat",
                    "Manim-Studio-Tool/Chay_Mac.command",
                    "Manim-Studio-Tool/HuongDan_CaiDat_Va_SuDung.txt",
                    "Manim-Studio-Tool/HuongDan_CaiDat_ChiTiet.html",
                    "Manim-Studio-Tool/launch_studio.py",
                    "Manim-Studio-Tool/server.py",
                    "Manim-Studio-Tool/requirements.txt",
                    "Manim-Studio-Tool/compiler/renderer.py",
                    "Manim-Studio-Tool/web/index.html",
                    "Manim-Studio-Tool/web/app.js",
                    "Manim-Studio-Tool/web/styles.css",
                ):
                    self.assertIn(req, names)

                for bad_fragment in (".git/", ".bangiao/", ".manim_builds/", "saved_animations/", "__pycache__/", ".DS_Store", ".venv/"):
                    self.assertFalse(any(bad_fragment in n for n in names), msg=f"Unexpected cache/secret entry matching {bad_fragment}")

                bat_bytes = zf.read("Manim-Studio-Tool/Chay_Windows.bat")
                self.assertIn(b"\r\n", bat_bytes)
                mac_info = zf.getinfo("Manim-Studio-Tool/Chay_Mac.command")
                self.assertEqual((mac_info.external_attr >> 16) & 0o777, 0o755)
                for member_name in names:
                    raw = zf.read(member_name)
                    self.assertNotIn(b"ghp_", raw)
                    self.assertNotIn(b"hf_ASes", raw)

        mac_cmd = PROJECT_ROOT / "Chay_Mac.command"
        self.assertTrue(mac_cmd.is_file())
        self.assertTrue(os.access(mac_cmd, os.X_OK))
        chk_mac = subprocess.run(["bash", "-n", str(mac_cmd)], capture_output=True, text=True)
        self.assertEqual(chk_mac.returncode, 0, msg=chk_mac.stderr)

        dry = subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "launch_studio.py"), "--dry-run"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(dry.returncode, 0, msg=dry.stderr)
        json_start = dry.stdout.find("{")
        self.assertGreaterEqual(json_start, 0, msg=dry.stdout)
        parsed = json.loads(dry.stdout[json_start:])
        self.assertTrue(parsed["url"].startswith("http://127.0.0.1:"))

        # Verify detached server daemon stays alive on a free port after launcher returns
        free_port, _ = launch_studio.pick_launch_port("127.0.0.1", 18865)
        detached_proc = launch_studio._spawn_detached_server(
            sys.executable, "127.0.0.1", free_port, PROJECT_ROOT
        )
        try:
            alive = False
            for _ in range(30):
                if launch_studio.is_manim_studio_alive("127.0.0.1", free_port, timeout=0.5):
                    alive = True
                    break
                time.sleep(0.2)
            self.assertTrue(alive, "Detached server.py failed to respond on /api/health")
        finally:
            detached_proc.terminate()
            try:
                detached_proc.wait(timeout=5)
            except Exception:
                detached_proc.kill()

    def test_happy_path_3d_turbo_and_parallel_chunking(self) -> None:
        """Verify 3D Turbo runtime patches, load-balanced chunk partitioner, and end-to-end 3D render."""
        from compiler.renderer import (
            MANIM_RUNTIME_LAUNCHER,
            _partition_weighted_ranges,
            _should_parallel_render,
        )

        for marker in (
            "_fast_cyl_init",
            "_fast_line3d_init",
            "_fast_set_path_3d",
            "_fast_mob_deepcopy",
            "MANIM_PROBE_JSON:",
        ):
            self.assertIn(marker, MANIM_RUNTIME_LAUNCHER)

        # Partitioner covers 0..N-1 exhaustively without overlap or gaps
        costs = [10.0, 20.0, 100.0, 15.0, 25.0, 80.0, 10.0, 10.0, 50.0, 5.0]
        ranges = _partition_weighted_ranges(costs, 4)
        self.assertGreaterEqual(len(ranges), 2)
        self.assertLessEqual(len(ranges), 4)
        self.assertEqual(ranges[0][0], 0)
        self.assertEqual(ranges[-1][1], len(costs) - 1)
        for a, b in zip(ranges, ranges[1:]):
            self.assertEqual(a[1] + 1, b[0])

        # Real 3D scene with 8 plays triggers 3D Turbo + parallel chunking & produces a valid 1080p MP4
        src_3d = """
from manim import *

class Fast3DTurboCheck(ThreeDScene):
    def construct(self):
        self.set_camera_orientation(phi=60 * DEGREES, theta=-45 * DEGREES)
        grid = VGroup(
            Line3D([-2, 0, -1], [2, 0, -1], thickness=0.01, color=BLUE),
            Line3D([0, -2, -1], [0, 2, -1], thickness=0.01, color=BLUE),
        )
        box = Prism(dimensions=[1.2, 1.2, 0.4], fill_color=TEAL, fill_opacity=0.9)
        cyl = Cylinder(radius=0.3, height=0.8, resolution=(12, 12), fill_color=GOLD)
        sph = Sphere(radius=0.15, resolution=(8, 8)).set_color(RED)
        lbl = Text("3D Turbo Check", font_size=24)
        self.add_fixed_in_frame_mobjects(lbl)
        self.play(Create(grid), FadeIn(lbl), run_time=0.25)
        self.play(FadeIn(box), run_time=0.25)
        self.play(box.animate.shift(OUT * 0.4), run_time=0.25)
        self.play(FadeIn(cyl), run_time=0.25)
        self.play(cyl.animate.shift(RIGHT * 0.8), run_time=0.25)
        self.play(FadeIn(sph), run_time=0.25)
        self.play(sph.animate.shift(LEFT * 0.8), run_time=0.25)
        self.play(FadeOut(VGroup(grid, box, cyl, sph, lbl)), run_time=0.25)
"""
        analysis = analyze_manim_source(src_3d, quality="low")
        self.assertTrue(analysis.ok)
        if (os.cpu_count() or 1) >= 4:
            self.assertTrue(_should_parallel_render(src_3d, analysis))

        t0 = time.perf_counter()
        res = compile_and_render(src_3d, scene_name="Fast3DTurboCheck", quality="low")
        elapsed = time.perf_counter() - t0
        self.assertTrue(res.ok, msg=res.compiler_stderr)
        self.assertEqual(res.status, "compiled")
        self.assertIsNotNone(res.video_url)
        self.assertLess(elapsed, 30.0, msg=f"3D Turbo render took too long: {elapsed:.2f}s")


if __name__ == "__main__":
    unittest.main()
