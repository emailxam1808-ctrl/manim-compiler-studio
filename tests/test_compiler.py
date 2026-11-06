"""Comprehensive test suite for Manim Strict Compiler Studio (Agent 3: Tester)."""

from __future__ import annotations

import ast
import json
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

from compiler import (
    MANIM_TEMPLATES,
    SAVED_ANIMATIONS_DIR,
    analyze_manim_source,
    auto_fix_manim_source,
    compile_and_render,
    list_saved_animations,
)
from compiler.analyzer import _LatexFallbackTransformer, has_system_latex
from compiler.renderer import ARTIFACTS_DIR, QUALITY_PRESETS
from server import PROJECT_ROOT, create_server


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

    def test_failure_mc003_missing_manim_import(self) -> None:
        code = """class NoImportScene(Scene):
    def construct(self):
        c = Circle()
        self.play(Create(c))
"""
        res = analyze_manim_source(code)
        self.assertFalse(res.ok)
        codes = [d.code for d in res.diagnostics]
        self.assertIn("MC003", codes)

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

    def test_failure_mc007_legacy_manimgl_api(self) -> None:
        code = """from manim import *

class OldManimGL(Scene):
    def construct(self):
        t = TextMobject("Old")
        self.play(ShowCreation(t))
"""
        res = analyze_manim_source(code)
        self.assertFalse(res.ok)
        mc007 = [d for d in res.diagnostics if d.code == "MC007"]
        self.assertEqual(len(mc007), 2)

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

    def test_strict_no_gradient_css_design_rule(self) -> None:
        """Verify that web/styles.css and web/index.html contain zero CSS gradients."""
        css_text = (PROJECT_ROOT / "web" / "styles.css").read_text(encoding="utf-8").lower()
        html_text = (PROJECT_ROOT / "web" / "index.html").read_text(encoding="utf-8").lower()
        for forbidden in ("linear-gradient(", "radial-gradient(", "conic-gradient("):
            self.assertNotIn(forbidden, css_text, f"Forbidden gradient {forbidden} found in styles.css")
            self.assertNotIn(forbidden, html_text, f"Forbidden gradient {forbidden} found in index.html")


if __name__ == "__main__":
    unittest.main()
