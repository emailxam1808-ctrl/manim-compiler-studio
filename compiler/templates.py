"""Curated mathematical Manim Community templates inspired by AnimG & Manim Web."""

from __future__ import annotations

from typing import Any

MANIM_TEMPLATES: list[dict[str, Any]] = [
    {
        "id": "shape_transformation",
        "name": "Biến Đổi Hình Học (Shape Transformation)",
        "category": "Hình học cơ bản",
        "subject": "math",
        "audience": "students",
        "scene_name": "ShapeTransformation",
        "formula": "Circle ⟶ Square ⟶ Triangle",
        "description": "Mẫu gốc từ AnimG Playground: Khởi tạo đường tròn và biến đổi mượt mà sang hình vuông và tam giác đều.",
        "code": """from manim import *

class ShapeTransformation(Scene):
    def construct(self):
        colors = [BLUE, RED]
        circle = Circle(color=colors[0])
        square = Square(color=colors[1])
        triangle = Triangle(color=colors[1]).scale(1.5)

        self.play(Create(circle))
        self.play(Transform(circle, square), run_time=2)
        self.play(Transform(circle, triangle), run_time=2)
        self.wait()
""",
    },
    {
        "id": "quartic_function_analysis",
        "name": "Khảo Sát Hàm Trùng Phương y = x⁴ - 2x² - 1",
        "category": "Giải tích & Khảo sát hàm số",
        "subject": "calculus",
        "audience": "students",
        "scene_name": "QuarticFunctionAnalysis",
        "formula": "y = f(x) = x⁴ - 2x² - 1",
        "description": "Khảo sát và vẽ đồ thị hàm số trùng phương y = x⁴ - 2x² - 1 với hệ trục tọa độ có số đo (include_numbers=True), cực đại (0, -1) và hai điểm cực tiểu (-1, -2), (1, -2) render bằng LaTeX MathTex chuẩn.",
        "code": r"""# title: Khảo Sát Hàm Trùng Phương y = x⁴ - 2x² - 1
# description: Đồ thị hàm trùng phương với trục tọa độ đánh số LaTeX và các điểm cực trị.
from manim import *


class QuarticFunctionAnalysis(Scene):
    def construct(self):
        self.camera.background_color = "#08111A"

        axes = Axes(
            x_range=[-2.5, 2.5, 1],
            y_range=[-2.8, 3.2, 1],
            x_length=7.5,
            y_length=5.5,
            axis_config={"color": GREY_B, "include_numbers": True, "font_size": 22},
            tips=True,
        ).shift(DOWN * 0.25)

        axis_labels = axes.get_axis_labels(
            x_label=MathTex("x", font_size=28),
            y_label=MathTex("y", font_size=28),
        )

        equation = MathTex(
            r"y = f(x) = x^4 - 2x^2 - 1",
            font_size=34,
            color=YELLOW_B,
        ).to_edge(UP, buff=0.3)

        graph = axes.plot(
            lambda x: (x ** 4) - 2 * (x ** 2) - 1,
            x_range=[-1.85, 1.85],
            color=TEAL_B,
            stroke_width=4,
        )

        p_max = Dot(axes.c2p(0, -1), color=RED, radius=0.08)
        p_min1 = Dot(axes.c2p(-1, -2), color=GREEN, radius=0.08)
        p_min2 = Dot(axes.c2p(1, -2), color=GREEN, radius=0.08)

        label_max = MathTex(r"(0, -1)", font_size=22, color=RED).next_to(p_max, UR, buff=0.1)
        label_min1 = MathTex(r"(-1, -2)", font_size=22, color=GREEN).next_to(p_min1, DOWN, buff=0.15)
        label_min2 = MathTex(r"(1, -2)", font_size=22, color=GREEN).next_to(p_min2, DOWN, buff=0.15)

        dashed_min1 = DashedLine(axes.c2p(-1, 0), axes.c2p(-1, -2), color=GREY_C, stroke_width=2)
        dashed_min2 = DashedLine(axes.c2p(1, 0), axes.c2p(1, -2), color=GREY_C, stroke_width=2)

        self.play(Create(axes), Write(axis_labels), FadeIn(equation), run_time=1.4)
        self.play(Create(graph), run_time=2.0)
        self.play(
            Create(dashed_min1),
            Create(dashed_min2),
            FadeIn(p_max),
            FadeIn(p_min1),
            FadeIn(p_min2),
            Write(label_max),
            Write(label_min1),
            Write(label_min2),
            run_time=1.6,
        )
        self.wait(1.2)
""",
    },
    {
        "id": "fourier_square_wave",
        "name": "Chuỗi Fourier Sóng Vuông (Fourier Series)",
        "category": "Giải tích & Xử lý tín hiệu",
        "scene_name": "FourierSquareWave",
        "formula": "f(t) = (4/π) ∑ sin((2k-1)t)/(2k-1)",
        "description": "Tổng hợp các sóng hài bậc lẻ (n = 1, 3, 5, 7) để xấp xỉ hàm sóng vuông tuần hoàn.",
        "code": r"""# title: Fourier Series Square Wave
# description: Minh họa sự hội tụ của chuỗi Fourier bậc lẻ về dạng sóng vuông.
from manim import *
import numpy as np


class FourierSquareWave(Scene):
    def construct(self):
        self.camera.background_color = "#08111A"
        header = Text("Xấp Xỉ Chuỗi Fourier: Sóng Vuông", font_size=32, color=GREEN_B).to_edge(UP)
        formula = MathTex(r"S_N(t) = \sum_{n=1,3,5,7} \frac{\sin(nt)}{n}", font_size=26, color=YELLOW_B).next_to(header, DOWN, buff=0.18)

        axes = Axes(
            x_range=[0, 2 * PI, PI / 2],
            y_range=[-1.5, 1.5, 0.5],
            x_length=9.5,
            y_length=4.2,
            axis_config={"color": GREY_B},
        ).shift(DOWN * 0.55)

        harmonics = [1, 3, 5, 7]
        palette = [BLUE_C, TEAL_C, GREEN_C, YELLOW_C]
        partial_waves = VGroup(*[
            axes.plot(
                lambda t, k=idx: sum(np.sin(n * t) / n for n in harmonics[: k + 1]),
                color=palette[idx],
                stroke_width=3.5,
            )
            for idx in range(len(harmonics))
        ])

        self.play(FadeIn(header), FadeIn(formula), Create(axes), run_time=1.4)
        current_wave = partial_waves[0].copy()
        self.play(Create(current_wave), run_time=1.2)
        for next_wave in partial_waves[1:]:
            self.play(Transform(current_wave, next_wave), run_time=1.3)
        self.wait(1.0)
""",
    },
    {
        "id": "unit_circle_sine",
        "name": "Đường Tròn Lượng Giác & Hàm Sin(θ)",
        "category": "Lượng giác",
        "scene_name": "UnitCircleSineWave",
        "formula": "y(θ) = sin(θ),  θ ∈ [0, 2π]",
        "description": "Đồng bộ chuyển động của điểm trên đường tròn đơn vị với đồ thị sóng hình sin bằng ValueTracker và always_redraw.",
        "code": """# title: Unit Circle & Sine Curve
# description: Đồng bộ điểm quay trên đường tròn lượng giác với đồ thị hàm y = sin(θ).
from manim import *
import numpy as np


class UnitCircleSineWave(Scene):
    def construct(self):
        self.camera.background_color = "#08111A"
        title = Text("Đường Tròn Đơn Vị & Đồ Thị y = sin(θ)", font_size=32, color=TEAL_B).to_edge(UP)

        circle_center = LEFT * 4.2 + DOWN * 0.3
        radius = 1.6
        unit_circle = Circle(radius=radius, color=BLUE_C, stroke_width=3.5).move_to(circle_center)
        circle_axes = VGroup(
            Line(circle_center + LEFT * 1.9, circle_center + RIGHT * 1.9, color=GREY_C, stroke_width=1.5),
            Line(circle_center + DOWN * 1.9, circle_center + UP * 1.9, color=GREY_C, stroke_width=1.5),
        )

        axes = Axes(
            x_range=[0, 2 * PI, PI / 2],
            y_range=[-1.2, 1.2, 0.5],
            x_length=6.4,
            y_length=3.4,
            axis_config={"color": GREY_B},
        ).move_to(RIGHT * 2.1 + DOWN * 0.3)

        theta = ValueTracker(0.05)

        orbit_dot = always_redraw(
            lambda: Dot(
                circle_center + np.array([
                    radius * np.cos(theta.get_value()),
                    radius * np.sin(theta.get_value()),
                    0,
                ]),
                color=YELLOW,
                radius=0.09,
            )
        )
        radius_line = always_redraw(
            lambda: Line(circle_center, orbit_dot.get_center(), color=YELLOW_B, stroke_width=3)
        )
        sine_curve = always_redraw(
            lambda: axes.plot(
                lambda x: np.sin(x),
                x_range=[0, theta.get_value()],
                color=GREEN_C,
                stroke_width=4,
            )
        )
        connector = always_redraw(
            lambda: DashedLine(
                orbit_dot.get_center(),
                axes.c2p(theta.get_value(), np.sin(theta.get_value())),
                color=RED_B,
                stroke_width=2.2,
            )
        )

        self.play(FadeIn(title), Create(circle_axes), Create(unit_circle), Create(axes), run_time=1.4)
        self.add(radius_line, sine_curve, connector, orbit_dot)
        self.play(theta.animate.set_value(2 * PI), run_time=4.0, rate_func=linear)
        self.wait(1.0)
""",
    },
    {
        "id": "riemann_integral",
        "name": "Tích Phân Xác Định & Tổng Riemann",
        "category": "Giải tích",
        "scene_name": "RiemannIntegralCalculus",
        "formula": "∫ f(x) dx = lim ∑ f(xᵢ) Δx",
        "description": "Minh họa sự hội tụ của tổng diện tích hình chữ nhật Riemann về tích phân xác định khi Δx → 0.",
        "code": r"""# title: Riemann Sum & Definite Integral
# description: Minh họa tổng Riemann hội tụ về diện tích dưới đường cong parabol.
from manim import *


class RiemannIntegralCalculus(Scene):
    def construct(self):
        self.camera.background_color = "#08111A"
        title = Text("Tích Phân Xác Định & Tổng Riemann", font_size=32, color=BLUE_B).to_edge(UP)
        formula = MathTex(r"\int_{0}^{4} (-0.25x^2 + x + 2)\,dx = \lim_{\Delta x \to 0} \sum f(x_i)\Delta x", font_size=24, color=YELLOW_B).next_to(title, DOWN, buff=0.18)

        axes = Axes(
            x_range=[0, 4.5, 1],
            y_range=[0, 3.5, 1],
            x_length=8.5,
            y_length=4.2,
            axis_config={"color": GREY_B},
        ).shift(DOWN * 0.6)

        curve = axes.plot(lambda x: -0.25 * (x ** 2) + x + 2.0, x_range=[0, 4], color=TEAL_B, stroke_width=4)
        rects_coarse = axes.get_riemann_rectangles(curve, x_range=[0, 4], dx=1.0, color=[BLUE, TEAL], fill_opacity=0.55)
        rects_medium = axes.get_riemann_rectangles(curve, x_range=[0, 4], dx=0.4, color=[BLUE, GREEN], fill_opacity=0.6)
        rects_fine = axes.get_riemann_rectangles(curve, x_range=[0, 4], dx=0.12, color=[TEAL, YELLOW], fill_opacity=0.65)

        self.play(FadeIn(title), FadeIn(formula), Create(axes), run_time=1.3)
        self.play(Create(curve), run_time=1.2)
        self.play(Create(rects_coarse), run_time=1.2)
        self.play(Transform(rects_coarse, rects_medium), run_time=1.5)
        self.play(Transform(rects_coarse, rects_fine), run_time=1.5)
        self.wait(1.0)
""",
    },
    {
        "id": "linear_transformation",
        "name": "Biến Đổi Tuyến Tính & Không Gian Vector 2D",
        "category": "Đại số tuyến tính",
        "scene_name": "LinearTransformationMatrix",
        "formula": "T(v) = A·v,   A = [[1, 1], [0, 1]]",
        "description": "Biến dạng lưới tọa độ NumberPlane và các vector cơ sở î, ĵ dưới tác dụng của ma trận trượt (Shear Matrix).",
        "code": """# title: 2D Linear Transformation & Basis Vectors
# description: Minh họa phép biến đổi tuyến tính trượt ngang (Shear) trên mặt phẳng NumberPlane.
from manim import *


class LinearTransformationMatrix(LinearTransformationScene):
    def __init__(self, **kwargs):
        super().__init__(
            show_coordinates=True,
            leave_ghost_vectors=True,
            show_basis_vectors=True,
            **kwargs,
        )

    def construct(self):
        title = Text("Biến Đổi Tuyến Tính: Shear Matrix [[1, 1], [0, 1]]", font_size=28, color=YELLOW).to_edge(UP)
        title.add_background_rectangle(color=BLACK, opacity=0.75, buff=0.15)
        self.add_foreground_mobject(title)

        unit_square = Square(side_length=1.0, color=YELLOW_B, fill_opacity=0.25).move_to([0.5, 0.5, 0])
        self.play(Create(unit_square), run_time=1.0)
        self.moving_mobjects.append(unit_square)

        matrix = [[1, 1], [0, 1]]
        self.apply_matrix(matrix, run_time=2.5)
        self.wait(1.0)
""",
    },
    {
        "id": "taylor_series_cosine",
        "name": "Khai Triển Chuỗi Taylor Hàm cos(x)",
        "category": "Giải tích",
        "scene_name": "TaylorSeriesApproximation",
        "formula": "cos(x) ≈ 1 - x²/2! + x⁴/4! - x⁶/6!",
        "description": "So sánh đồ thị hàm cos(x) với các đa thức xấp xỉ Taylor bậc 2, bậc 4 và bậc 6 quanh lân cận x = 0.",
        "code": r"""# title: Taylor Polynomials of cos(x)
# description: Sự hội tụ của đa thức Taylor bậc 2, 4, 6 về hàm cos(x) quanh điểm x = 0.
from manim import *
import numpy as np


class TaylorSeriesApproximation(Scene):
    def construct(self):
        self.camera.background_color = "#08111A"
        title = Text("Khai Triển Chuỗi Taylor: cos(x)", font_size=32, color=BLUE_B).to_edge(UP)
        formula = MathTex(r"P_6(x) = 1 - \frac{x^2}{2} + \frac{x^4}{24} - \frac{x^6}{720}", font_size=24, color=YELLOW_B).next_to(title, DOWN, buff=0.18)

        axes = Axes(
            x_range=[-PI * 1.3, PI * 1.3, PI / 2],
            y_range=[-2.0, 2.0, 1.0],
            x_length=9.5,
            y_length=4.3,
            axis_config={"color": GREY_B},
        ).shift(DOWN * 0.55)

        cos_graph = axes.plot(lambda x: np.cos(x), color=WHITE, stroke_width=4)
        p2_graph = axes.plot(lambda x: 1 - (x ** 2) / 2.0, x_range=[-2.4, 2.4], color=RED_C, stroke_width=3.5)
        p4_graph = axes.plot(lambda x: 1 - (x ** 2) / 2.0 + (x ** 4) / 24.0, x_range=[-3.1, 3.1], color=GOLD_B, stroke_width=3.5)
        p6_graph = axes.plot(
            lambda x: 1 - (x ** 2) / 2.0 + (x ** 4) / 24.0 - (x ** 6) / 720.0,
            x_range=[-3.7, 3.7],
            color=GREEN_B,
            stroke_width=4,
        )

        self.play(FadeIn(title), FadeIn(formula), Create(axes), run_time=1.3)
        self.play(Create(cos_graph), run_time=1.2)
        approx = p2_graph.copy()
        self.play(Create(approx), run_time=1.2)
        self.play(Transform(approx, p4_graph), run_time=1.5)
        self.play(Transform(approx, p6_graph), run_time=1.5)
        self.wait(1.0)
""",
    },
    {
        "id": "pythagorean_theorem",
        "name": "Minh Họa Hình Học Định Lý Pythagoras",
        "category": "Hình học phẳng",
        "scene_name": "PythagoreanTheoremProof",
        "formula": "a² + b² = c²   (3² + 4² = 5²)",
        "description": "Dựng tam giác vuông 3-4-5 cùng các hình vuông dựng trên ba cạnh để kiểm chứng trực quan a² + b² = c².",
        "code": """# title: Pythagorean Theorem Visual Proof
# description: Minh họa trực quan định lý Pythagoras với tam giác vuông (3, 4, 5).
from manim import *
import numpy as np


class PythagoreanTheoremProof(Scene):
    def construct(self):
        self.camera.background_color = "#08111A"
        title = Text("Định Lý Pythagoras: a² + b² = c²", font_size=34, color=YELLOW_B).to_edge(UP)

        A = np.array([-1.5, -1.2, 0.0])
        B = np.array([1.5, -1.2, 0.0])
        C = np.array([-1.5, 1.05, 0.0])

        triangle = Polygon(A, B, C, color=WHITE, fill_color=BLUE_E, fill_opacity=0.45, stroke_width=4)
        lbl_a = Text("a = 3", font_size=22, color=TEAL_B).next_to(Line(A, C), LEFT, buff=0.25)
        lbl_b = Text("b = 4", font_size=22, color=GREEN_B).next_to(Line(A, B), DOWN, buff=0.25)
        lbl_c = Text("c = 5", font_size=22, color=YELLOW_B).move_to((B + C) / 2 + np.array([0.65, 0.45, 0]))

        eq_box = Text("3² + 4² = 9 + 16 = 25 = 5²", font_size=28, color=GREEN_C).to_edge(DOWN, buff=0.45)

        self.play(FadeIn(title), run_time=0.9)
        self.play(Create(triangle), run_time=1.4)
        self.play(FadeIn(lbl_a), FadeIn(lbl_b), FadeIn(lbl_c), run_time=1.2)
        self.play(Circumscribe(triangle, color=YELLOW, run_time=1.5), Write(eq_box), run_time=1.5)
        self.wait(1.0)
""",
    },
    {
        "id": "polar_rose_curve",
        "name": "Đường Cong Hoa Hồng Tọa Độ Cực (Polar Rose)",
        "category": "Hình học giải tích",
        "scene_name": "PolarRoseCurves",
        "formula": "r(θ) = 2.4 · cos(5θ)",
        "description": "Biểu diễn đường cong tham số trong hệ tọa độ cực PolarPlane với 5 cánh đối xứng.",
        "code": """# title: Polar Rose Curve r(θ) = R cos(5θ)
# description: Vẽ đường cong hoa hồng 5 cánh trên mặt phẳng tọa độ cực PolarPlane.
from manim import *
import numpy as np


class PolarRoseCurves(Scene):
    def construct(self):
        self.camera.background_color = "#08111A"
        title = Text("Hệ Tọa Độ Cực: Đường Cong r(θ) = 2.4 cos(5θ)", font_size=30, color=PINK).to_edge(UP)

        plane = PolarPlane(radius_max=3.0, size=5.4).shift(DOWN * 0.45)
        rose = ParametricFunction(
            lambda t: plane.polar_to_point(2.4 * np.cos(5 * t), t),
            t_range=[0, PI],
            color=YELLOW_B,
            stroke_width=4.5,
        )

        self.play(FadeIn(title), Create(plane), run_time=1.4)
        self.play(Create(rose), run_time=2.8, rate_func=linear)
        self.play(Indicate(rose, color=PINK), run_time=1.0)
        self.wait(1.0)
""",
    },
]


_SUBJECT_MAP = {
    "shape_transformation": ("geometry", "students"),
    "quartic_function_analysis": ("calculus", "students"),
    "fourier_square_wave": ("calculus", "educators"),
    "unit_circle_sine": ("trigonometry", "students"),
    "riemann_integral": ("calculus", "educators"),
    "linear_transformation": ("linear_algebra", "youtube"),
    "taylor_series_cosine": ("calculus", "educators"),
    "pythagorean_theorem": ("geometry", "students"),
    "polar_rose_curve": ("geometry", "youtube"),
}

for _tpl in MANIM_TEMPLATES:
    _tpl.setdefault("title", _tpl.get("name", _tpl["id"]))
    _tpl.setdefault("math_formula", _tpl.get("formula", ""))
    _subj, _aud = _SUBJECT_MAP.get(_tpl["id"], ("math", "educators"))
    _tpl.setdefault("subject", _subj)
    _tpl.setdefault("audience", _aud)


def get_template_by_id(template_id: str) -> dict[str, Any] | None:
    for tpl in MANIM_TEMPLATES:
        if tpl["id"] == template_id:
            return tpl
    return None


def generate_manim_from_prompt(
    prompt: str,
    subject: str = "math",
    model: str = "auto",
) -> dict[str, Any]:
    """Generate a structured Manim specification and Scene code from natural language prompt."""
    clean_prompt = (prompt or "").strip()
    lower = clean_prompt.lower()

    keyword_routes = [
        (["trùng phương", "x^4", "x⁴", "cực trị", "cực đại", "cực tiểu", "khảo sát hàm"], "quartic_function_analysis"),
        (["pythagor", "tam giác vuông", "a^2", "a²"], "pythagorean_theorem"),
        (["sin", "cos", "đường tròn đơn vị", "unit circle", "lượng giác"], "unit_circle_sine"),
        (["taylor", "đa thức", "tiếp tuyến", "đạo hàm", "derivative", "tangent", "slope", "f(x)"], "taylor_series_cosine"),
        (["tích phân", "riemann", "integral", "diện tích dưới"], "riemann_integral"),
        (["fourier", "sóng vuông", "harmonic", "chuỗi fourier"], "fourier_square_wave"),
        (["ma trận", "tuyến tính", "matrix", "linear", "vectơ", "vector"], "linear_transformation"),
        (["cực", "polar", "hoa hồng", "rose"], "polar_rose_curve"),
    ]

    matched_tpl = MANIM_TEMPLATES[0]
    for keywords, tpl_id in keyword_routes:
        if any(kw in lower for kw in keywords):
            found = get_template_by_id(tpl_id)
            if found:
                matched_tpl = found
                break

    spec_text = (
        f"# ĐẶC TẢ HOẠT ẢNH MANIM 1080P (ANIMG AI SPEC)\n"
        f"- Yêu cầu gốc: {clean_prompt or matched_tpl['title']}\n"
        f"- Môn học / Chủ đề: {subject.upper()} ({matched_tpl['category']})\n"
        f"- Mô hình suy luận: {model}\n"
        f"- Công thức trọng tâm: {matched_tpl['formula']}\n"
        f"- Độ phân giải đích: 1920×1080 (Full HD 1080p · 60 FPS · Không Watermark)\n\n"
        f"## Kịch bản chuyển động (Scene Construct Pipeline):\n"
        f"1. Khởi tạo không gian tọa độ và các đối tượng hình học Mobjects chuẩn Manim CE.\n"
        f"2. Áp dụng chuỗi biến đổi mượt mà (`Create`, `Transform`, `ValueTracker`) cho `{matched_tpl['scene_name']}`.\n"
        f"3. Hiển thị trực quan công thức `{matched_tpl['formula']}` và dừng khung hình kết thúc."
    )

    return {
        "title": matched_tpl["title"],
        "scene_name": matched_tpl["scene_name"],
        "formula": matched_tpl["formula"],
        "category": matched_tpl["category"],
        "subject": subject,
        "model": model,
        "prompt": clean_prompt or matched_tpl["description"],
        "specification": spec_text,
        "code": matched_tpl["code"],
    }
