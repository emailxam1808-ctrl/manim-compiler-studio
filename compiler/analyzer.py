"""Strict Manim Python AST Parser, Semantic Analyzer, Sandbox Verifier, and IR Lowering."""

from __future__ import annotations

import ast
import builtins
import functools
import itertools
import math
import os
from pathlib import Path
import random
import re
import shutil
import time
from typing import Any

from .diagnostics import (
    COMPILER_RULES,
    CompilationResult,
    CompilationStageMetric,
    CompilerDiagnostic,
    SymbolEntry,
    TimelineBeat,
)

VALID_SCENE_BASES: set[str] = {
    "Scene",
    "ThreeDScene",
    "MovingCameraScene",
    "LinearTransformationScene",
    "VectorScene",
    "ZoomedScene",
    "SpecialThreeDScene",
    "VoiceoverScene",
    "VoiceoverThreeDScene",
    "GraphScene",
    "SampleSpaceScene",
    "ReconfigurableScene",
}

FORBIDDEN_MODULES: set[str] = {
    "os",
    "sys",
    "subprocess",
    "socket",
    "shutil",
    "pathlib",
    "urllib",
    "http",
    "requests",
    "ftplib",
    "telnetlib",
    "ctypes",
    "multiprocessing",
    "threading",
    "pty",
    "fcntl",
    "resource",
    "signal",
    "pickle",
    "marshal",
    "importlib",
    "builtins",
}

FORBIDDEN_CALLS: set[str] = {
    "open",
    "eval",
    "exec",
    "compile",
    "__import__",
    "input",
    "breakpoint",
}

LEGACY_MANIMGL_REPLACEMENTS: dict[str, tuple[str, str]] = {
    "ShowCreation": ("Create", "Replace `ShowCreation(...)` with Manim Community `Create(...)`."),
    "TextMobject": ("Text", "Replace legacy `TextMobject(...)` with `Text(...)`."),
    "TexMobject": ("MathTex", "Replace legacy `TexMobject(...)` with `MathTex(...)`."),
    "OldTex": ("Tex", "Replace legacy `OldTex(...)` with `Tex(...)`."),
    "FadeInFromDown": ("FadeIn", "Replace `FadeInFromDown(...)` with `FadeIn(..., shift=UP)`."),
    "FadeInFrom": ("FadeIn", "Replace `FadeInFrom(...)` with `FadeIn(...)`."),
    "FadeInFromLarge": ("FadeIn", "Replace `FadeInFromLarge(...)` with `FadeIn(...)`."),
    "FadeOutAndShiftDown": ("FadeOut", "Replace `FadeOutAndShiftDown(...)` with `FadeOut(..., shift=DOWN)`."),
    "FadeOutAndShift": ("FadeOut", "Replace `FadeOutAndShift(...)` with `FadeOut(...)`."),
    "ShowCreationThenDestruction": ("ShowPassingFlash", "Replace `ShowCreationThenDestruction(...)` with `ShowPassingFlash(...)`."),
    "ShowCreationThenFadeOut": ("ShowPassingFlash", "Replace `ShowCreationThenFadeOut(...)` with `ShowPassingFlash(...)`."),
    "GrowFromCenter": ("GrowFromCenter", ""),
}

KNOWN_MOBJECT_TYPES: set[str] = {
    "Mobject",
    "VMobject",
    "VGroup",
    "Group",
    "Circle",
    "Square",
    "Rectangle",
    "RoundedRectangle",
    "Triangle",
    "Polygon",
    "RegularPolygon",
    "Star",
    "Arc",
    "ArcBetweenPoints",
    "Dot",
    "SmallDot",
    "AnnotationDot",
    "Ellipse",
    "Annulus",
    "AnnularSector",
    "Sector",
    "Line",
    "DashedLine",
    "DashedVMobject",
    "TangentLine",
    "Elbow",
    "Angle",
    "RightAngle",
    "Arrow",
    "Vector",
    "DoubleArrow",
    "CurvedArrow",
    "CurvedDoubleArrow",
    "Text",
    "MarkupText",
    "Paragraph",
    "Code",
    "Tex",
    "MathTex",
    "Title",
    "BulletedList",
    "NumberLine",
    "UnitInterval",
    "Axes",
    "ThreeDAxes",
    "NumberPlane",
    "ComplexPlane",
    "PolarPlane",
    "CoordinateSystem",
    "FunctionGraph",
    "ParametricFunction",
    "ImplicitFunction",
    "BarChart",
    "Matrix",
    "DecimalMatrix",
    "IntegerMatrix",
    "MobjectMatrix",
    "Table",
    "MathTable",
    "IntegerTable",
    "DecimalTable",
    "ValueTracker",
    "ComplexValueTracker",
    "DecimalNumber",
    "Integer",
    "Variable",
    "Brace",
    "BraceBetweenPoints",
    "BraceLabel",
    "BraceText",
    "SurroundingRectangle",
    "BackgroundRectangle",
    "Cross",
    "Underline",
    "ScreenRectangle",
    "FullScreenRectangle",
    "Sphere",
    "Cube",
    "Prism",
    "Cylinder",
    "Cone",
    "Torus",
    "Arrow3D",
    "Line3D",
    "Dot3D",
    "Surface",
    "TracedPath",
    "Union",
    "Intersection",
    "Difference",
    "Exclusion",
}

KNOWN_ANIMATION_TYPES: set[str] = {
    "Animation",
    "Create",
    "Uncreate",
    "DrawBorderThenFill",
    "Write",
    "Unwrite",
    "AddTextLetterByLetter",
    "RemoveTextLetterByLetter",
    "FadeIn",
    "FadeOut",
    "FadeTransform",
    "FadeTransformPieces",
    "Transform",
    "ReplacementTransform",
    "TransformFromCopy",
    "ClockwiseTransform",
    "CounterclockwiseTransform",
    "MoveToTarget",
    "ApplyMethod",
    "ApplyPointwiseFunction",
    "ApplyMatrix",
    "Rotate",
    "Rotating",
    "GrowFromCenter",
    "GrowFromPoint",
    "GrowFromEdge",
    "GrowArrow",
    "SpinInFromNothing",
    "ShrinkToCenter",
    "Indicate",
    "Flash",
    "CircleIndicate",
    "ShowPassingFlash",
    "ShowPassingFlashWithThinningStrokeWidth",
    "ApplyWave",
    "Wiggle",
    "Circumscribe",
    "FocusOn",
    "SpiralIn",
    "AnimationGroup",
    "LaggedStart",
    "LaggedStartMap",
    "Succession",
    "Wait",
    "Homotopy",
    "PhaseFlow",
    "MoveAlongPath",
    "ChangeDecimalToValue",
    "CountInFrom",
    "Broadcast",
}

KNOWN_MANIM_GLOBALS: set[str] = (
    VALID_SCENE_BASES
    | KNOWN_MOBJECT_TYPES
    | KNOWN_ANIMATION_TYPES
    | {
        # Constants & Directions
        "ORIGIN",
        "UP",
        "DOWN",
        "LEFT",
        "RIGHT",
        "IN",
        "OUT",
        "UL",
        "UR",
        "DL",
        "DR",
        "PI",
        "TAU",
        "DEGREES",
        "RADIANS",
        # Fonts & weights
        "NORMAL",
        "ITALIC",
        "OBLIQUE",
        "BOLD",
        # Colors
        "WHITE",
        "BLACK",
        "GRAY",
        "GREY",
        "GRAY_A",
        "GRAY_B",
        "GRAY_C",
        "GRAY_D",
        "GRAY_E",
        "GREY_A",
        "GREY_B",
        "GREY_C",
        "GREY_D",
        "GREY_E",
        "LIGHT_GRAY",
        "LIGHT_GREY",
        "DARK_GRAY",
        "DARK_GREY",
        "DARKER_GRAY",
        "DARKER_GREY",
        "BLUE",
        "BLUE_A",
        "BLUE_B",
        "BLUE_C",
        "BLUE_D",
        "BLUE_E",
        "PURE_BLUE",
        "DARK_BLUE",
        "TEAL",
        "TEAL_A",
        "TEAL_B",
        "TEAL_C",
        "TEAL_D",
        "TEAL_E",
        "GREEN",
        "GREEN_A",
        "GREEN_B",
        "GREEN_C",
        "GREEN_D",
        "GREEN_E",
        "PURE_GREEN",
        "YELLOW",
        "YELLOW_A",
        "YELLOW_B",
        "YELLOW_C",
        "YELLOW_D",
        "YELLOW_E",
        "GOLD",
        "GOLD_A",
        "GOLD_B",
        "GOLD_C",
        "GOLD_D",
        "GOLD_E",
        "RED",
        "RED_A",
        "RED_B",
        "RED_C",
        "RED_D",
        "RED_E",
        "PURE_RED",
        "MAROON",
        "MAROON_A",
        "MAROON_B",
        "MAROON_C",
        "MAROON_D",
        "MAROON_E",
        "PURPLE",
        "PURPLE_A",
        "PURPLE_B",
        "PURPLE_C",
        "PURPLE_D",
        "PURPLE_E",
        "PINK",
        "LIGHT_PINK",
        "ORANGE",
        "LIGHT_BROWN",
        "DARK_BROWN",
        "GRAY_BROWN",
        "GREY_BROWN",
        # Rate functions & Updaters
        "rate_functions",
        "smooth",
        "linear",
        "rush_into",
        "rush_from",
        "there_and_back",
        "there_and_back_with_pause",
        "running_start",
        "double_smooth",
        "lingering",
        "exponential_decay",
        "ease_in_sine",
        "ease_out_sine",
        "ease_in_out_sine",
        "ease_in_quad",
        "ease_out_quad",
        "ease_in_out_quad",
        "ease_in_cubic",
        "ease_out_cubic",
        "ease_in_out_cubic",
        "always_redraw",
        "f_always",
        "always",
        "always_shift",
        "always_rotate",
        "turn_animation_into_updater",
        "cycle_animation",
        # Color & math helpers
        "interpolate_color",
        "color_gradient",
        "ManimColor",
        "rgb_to_color",
        "hex_to_rgb",
        "TexTemplate",
        "TexFontTemplates",
        "config",
        "tempconfig",
        "np",
        "math",
        "sin",
        "cos",
        "tan",
        "arcsin",
        "arccos",
        "arctan",
        "sinh",
        "cosh",
        "tanh",
        "exp",
        "log",
        "sqrt",
        "atan2",
        "floor",
        "ceil",
        "abs",
    }
    | set(dir(builtins))
)

# Complete static public namespace exported by Manim Community (`from manim import *`)
# Avoids importing `manim` at module load time, cutting cold-boot latency from ~12s to <1ms.
MANIM_EXPORTED_NAMES: set[str] = {
    "AS2700", "Add", "AddTextLetterByLetter", "AddTextWordByWord", "Angle", "AnimatedBoundary",
    "Animation", "AnimationGroup", "AnnotationDot", "AnnularSector", "Annulus", "ApplyComplexFunction",
    "ApplyFunction", "ApplyMatrix", "ApplyMethod", "ApplyPointwiseFunction", "ApplyPointwiseFunctionToCenter",
    "ApplyWave", "Arc", "ArcBetweenPoints", "ArcBrace", "ArcPolygon", "ArcPolygonFromArcs", "Arrow",
    "Arrow3D", "ArrowCircleFilledTip", "ArrowCircleTip", "ArrowSquareFilledTip", "ArrowSquareTip",
    "ArrowTip", "ArrowTriangleFilledTip", "ArrowTriangleTip", "ArrowVectorField", "Axes", "BLACK",
    "BLUE", "BLUE_A", "BLUE_B", "BLUE_C", "BLUE_D", "BLUE_E", "BOLD", "BOOK", "BS381",
    "BackgroundColoredVMobjectDisplayer", "BackgroundRectangle", "BarChart", "Blink", "Brace",
    "BraceBetweenPoints", "BraceLabel", "BraceText", "Broadcast", "BulletedList", "CHOOSE_NUMBER_MESSAGE",
    "CONTEXT_SETTINGS", "CTRL_VALUE", "CairoRenderer", "Camera", "CapStyleType", "ChangeDecimalToValue",
    "ChangeSpeed", "ChangingDecimal", "Circle", "Circumscribe", "ClockwiseTransform", "Code",
    "ComplexHomotopy", "ComplexPlane", "ComplexValueTracker", "Cone", "ConvexHull", "ConvexHull3D",
    "CoordinateSystem", "CounterclockwiseTransform", "Create", "Cross", "Cube", "CubicBezier",
    "CurvedArrow", "CurvedDoubleArrow", "CurvesAsSubmobjects", "Cutout", "CyclicReplace", "Cylinder",
    "DARKER_GRAY", "DARKER_GREY", "DARK_BLUE", "DARK_BROWN", "DARK_GRAY", "DARK_GREY",
    "DEFAULT_ARROW_TIP_LENGTH", "DEFAULT_DASH_LENGTH", "DEFAULT_DOT_RADIUS", "DEFAULT_FONT_SIZE",
    "DEFAULT_MOBJECT_TO_EDGE_BUFFER", "DEFAULT_MOBJECT_TO_MOBJECT_BUFFER",
    "DEFAULT_POINTWISE_FUNCTION_RUN_TIME", "DEFAULT_POINT_DENSITY_1D", "DEFAULT_POINT_DENSITY_2D",
    "DEFAULT_QUALITY", "DEFAULT_SMALL_DOT_RADIUS", "DEFAULT_STROKE_WIDTH", "DEFAULT_WAIT_TIME",
    "DEGREES", "DL", "DOWN", "DR", "DVIPSNAMES", "DashedLine", "DashedVMobject", "DecimalMatrix",
    "DecimalNumber", "DecimalTable", "DefaultSectionType", "DiGraph", "DictAsObject", "Difference",
    "Dodecahedron", "Dot", "Dot3D", "DotCloud", "DoubleArrow", "DrawBorderThenFill", "EPILOG", "Elbow",
    "Ellipse", "Exclusion", "FadeIn", "FadeOut", "FadeToColor", "FadeTransform", "FadeTransformPieces",
    "Flash", "FocusOn", "FullScreenRectangle", "FunctionGraph", "GOLD", "GOLD_A", "GOLD_B", "GOLD_C",
    "GOLD_D", "GOLD_E", "GRAY", "GRAY_A", "GRAY_B", "GRAY_BROWN", "GRAY_C", "GRAY_D", "GRAY_E", "GREEN",
    "GREEN_A", "GREEN_B", "GREEN_C", "GREEN_D", "GREEN_E", "GREY", "GREY_A", "GREY_B", "GREY_BROWN",
    "GREY_C", "GREY_D", "GREY_E", "Graph", "Group", "GrowArrow", "GrowFromCenter", "GrowFromEdge",
    "GrowFromPoint", "HEAVY", "HSV", "Homotopy", "IN", "INVALID_NUMBER_MESSAGE", "ITALIC", "Icosahedron",
    "ImageMobject", "ImageMobjectFromCamera", "ImplicitFunction", "Indicate", "Integer", "IntegerMatrix",
    "IntegerTable", "Intersection", "LARGE_BUFF", "LEFT", "LIGHT", "LIGHTER_GRAY", "LIGHTER_GREY",
    "LIGHT_BROWN", "LIGHT_GRAY", "LIGHT_GREY", "LIGHT_PINK", "LOGO_BLACK", "LOGO_BLUE", "LOGO_GREEN",
    "LOGO_RED", "LOGO_WHITE", "Label", "LabeledArrow", "LabeledDot", "LabeledLine", "LabeledPolygram",
    "LaggedStart", "LaggedStartMap", "Line", "Line3D", "LineJointType", "LinearBase",
    "LinearTransformationScene", "LogBase", "MAROON", "MAROON_A", "MAROON_B", "MAROON_C", "MAROON_D",
    "MAROON_E", "MEDIUM", "MED_LARGE_BUFF", "MED_SMALL_BUFF", "MaintainPositionRelativeTo", "Manager",
    "ManimBanner", "ManimColor", "ManimColorDType", "MappingCamera", "MarkupText", "MathTable",
    "MathTex", "MathTypst", "Matrix", "Mobject", "Mobject1D", "Mobject2D", "MobjectMatrix",
    "MobjectTable", "MoveAlongPath", "MoveToTarget", "MovingCamera", "MovingCameraScene", "MultiCamera",
    "NORMAL", "NO_SCENE_MESSAGE", "NumberLine", "NumberPlane", "OBLIQUE", "ORANGE", "ORIGIN", "OUT",
    "Octahedron", "OldMultiCamera", "OpenGLPGroup", "OpenGLPMPoint", "OpenGLPMobject", "PGroup", "PI",
    "PINK", "PMobject", "PURE_BLUE", "PURE_GREEN", "PURE_RED", "PURPLE", "PURPLE_A", "PURPLE_B",
    "PURPLE_C", "PURPLE_D", "PURPLE_E", "PackageNotFoundError", "Paragraph", "ParametricFunction",
    "ParametricSurface", "ParsableManimColor", "PhaseFlow", "Point", "PointCloudDot", "PolarPlane",
    "Polygon", "Polygram", "Polyhedron", "Prism", "QUALITIES", "R3_to_complex", "RED", "RED_A", "RED_B",
    "RED_C", "RED_D", "RED_E", "RESAMPLING_ALGORITHMS", "RGBA", "RIGHT", "RandomColorGenerator",
    "Rectangle", "RegularPolygon", "RegularPolygram", "RemoveTextLetterByLetter", "RendererType",
    "ReplacementTransform", "Restore", "RightAngle", "Rotate", "Rotating", "RoundedRectangle",
    "SCALE_FACTOR_PER_FONT_POINT", "SCENE_NOT_FOUND_MESSAGE", "SEMIBOLD", "SEMILIGHT", "SHIFT_VALUE",
    "SMALL_BUFF", "START_X", "START_Y", "SVGMobject", "SVGNAMES", "SampleSpace", "ScaleInPlace",
    "Scene", "SceneFileWriter", "ScreenRectangle", "Section", "Sector", "ShowIncreasingSubsets",
    "ShowPartial", "ShowPassingFlash", "ShowPassingFlashWithThinningStrokeWidth",
    "ShowSubmobjectsOneByOne", "ShrinkToCenter", "SingleStringMathTex", "SmoothedVectorizedHomotopy",
    "SpecialThreeDScene", "Sphere", "SpinInFromNothing", "SpiralIn", "SplitScreenCamera", "Square",
    "Star", "StealthTip", "StreamLines", "Succession", "Surface", "SurroundingRectangle", "Swap", "TAU",
    "TEAL", "TEAL_A", "TEAL_B", "TEAL_C", "TEAL_D", "TEAL_E", "THIN", "Table", "TangentLine",
    "TangentialArc", "Tetrahedron", "Tex", "TexFontTemplates", "TexTemplate", "TexTemplateLibrary",
    "Text", "ThreeDAxes", "ThreeDCamera", "ThreeDScene", "ThreeDVMobject", "TipableVMobject", "Title",
    "Torus", "TracedPath", "Transform", "TransformAnimations", "TransformFromCopy",
    "TransformMatchingShapes", "TransformMatchingTex", "Triangle", "TrueDot", "TypeWithCursor", "Typst",
    "UL", "ULTRABOLD", "ULTRAHEAVY", "ULTRALIGHT", "UP", "UR", "Uncreate", "Underline", "Union",
    "UnitInterval", "UntypeWithCursor", "Unwrite", "UpdateFromAlphaFunc", "UpdateFromFunc", "VDict",
    "VGroup", "VMobject", "VMobjectFromSVGPath", "ValueTracker", "Variable", "Vector", "VectorField",
    "VectorScene", "VectorizedPoint", "WHITE", "Wait", "Wiggle", "Write", "X11", "XKCD", "X_AXIS",
    "YELLOW", "YELLOW_A", "YELLOW_B", "YELLOW_C", "YELLOW_D", "YELLOW_E", "Y_AXIS", "Z_AXIS",
    "ZoomedScene", "add_extension_if_not_present", "adjacent_n_tuples", "adjacent_pairs",
    "all_elements_are_instances", "always", "always_redraw", "always_rotate", "always_shift",
    "angle_axis_from_quaternion", "angle_between_vectors", "angle_of_vector", "animation",
    "annotations", "assert_is_mobject_method", "average_color", "bezier", "bezier_remap",
    "binary_search", "camera", "capture", "cartesian_to_spherical", "center_of_mass",
    "change_to_rgba_array", "choose", "cli_ctx_settings", "clip", "clockwise_path", "color",
    "color_gradient", "color_to_int_rgb", "color_to_int_rgba", "color_to_rgb", "color_to_rgba",
    "compass_directions", "complex_func_to_R3_func", "complex_to_R3", "concatenate_lists", "config",
    "console", "constants", "core", "counterclockwise_path", "cross2d", "cycle_animation",
    "data_structures", "double_smooth", "drag_pixels", "earclip_triangulation", "ensure_executable",
    "error_console", "exponential_decay", "f_always", "find_intersection", "frame",
    "get_3d_vmob_end_corner", "get_3d_vmob_end_corner_index", "get_3d_vmob_end_corner_unit_normal",
    "get_3d_vmob_gradient_start_and_end_points", "get_3d_vmob_start_corner",
    "get_3d_vmob_start_corner_index", "get_3d_vmob_start_corner_unit_normal", "get_3d_vmob_unit_normal",
    "get_det_text", "get_dir_layout", "get_full_raster_image_path", "get_full_sound_file_path",
    "get_plugins", "get_shaded_rgb", "get_smooth_cubic_bezier_handle_points", "get_unit_normal",
    "get_video_metadata", "get_winding_number", "guarantee_empty_existence", "guarantee_existence",
    "hex_to_rgb", "index_labels", "integer_interpolate", "interpolate", "interpolate_color",
    "inverse_interpolate", "invert_color", "invert_image", "is_closed", "line_intersection", "linear",
    "lingering", "list_difference_update", "list_plugins", "list_update", "listify", "logger",
    "make_even", "make_even_by_cycling", "manager", "manim_colors", "match_interpolate",
    "matrix_to_mobject", "matrix_to_tex_string", "merge_dicts_recursively", "mid", "midpoint",
    "mobject", "modify_atime", "normalize", "not_quite_there", "np", "open_file", "opengl",
    "override_animate", "override_animation", "partial_bezier_points", "path_along_arc",
    "perpendicular_bisector", "plugins", "point_lies_on_bezier", "print_family",
    "proportions_along_bezier_curve_for_point", "quaternion_conjugate", "quaternion_from_angle_axis",
    "quaternion_mult", "random_bright_color", "random_color", "rate_functions", "register_font",
    "regular_vertices", "remove_list_redundancies", "remove_nones", "renderer", "rgb_to_color",
    "rgb_to_hex", "rgba_to_color", "rotate_vector", "rotation_about_z", "rotation_matrix",
    "running_start", "rush_from", "rush_into", "scene", "seek_full_path_from_defaults", "shoelace",
    "shoelace_direction", "sigmoid", "slow_into", "smooth", "smoothererstep", "smootherstep",
    "smoothstep", "spherical_to_cartesian", "split_bezier", "squish_rate_func", "straight_path",
    "stretch_array_to_length", "subdivide_bezier", "tempconfig", "there_and_back",
    "there_and_back_with_pause", "thick_diagonal", "tuplify", "turn_animation_into_updater", "typing",
    "unit", "update_dict_recursively", "utils", "version", "wiggle", "z_to_vector",
}

WILDCARD_MODULE_EXPORTS: dict[str, set[str]] = {
    "math": {n for n in dir(math) if not n.startswith("_")},
    "random": {n for n in dir(random) if not n.startswith("_")},
    "itertools": {n for n in dir(itertools) if not n.startswith("_")},
    "functools": {n for n in dir(functools) if not n.startswith("_")},
    "numpy": {
        "array", "asarray", "arange", "linspace", "logspace", "geomspace", "zeros", "ones", "empty",
        "full", "eye", "identity", "diag", "meshgrid", "mgrid", "ogrid", "sin", "cos", "tan", "arcsin",
        "arccos", "arctan", "arctan2", "hypot", "sinh", "cosh", "tanh", "arcsinh", "arccosh", "arctanh",
        "degrees", "radians", "deg2rad", "rad2deg", "exp", "exp2", "expm1", "log", "log2", "log10",
        "log1p", "sqrt", "cbrt", "square", "power", "abs", "fabs", "sign", "heaviside", "maximum",
        "minimum", "fmax", "fmin", "clip", "round", "around", "rint", "fix", "floor", "ceil", "trunc",
        "prod", "sum", "cumsum", "cumprod", "diff", "ediff1d", "gradient", "cross", "trapz", "trapezoid",
        "dot", "vdot", "inner", "outer", "matmul", "tensordot", "einsum", "linalg", "fft", "random",
        "pi", "e", "euler_gamma", "inf", "nan", "newaxis", " float32", "float64", "int32", "int64",
        "bool_", "complex64", "complex128", "uint8", "interp", "polyfit", "polyval", "roots", "poly1d",
        "where", "nonzero", "argwhere", "argmax", "argmin", "argsort", "sort", "searchsorted", "unique",
        "concatenate", "vstack", "hstack", "dstack", "column_stack", "row_stack", "stack", "block",
        "split", "array_split", "reshape", "ravel", "flatten", "transpose", "swapaxes", "moveaxis",
        "roll", "flip", "fliplr", "flipud", "rot90", "tile", "repeat", "pad", "mean", "std", "var",
        "median", "percentile", "quantile", "average", "cov", "corrcoef", "histogram", "bincount",
        "digitize", "all", "any", "isnan", "isinf", "isfinite", "isclose", "allclose", "real", "imag",
        "conj", "conjugate", "angle", "unwrap", "vectorize", "fromfunction",
    },
}

KNOWN_MANIM_GLOBALS = KNOWN_MANIM_GLOBALS | MANIM_EXPORTED_NAMES | {"__name__", "__file__"}

# CSS / web color names that Manim Community v0.18 does NOT export, mapped to their exact CSS hex values.
CSS_COLOR_ALIASES: dict[str, str] = {
    "CYAN": "#00FFFF",
    "PURE_CYAN": "#00FFFF",
    "AQUA": "#00FFFF",
    "MAGENTA": "#FF00FF",
    "PURE_MAGENTA": "#FF00FF",
    "PURE_YELLOW": "#FFFF00",
    "FUCHSIA": "#FF00FF",
    "LIME": "#00FF00",
    "NAVY": "#000080",
    "VIOLET": "#EE82EE",
    "INDIGO": "#4B0082",
    "BROWN": "#A52A2A",
    "OLIVE": "#808000",
    "SILVER": "#C0C0C0",
    "CRIMSON": "#DC143C",
    "CORAL": "#FF7F50",
    "SALMON": "#FA8072",
    "KHAKI": "#F0E68C",
    "LAVENDER": "#E6E6FA",
    "BEIGE": "#F5F5DC",
    "TURQUOISE": "#40E0D0",
    "SKY_BLUE": "#87CEEB",
    "LIGHT_BLUE": "#ADD8E6",
    "LIGHT_GREEN": "#90EE90",
    "DARK_GREEN": "#006400",
    "DARK_RED": "#8B0000",
    "LIGHT_YELLOW": "#FFFFE0",
    "DARK_ORANGE": "#FF8C00",
    "AMBER": "#FFBF00",
    "CHARCOAL": "#36454F",
    "CHARTREUSE": "#7FFF00",
    "COBALT": "#0047AB",
    "COPPER": "#B87333",
    "DARK_CYAN": "#008B8B",
    "DARK_MAGENTA": "#8B008B",
    "DEEP_PINK": "#FF1493",
    "DODGER_BLUE": "#1E90FF",
    "EMERALD": "#50C878",
    "FOREST_GREEN": "#228B22",
    "HOT_PINK": "#FF69B4",
    "IVORY": "#FFFFF0",
    "LIGHT_CYAN": "#E0FFFF",
    "MINT": "#3EB489",
    "ORCHID": "#DA70D6",
    "PEACH": "#FFE5B4",
    "PLUM": "#DDA0DD",
    "ROSE": "#FF007F",
    "ROYAL_BLUE": "#4169E1",
    "RUBY": "#E0115F",
    "SAPPHIRE": "#0F52BA",
    "SEA_GREEN": "#2E8B57",
    "SLATE_GRAY": "#708090",
    "SLATE_GREY": "#708090",
    "SPRING_GREEN": "#00FF7F",
    "STEEL_BLUE": "#4682B4",
    "TAN": "#D2B48C",
    "TOMATO": "#FF6347",
}

SUPERSCRIPT_MAP = str.maketrans("0123456789+-=()ni", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ")
SUBSCRIPT_MAP = str.maketrans("0123456789+-=()inajkxy", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ᵢₙₐⱼₖₓᵧ")

EXTRA_LATEX_BIN_DIRS: tuple[str, ...] = (
    str(Path.home() / "Library" / "TinyTeX" / "bin" / "universal-darwin"),
    str(Path.home() / ".TinyTeX" / "bin" / "x86_64-linux"),
    str(Path.home() / ".local" / "share" / "mamba" / "envs" / "manim" / "bin"),
    str(Path.home() / ".local" / "bin"),
    "/Library/TeX/texbin",
    "/opt/homebrew/bin",
    "/usr/local/bin",
    *(
        (
            str(Path(os.environ.get("APPDATA", "")) / "TinyTeX" / "bin" / "windows") if os.environ.get("APPDATA") else "",
            str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64")
            if os.environ.get("LOCALAPPDATA")
            else "",
            r"C:\Program Files\MiKTeX\miktex\bin\x64",
        )
        if os.name == "nt"
        else ()
    ),
)


def ensure_latex_environment() -> None:
    """Ensure TinyTeX / MiKTeX / TeX Live and Manim binary directories are on os.environ['PATH']."""
    current_path = os.environ.get("PATH", os.defpath)
    parts = [p for p in current_path.split(os.pathsep) if p]
    for candidate in reversed(EXTRA_LATEX_BIN_DIRS):
        if candidate and os.path.isdir(candidate) and candidate not in parts:
            parts.insert(0, candidate)
    os.environ["PATH"] = os.pathsep.join(parts)


ensure_latex_environment()


def has_system_latex() -> bool:
    """Return True if both latex and dvisvgm are available on PATH."""
    ensure_latex_environment()
    return bool(shutil.which("latex") and shutil.which("dvisvgm"))


def latex_to_unicode_math(expr: str) -> str:
    """Convert LaTeX math strings into high-clarity Unicode mathematical notation."""
    s = expr.strip()
    if s.startswith("$") and s.endswith("$") and len(s) >= 2:
        s = s[1:-1].strip()

    # Handle \frac{a}{b} and \sqrt{a} iteratively
    for _ in range(4):
        s = re.sub(
            r"\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}",
            lambda m: f"({m.group(1)})/({m.group(2)})"
            if len(m.group(1)) > 2 or len(m.group(2)) > 2
            else f"{m.group(1)}/{m.group(2)}",
            s,
        )
        s = re.sub(r"\\sqrt\s*\{([^{}]+)\}", r"√(\1)", s)
        s = re.sub(r"\\(?:text|mathrm|mathbf|mathit|operatorname)\s*\{([^{}]+)\}", r"\1", s)
        s = re.sub(r"\\(?:vec|hat|bar|tilde)\s*\{([^{}]+)\}", r"\1⃗", s)

    replacements = [
        (r"\left(", "("),
        (r"\right)", ")"),
        (r"\left[", "["),
        (r"\right]", "]"),
        (r"\left|", "|"),
        (r"\right|", "|"),
        (r"\,", " "),
        (r"\;", " "),
        (r"\quad", "  "),
        (r"\qquad", "    "),
        (r"\pi", "π"),
        (r"\theta", "θ"),
        (r"\alpha", "α"),
        (r"\beta", "β"),
        (r"\gamma", "γ"),
        (r"\delta", "δ"),
        (r"\Delta", "Δ"),
        (r"\epsilon", "ε"),
        (r"\varepsilon", "ε"),
        (r"\lambda", "λ"),
        (r"\mu", "μ"),
        (r"\sigma", "σ"),
        (r"\Sigma", "Σ"),
        (r"\omega", "ω"),
        (r"\Omega", "Ω"),
        (r"\phi", "φ"),
        (r"\Phi", "Φ"),
        (r"\psi", "ψ"),
        (r"\tau", "τ"),
        (r"\sum", "∑"),
        (r"\prod", "∏"),
        (r"\int", "∫"),
        (r"\oint", "∮"),
        (r"\infty", "∞"),
        (r"\partial", "∂"),
        (r"\nabla", "∇"),
        (r"\sqrt", "√"),
        (r"\cdot", "·"),
        (r"\times", "×"),
        (r"\div", "÷"),
        (r"\pm", "±"),
        (r"\mp", "∓"),
        (r"\le", "≤"),
        (r"\leq", "≤"),
        (r"\ge", "≥"),
        (r"\geq", "≥"),
        (r"\neq", "≠"),
        (r"\ne", "≠"),
        (r"\approx", "≈"),
        (r"\equiv", "≡"),
        (r"\sim", "∼"),
        (r"\to", "→"),
        (r"\rightarrow", "→"),
        (r"\leftarrow", "←"),
        (r"\Rightarrow", "⇒"),
        (r"\iff", "⇔"),
        (r"\in", "∈"),
        (r"\notin", "∉"),
        (r"\subset", "⊂"),
        (r"\subseteq", "⊆"),
        (r"\cup", "∪"),
        (r"\cap", "∩"),
        (r"\forall", "∀"),
        (r"\exists", "∃"),
        (r"\mathbb{R}", "ℝ"),
        (r"\mathbb{C}", "ℂ"),
        (r"\mathbb{Z}", "ℤ"),
        (r"\mathbb{N}", "ℕ"),
        (r"\sin", "sin"),
        (r"\cos", "cos"),
        (r"\tan", "tan"),
        (r"\log", "log"),
        (r"\ln", "ln"),
        (r"\lim", "lim"),
        (r"\exp", "exp"),
    ]
    for src, dst in replacements:
        s = s.replace(src, dst)

    # Superscripts ^{...} or ^x
    def _sup(match: re.Match[str]) -> str:
        inner = match.group(1) or match.group(2) or ""
        if all(ch in "0123456789+-=()ni" for ch in inner):
            return inner.translate(SUPERSCRIPT_MAP)
        return f"^({inner})"

    # Subscripts _{...} or _x
    def _sub(match: re.Match[str]) -> str:
        inner = match.group(1) or match.group(2) or ""
        if all(ch in "0123456789+-=()inajkxy" for ch in inner):
            return inner.translate(SUBSCRIPT_MAP)
        return f"_({inner})"

    s = re.sub(r"\^(?:\{([^{}]+)\}|([0-9ni]))", _sup, s)
    s = re.sub(r"_(?:\{([^{}]+)\}|([0-9inajkxy]))", _sub, s)
    s = s.replace("{", "").replace("}", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _make_diagnostic(
    code_id: str,
    message: str,
    lines: list[str],
    line: int = 1,
    column: int = 1,
    end_line: int | None = None,
    end_column: int | None = None,
    suggestion: str = "",
    fixable: bool = False,
) -> CompilerDiagnostic:
    rule_meta = COMPILER_RULES[code_id]
    safe_line = max(1, min(line, len(lines))) if lines else 1
    src_line = lines[safe_line - 1] if lines and 1 <= safe_line <= len(lines) else ""
    safe_col = max(1, column)
    span = max(1, (end_column - safe_col) if (end_column and end_line == line and end_column > safe_col) else 1)
    pointer = (" " * (safe_col - 1)) + ("^" * min(span, max(1, len(src_line) - safe_col + 1, 1)))
    return CompilerDiagnostic(
        code=code_id,
        severity=rule_meta["severity"],
        phase=rule_meta["phase"],
        title=rule_meta["title"],
        message=message,
        line=safe_line,
        column=safe_col,
        end_line=end_line or safe_line,
        end_column=end_column or (safe_col + span),
        source_line=src_line,
        pointer=pointer,
        suggestion=suggestion or rule_meta["rule"],
        fixable=fixable,
    )


def _extract_header_metadata(code: str) -> tuple[str, str]:
    title = ""
    description = ""
    for raw_line in code.splitlines()[:15]:
        stripped = raw_line.strip()
        if not stripped.startswith("#"):
            continue
        m_title = re.match(r"^#\s*title\s*:\s*(.+)$", stripped, re.IGNORECASE)
        if m_title and not title:
            title = m_title.group(1).strip()
        m_desc = re.match(r"^#\s*description\s*:\s*(.+)$", stripped, re.IGNORECASE)
        if m_desc and not description:
            description = m_desc.group(1).strip()
    return title, description


def _collect_assigned_names(target: ast.AST) -> set[str]:
    names: set[str] = set()
    if isinstance(target, ast.Name):
        names.add(target.id)
    elif isinstance(target, (ast.Tuple, ast.List)):
        for elt in target.elts:
            names.update(_collect_assigned_names(elt))
    elif isinstance(target, ast.Starred):
        names.update(_collect_assigned_names(target.value))
    return names


def _function_bound_names(fn: ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda) -> set[str]:
    """Return every name bound in a function's local scope (Python scoping semantics).

    Includes all parameter kinds and any name bound in the body via assignment, augmented
    assignment, ``for``/``with`` targets, walrus, comprehension targets, ``except ... as``,
    imports, ``global``/``nonlocal`` and nested ``def``/``class`` names. Nested function and
    lambda bodies are not descended into (they own their scope).
    """
    names: set[str] = set()
    args = fn.args
    for a in [*args.posonlyargs, *args.args, *args.kwonlyargs]:
        names.add(a.arg)
    if args.vararg:
        names.add(args.vararg.arg)
    if args.kwarg:
        names.add(args.kwarg.arg)
    if isinstance(fn, ast.Lambda):
        return names
    stack: list[ast.AST] = list(fn.body)
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
            continue
        if isinstance(node, ast.Lambda):
            continue
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names.add(node.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                names.add((alias.asname or alias.name).split(".")[0])
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            names.update(node.names)
        stack.extend(ast.iter_child_nodes(node))
    return names


def _inject_css_color_aliases(code: str, tree: ast.Module) -> tuple[str, list[tuple[int, int, str, str]]]:
    """Bind used-but-undefined CSS color names on the manim import line (preserves line numbers)."""
    if not CSS_COLOR_ALIASES:
        return code, []
    user_bound: set[str] = set()
    first_use: dict[str, tuple[int, int]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Store):
                user_bound.add(node.id)
            elif node.id in CSS_COLOR_ALIASES:
                pos = (node.lineno, node.col_offset + 1)
                if node.id not in first_use or pos < first_use[node.id]:
                    first_use[node.id] = pos
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            user_bound.add(node.name)
        elif isinstance(node, ast.arg):
            user_bound.add(node.arg)
    needed = sorted(n for n in first_use if n not in user_bound)
    if not needed:
        return code, []

    anchor: ast.stmt | None = None
    star_import = False
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and (stmt.module or "").split(".")[0] == "manim":
            anchor = stmt
            star_import = star_import or any(a.name == "*" for a in stmt.names)
        elif isinstance(stmt, ast.Import) and any(a.name.split(".")[0] == "manim" for a in stmt.names):
            anchor = anchor or stmt
    if anchor is None or getattr(anchor, "end_lineno", None) is None:
        return code, []

    defs = "; ".join(
        f'{n} = ManimColor("{CSS_COLOR_ALIASES[n]}")' if star_import else f'{n} = "{CSS_COLOR_ALIASES[n]}"'
        for n in needed
    )
    src_lines = code.splitlines(keepends=True)
    idx = anchor.end_lineno - 1
    line = src_lines[idx]
    nl = "\n" if line.endswith("\n") else ""
    body = line[:-1] if nl else line
    # end_col_offset is a UTF-8 byte offset; convert to character offset
    end_col = len(body.encode("utf-8")[: anchor.end_col_offset].decode("utf-8", errors="ignore"))
    src_lines[idx] = f"{body[:end_col]}; {defs}{body[end_col:]}{nl}"
    report = [(first_use[n][0], first_use[n][1], n, CSS_COLOR_ALIASES[n]) for n in needed]
    return "".join(src_lines), report


def _extract_numeric_value(node: ast.AST) -> float | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        inner = _extract_numeric_value(node.operand)
        return -inner if inner is not None else None
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.UAdd):
        return _extract_numeric_value(node.operand)
    return None


class _LegacyManimGLTransformer(ast.NodeTransformer):
    """Transpiles legacy ManimGL function calls and symbols into modern Manim Community equivalents."""

    def __init__(self) -> None:
        self.transpiled_nodes: list[tuple[int, int, str, str]] = []

    def visit_Call(self, node: ast.Call) -> ast.AST:
        self.generic_visit(node)
        if isinstance(node.func, ast.Name):
            old_name = node.func.id
            if old_name in LEGACY_MANIMGL_REPLACEMENTS:
                new_name, _ = LEGACY_MANIMGL_REPLACEMENTS[old_name]
                if new_name and new_name != old_name:
                    # ManimGL TextMobject("a", "b") accepted multiple string args; Manim CE Text("ab") takes one
                    if old_name == "TextMobject" and len(node.args) > 1:
                        if all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in node.args):
                            joined = " ".join(a.value for a in node.args)  # type: ignore[attr-defined]
                            node.args = [ast.Constant(value=joined)]
                    node.func.id = new_name
                    self.transpiled_nodes.append((
                        getattr(node, "lineno", 1),
                        getattr(node, "col_offset", 0) + 1,
                        old_name,
                        new_name,
                    ))
        return node


class _LatexFallbackTransformer(ast.NodeTransformer):
    """Lowers MathTex(...) and Tex(...) into Unicode Text(...) when system LaTeX is absent."""

    def __init__(self) -> None:
        self.lowered_nodes: list[tuple[int, int, str, str]] = []

    def visit_Call(self, node: ast.Call) -> ast.AST:
        self.generic_visit(node)
        if isinstance(node.func, ast.Name) and node.func.id in {"MathTex", "Tex"}:
            orig_name = node.func.id
            converted_parts: list[ast.expr] = []
            can_lower = True
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    converted_parts.append(ast.Constant(value=latex_to_unicode_math(arg.value)))
                else:
                    can_lower = False
                    break
            if can_lower and converted_parts:
                if len(converted_parts) == 1:
                    new_arg = converted_parts[0]
                else:
                    joined = " ".join(
                        p.value for p in converted_parts if isinstance(p, ast.Constant) and isinstance(p.value, str)
                    )
                    new_arg = ast.Constant(value=joined)

                allowed_kw = {"color", "font_size", "fill_opacity", "stroke_width", "stroke_color", "weight", "slant"}
                new_keywords = [kw for kw in node.keywords if kw.arg in allowed_kw]
                has_font_size = any(kw.arg == "font_size" for kw in new_keywords)
                if not has_font_size:
                    new_keywords.append(ast.keyword(arg="font_size", value=ast.Constant(value=36)))

                new_call = ast.Call(
                    func=ast.Name(id="Text", ctx=ast.Load()),
                    args=[new_arg],
                    keywords=new_keywords,
                )
                ast.copy_location(new_call, node)
                self.lowered_nodes.append(
                    (
                        getattr(node, "lineno", 1),
                        getattr(node, "col_offset", 0) + 1,
                        orig_name,
                        getattr(new_arg, "value", ""),
                    )
                )
                return new_call
        return node


def analyze_manim_source(
    code: str,
    target_scene: str | None = None,
    quality: str = "low",
) -> CompilationResult:
    """Run Phases 1, 2, and 3 of the strict Manim compiler."""
    t0 = time.perf_counter()
    lines = code.splitlines()
    title, description = _extract_header_metadata(code)
    diagnostics: list[CompilerDiagnostic] = []
    symbols: list[SymbolEntry] = []
    timeline: list[TimelineBeat] = []
    stages: list[CompilationStageMetric] = []

    # -------------------------------------------------------------------------
    # PHASE 1: Lexical & Strict Python AST Parsing
    # -------------------------------------------------------------------------
    p1_start = time.perf_counter()
    if not code or not code.strip():
        diagnostics.append(
            _make_diagnostic(
                "MC003",
                "Compilation unit is empty. Expected `from manim import *` and a `Scene` subclass.",
                lines=[""],
                line=1,
                column=1,
                suggestion="Add `from manim import *` and define a `class MainScene(Scene):`.",
                fixable=True,
            )
        )
        p1_ms = (time.perf_counter() - p1_start) * 1000.0
        stages.append(
            CompilationStageMetric(
                id="lexical_ast",
                name="Phase 1 · Lexical & AST Parser",
                status="failed",
                duration_ms=round(p1_ms, 2),
                detail="Empty source buffer.",
            )
        )
        return CompilationResult(
            ok=False,
            status="failed",
            scene_name=None,
            available_scenes=[],
            title=title or "Untitled Scene",
            description=description,
            quality=quality,
            diagnostics=diagnostics,
            stages=stages,
            total_duration_ms=(time.perf_counter() - t0) * 1000.0,
        )

    try:
        tree = ast.parse(code, filename="<manim_unit.py>", mode="exec")
    except SyntaxError as exc:
        p1_ms = (time.perf_counter() - p1_start) * 1000.0
        lineno = exc.lineno or 1
        col = exc.offset or 1
        end_lineno = getattr(exc, "end_lineno", None) or lineno
        end_col = getattr(exc, "end_offset", None) or (col + 1)
        diagnostics.append(
            _make_diagnostic(
                "MC001",
                f"{exc.__class__.__name__}: {exc.msg}",
                lines=lines,
                line=lineno,
                column=col,
                end_line=end_lineno,
                end_column=end_col,
                suggestion="Fix the Python syntax or indentation error at the highlighted token.",
                fixable=False,
            )
        )
        stages.append(
            CompilationStageMetric(
                id="lexical_ast",
                name="Phase 1 · Lexical & AST Parser",
                status="failed",
                duration_ms=round(p1_ms, 2),
                detail=f"SyntaxError at line {lineno}, column {col}.",
            )
        )
        return CompilationResult(
            ok=False,
            status="failed",
            scene_name=None,
            available_scenes=[],
            title=title or "Untitled Scene",
            description=description,
            quality=quality,
            diagnostics=diagnostics,
            stages=stages,
            total_duration_ms=(time.perf_counter() - t0) * 1000.0,
        )

    total_ast_nodes = sum(1 for _ in ast.walk(tree))
    p1_ms = (time.perf_counter() - p1_start) * 1000.0
    stages.append(
        CompilationStageMetric(
            id="lexical_ast",
            name="Phase 1 · Lexical & AST Parser",
            status="passed",
            duration_ms=round(p1_ms, 2),
            detail=f"Parsed {total_ast_nodes} AST nodes across {len(lines)} lines.",
        )
    )

    # -------------------------------------------------------------------------
    # PHASE 2: Strict Semantic & Sandbox Verification
    # -------------------------------------------------------------------------
    p2_start = time.perf_counter()
    has_manim_import = False
    module_scope_names: set[str] = set(KNOWN_MANIM_GLOBALS) | set(CSS_COLOR_ALIASES)
    scene_classes: list[ast.ClassDef] = []

    # 2.1 Top-level & recursive Sandbox + Import inspection
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                bound_name = alias.asname or root_mod
                module_scope_names.add(bound_name)
                if root_mod == "manim":
                    has_manim_import = True
                    symbols.append(
                        SymbolEntry(
                            name=bound_name,
                            kind="import",
                            type_name="module:manim",
                            line=node.lineno,
                            column=node.col_offset + 1,
                            scope="module",
                            details=f"import {alias.name}",
                        )
                    )
                elif root_mod in FORBIDDEN_MODULES:
                    diagnostics.append(
                        _make_diagnostic(
                            "MC002",
                            f"Importing restricted module `{alias.name}` is forbidden by the compiler sandbox.",
                            lines=lines,
                            line=node.lineno,
                            column=node.col_offset + 1,
                            end_line=getattr(node, "end_lineno", node.lineno),
                            end_column=(getattr(node, "end_col_offset", node.col_offset + len(alias.name)) or 0) + 1,
                            suggestion=f"Remove `import {alias.name}`. Only mathematical and Manim modules (`manim`, `math`, `numpy`, `random`, `itertools`, `functools`) are permitted.",
                            fixable=True,
                        )
                    )
                else:
                    symbols.append(
                        SymbolEntry(
                            name=bound_name,
                            kind="import",
                            type_name=f"module:{root_mod}",
                            line=node.lineno,
                            column=node.col_offset + 1,
                            scope="module",
                            details=f"import {alias.name}",
                        )
                    )
        elif isinstance(node, ast.ImportFrom):
            mod_name = node.module or ""
            root_mod = mod_name.split(".")[0]
            if root_mod == "manim":
                has_manim_import = True
                for alias in node.names:
                    bound = alias.asname or alias.name
                    module_scope_names.add(bound)
                symbols.append(
                    SymbolEntry(
                        name="manim.*",
                        kind="import",
                        type_name="module:manim",
                        line=node.lineno,
                        column=node.col_offset + 1,
                        scope="module",
                        details=f"from {mod_name} import {', '.join(a.name for a in node.names)}",
                    )
                )
            elif root_mod in FORBIDDEN_MODULES:
                diagnostics.append(
                    _make_diagnostic(
                        "MC002",
                        f"Importing from restricted module `{mod_name}` is forbidden by the compiler sandbox.",
                        lines=lines,
                        line=node.lineno,
                        column=node.col_offset + 1,
                        end_line=getattr(node, "end_lineno", node.lineno),
                        end_column=(getattr(node, "end_col_offset", node.col_offset + len(mod_name)) or 0) + 1,
                        suggestion=f"Remove `from {mod_name} import ...`.",
                        fixable=True,
                    )
                )
            else:
                for alias in node.names:
                    bound = alias.asname or alias.name
                    if bound == "*" and root_mod in WILDCARD_MODULE_EXPORTS:
                        module_scope_names.update(WILDCARD_MODULE_EXPORTS[root_mod])
                    else:
                        module_scope_names.add(bound)
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                diagnostics.append(
                    _make_diagnostic(
                        "MC002",
                        f"Call to restricted builtin `{node.func.id}(...)` is forbidden in strict compiler mode.",
                        lines=lines,
                        line=node.lineno,
                        column=node.col_offset + 1,
                        end_line=getattr(node, "end_lineno", node.lineno),
                        end_column=(getattr(node, "end_col_offset", node.col_offset + len(node.func.id)) or 0) + 1,
                        suggestion=f"Remove `{node.func.id}(...)`.",
                        fixable=False,
                    )
                )
            elif isinstance(node.func, ast.Name) and node.func.id in LEGACY_MANIMGL_REPLACEMENTS:
                repl, hint = LEGACY_MANIMGL_REPLACEMENTS[node.func.id]
                if repl != node.func.id:
                    diagnostics.append(
                        _make_diagnostic(
                            "MC007",
                            f"Legacy ManimGL symbol `{node.func.id}` is not supported in Manim Community.",
                            lines=lines,
                            line=node.func.lineno,
                            column=node.func.col_offset + 1,
                            end_line=getattr(node.func, "end_lineno", node.func.lineno),
                            end_column=(getattr(node.func, "end_col_offset", node.func.col_offset + len(node.func.id)) or 0) + 1,
                            suggestion=hint,
                            fixable=True,
                        )
                    )

    if not has_manim_import:
        diagnostics.append(
            _make_diagnostic(
                "MC003",
                "Missing Manim import directive (`from manim import *`).",
                lines=lines,
                line=1,
                column=1,
                suggestion="Prepend `from manim import *` at the top of the file.",
                fixable=True,
            )
        )

    # Collect all module-level bound names (including inside top-level if/try/for/with blocks)
    mod_stack: list[ast.AST] = list(tree.body)
    while mod_stack:
        mnode = mod_stack.pop()
        if isinstance(mnode, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            module_scope_names.add(mnode.name)
            continue
        if isinstance(mnode, ast.Lambda):
            continue
        if isinstance(mnode, ast.Name) and isinstance(mnode.ctx, (ast.Store, ast.Del)):
            module_scope_names.add(mnode.id)
        elif isinstance(mnode, ast.ExceptHandler) and mnode.name:
            module_scope_names.add(mnode.name)
        mod_stack.extend(ast.iter_child_nodes(mnode))

    # Collect top-level definitions and Scene classes (including transitive Scene inheritance)
    all_classes_by_name: dict[str, ast.ClassDef] = {
        stmt.name: stmt for stmt in tree.body if isinstance(stmt, ast.ClassDef)
    }
    known_scene_bases: set[str] = set(VALID_SCENE_BASES)
    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            module_scope_names.add(stmt.name)
            symbols.append(
                SymbolEntry(
                    name=stmt.name,
                    kind="function",
                    type_name="def",
                    line=stmt.lineno,
                    column=stmt.col_offset + 1,
                    scope="module",
                    details=f"({', '.join(a.arg for a in stmt.args.args)})",
                )
            )
        elif isinstance(stmt, ast.Assign):
            for t in stmt.targets:
                for n in _collect_assigned_names(t):
                    module_scope_names.add(n)
        elif isinstance(stmt, ast.AnnAssign):
            for n in _collect_assigned_names(stmt.target):
                module_scope_names.add(n)
        elif isinstance(stmt, ast.ClassDef):
            module_scope_names.add(stmt.name)
            base_names: list[str] = []
            for b in stmt.bases:
                if isinstance(b, ast.Name):
                    base_names.append(b.id)
                elif isinstance(b, ast.Attribute):
                    base_names.append(b.attr)
            if any(b in known_scene_bases for b in base_names):
                known_scene_bases.add(stmt.name)
                scene_classes.append(stmt)
                symbols.append(
                    SymbolEntry(
                        name=stmt.name,
                        kind="scene_class",
                        type_name=", ".join(base_names),
                        line=stmt.lineno,
                        column=stmt.col_offset + 1,
                        scope="module",
                        details=f"class {stmt.name}({', '.join(base_names)})",
                    )
                )

    available_scenes = [cls.name for cls in scene_classes]
    selected_scene_node: ast.ClassDef | None = None

    if not scene_classes:
        diagnostics.append(
            _make_diagnostic(
                "MC004",
                "No valid `Scene` subclass found. Expected a class inheriting from `Scene`, `ThreeDScene`, `MovingCameraScene`, `LinearTransformationScene`, `VectorScene`, or `ZoomedScene`.",
                lines=lines,
                line=1,
                column=1,
                suggestion="Wrap your animation statements inside `class MainScene(Scene): def construct(self): ...`.",
                fixable=True,
            )
        )
    else:
        if target_scene and target_scene in available_scenes:
            selected_scene_node = next(c for c in scene_classes if c.name == target_scene)
        else:
            selected_scene_node = scene_classes[0]

    selected_scene_name = selected_scene_node.name if selected_scene_node else None
    if not title and selected_scene_name:
        title = selected_scene_name

    # Validate selected Scene class structure and construct() body
    construct_node: ast.FunctionDef | ast.AsyncFunctionDef | None = None
    if selected_scene_node is not None:
        class_methods: set[str] = set()
        class_method_nodes: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}

        # Collect inherited methods/attributes from user base classes in MRO order (base -> derived)
        mro_classes: list[ast.ClassDef] = []
        _seen_cls: set[str] = set()

        def _collect_ancestors(cnode: ast.ClassDef) -> None:
            if cnode.name in _seen_cls:
                return
            _seen_cls.add(cnode.name)
            for b in cnode.bases:
                bname = b.id if isinstance(b, ast.Name) else (b.attr if isinstance(b, ast.Attribute) else "")
                if bname in all_classes_by_name:
                    _collect_ancestors(all_classes_by_name[bname])
            mro_classes.append(cnode)

        _collect_ancestors(selected_scene_node)

        for cls_item in mro_classes:
            for item in cls_item.body:
                if isinstance(item, ast.Assign):
                    for t in item.targets:
                        for n in _collect_assigned_names(t):
                            class_methods.add(n)
                        if cls_item is selected_scene_node and isinstance(t, ast.Name) and t.id == "CONFIG":
                            diagnostics.append(
                                _make_diagnostic(
                                    "MC007",
                                    "Legacy ManimGL `CONFIG = {...}` dictionary is unsupported in Manim Community.",
                                    lines=lines,
                                    line=item.lineno,
                                    column=item.col_offset + 1,
                                    suggestion="Initialize scene attributes directly inside `def construct(self):` or `def __init__(self, **kwargs):`.",
                                    fixable=False,
                                )
                            )
                elif isinstance(item, ast.AnnAssign):
                    for n in _collect_assigned_names(item.target):
                        class_methods.add(n)
                elif isinstance(item, ast.ClassDef):
                    class_methods.add(item.name)
                elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    class_methods.add(item.name)
                    class_method_nodes[item.name] = item
                    if item.name == "construct":
                        construct_node = item

        if construct_node is None:
            diagnostics.append(
                _make_diagnostic(
                    "MC005",
                    f"Scene class `{selected_scene_node.name}` does not define a `def construct(self):` entrypoint.",
                    lines=lines,
                    line=selected_scene_node.lineno,
                    column=selected_scene_node.col_offset + 1,
                    suggestion=f"Add `def construct(self):` inside `class {selected_scene_node.name}`.",
                    fixable=True,
                )
            )
        else:
            if isinstance(construct_node, ast.AsyncFunctionDef):
                diagnostics.append(
                    _make_diagnostic(
                        "MC005",
                        "`construct(self)` must be a synchronous `def` method, not `async def`.",
                        lines=lines,
                        line=construct_node.lineno,
                        column=construct_node.col_offset + 1,
                        suggestion="Change `async def construct(self):` to `def construct(self):`.",
                        fixable=True,
                    )
                )
            args = construct_node.args.args
            if not args or args[0].arg != "self":
                diagnostics.append(
                    _make_diagnostic(
                        "MC006",
                        "`def construct(...)` must declare `self` as its first positional parameter.",
                        lines=lines,
                        line=construct_node.lineno,
                        column=construct_node.col_offset + 1,
                        suggestion="Change signature to `def construct(self):`.",
                        fixable=True,
                    )
                )

            # Inspect statements inside construct(self) for symbols, timeline beats, and unresolved names
            local_scope: set[str] = set(module_scope_names) | class_methods
            for a in [*construct_node.args.posonlyargs, *construct_node.args.args, *construct_node.args.kwonlyargs]:
                local_scope.add(a.arg)
            if construct_node.args.vararg:
                local_scope.add(construct_node.args.vararg.arg)
            if construct_node.args.kwarg:
                local_scope.add(construct_node.args.kwarg.arg)

            current_time = 0.0
            beat_index = 0
            # Closures (nested def / lambda) resolve enclosing names at call time, so they may
            # reference any name bound anywhere in construct(), even if assigned later.
            construct_all_bound: set[str] = _function_bound_names(construct_node)

            def _scan_expr_for_unresolved(expr: ast.AST, allowed_scope: set[str]) -> None:
                if isinstance(expr, ast.NamedExpr):
                    _scan_expr_for_unresolved(expr.value, allowed_scope)
                    for var_name in _collect_assigned_names(expr.target):
                        allowed_scope.add(var_name)
                        local_scope.add(var_name)
                    return
                if isinstance(expr, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for deco in expr.decorator_list:
                        _scan_expr_for_unresolved(deco, allowed_scope)
                    for default in [*expr.args.defaults, *[d for d in expr.args.kw_defaults if d is not None]]:
                        _scan_expr_for_unresolved(default, allowed_scope)
                    fn_scope = set(allowed_scope) | construct_all_bound | {expr.name} | _function_bound_names(expr)
                    for sub in expr.body:
                        _scan_expr_for_unresolved(sub, fn_scope)
                    return
                if isinstance(expr, ast.ClassDef):
                    for base in [*expr.bases, *expr.decorator_list]:
                        _scan_expr_for_unresolved(base, allowed_scope)
                    cls_scope = set(allowed_scope) | {expr.name}
                    for sub in expr.body:
                        _scan_expr_for_unresolved(sub, cls_scope)
                    return
                if isinstance(expr, ast.Lambda):
                    for default in [*expr.args.defaults, *[d for d in expr.args.kw_defaults if d is not None]]:
                        _scan_expr_for_unresolved(default, allowed_scope)
                    lam_scope = set(allowed_scope) | construct_all_bound | _function_bound_names(expr)
                    _scan_expr_for_unresolved(expr.body, lam_scope)
                    return
                if isinstance(expr, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
                    comp_scope = set(allowed_scope)
                    for gen in expr.generators:
                        _scan_expr_for_unresolved(gen.iter, comp_scope)
                        comp_scope.update(_collect_assigned_names(gen.target))
                        for if_clause in gen.ifs:
                            _scan_expr_for_unresolved(if_clause, comp_scope)
                    _scan_expr_for_unresolved(expr.elt, comp_scope)
                    return
                if isinstance(expr, ast.DictComp):
                    comp_scope = set(allowed_scope)
                    for gen in expr.generators:
                        _scan_expr_for_unresolved(gen.iter, comp_scope)
                        comp_scope.update(_collect_assigned_names(gen.target))
                        for if_clause in gen.ifs:
                            _scan_expr_for_unresolved(if_clause, comp_scope)
                    _scan_expr_for_unresolved(expr.key, comp_scope)
                    _scan_expr_for_unresolved(expr.value, comp_scope)
                    return
                if isinstance(expr, ast.Name) and isinstance(expr.ctx, ast.Load):
                    if expr.id not in allowed_scope and expr.id not in LEGACY_MANIMGL_REPLACEMENTS:
                        diagnostics.append(
                            _make_diagnostic(
                                "MC009",
                                f"Unresolved identifier `{expr.id}` in `{selected_scene_node.name}.construct`.",
                                lines=lines,
                                line=expr.lineno,
                                column=expr.col_offset + 1,
                                end_line=getattr(expr, "end_lineno", expr.lineno),
                                end_column=(getattr(expr, "end_col_offset", expr.col_offset + len(expr.id)) or 0) + 1,
                                suggestion=f"Define `{expr.id}` before line {expr.lineno} or verify spelling against Manim Mobjects/Animations.",
                                fixable=False,
                            )
                        )
                    return
                for child in ast.iter_child_nodes(expr):
                    _scan_expr_for_unresolved(child, allowed_scope)

            visited_helpers: set[str] = set()

            def _walk_statements(stmts: list[ast.stmt]) -> None:
                nonlocal current_time, beat_index
                for st in stmts:
                    if isinstance(st, ast.Assign):
                        _scan_expr_for_unresolved(st.value, local_scope)
                        inferred_type = "variable"
                        inferred_kind = "variable"
                        details_str = ast.unparse(st.value)[:80] if hasattr(ast, "unparse") else ""
                        if isinstance(st.value, ast.Call):
                            func_node = st.value.func
                            while isinstance(func_node, ast.Attribute) and isinstance(func_node.value, ast.Call):
                                func_node = func_node.value.func
                            if isinstance(func_node, ast.Name):
                                cname = func_node.id
                                if cname in KNOWN_MOBJECT_TYPES:
                                    inferred_kind = "mobject"
                                    inferred_type = cname
                                elif cname in KNOWN_ANIMATION_TYPES:
                                    inferred_kind = "animation"
                                    inferred_type = cname
                                else:
                                    inferred_type = f"{cname}(...)"
                            elif isinstance(func_node, ast.Attribute):
                                inferred_kind = "mobject"
                                inferred_type = f".{func_node.attr}(...)"
                        for tgt in st.targets:
                            for var_name in _collect_assigned_names(tgt):
                                local_scope.add(var_name)
                                symbols.append(
                                    SymbolEntry(
                                        name=var_name,
                                        kind=inferred_kind,
                                        type_name=inferred_type,
                                        line=st.lineno,
                                        column=st.col_offset + 1,
                                        scope=f"{selected_scene_node.name}.construct",
                                        details=details_str,
                                    )
                                )
                    elif isinstance(st, ast.AnnAssign):
                        if st.value:
                            _scan_expr_for_unresolved(st.value, local_scope)
                        for var_name in _collect_assigned_names(st.target):
                            local_scope.add(var_name)
                    elif isinstance(st, ast.AugAssign):
                        _scan_expr_for_unresolved(st.target, local_scope)
                        _scan_expr_for_unresolved(st.value, local_scope)
                    elif isinstance(st, (ast.For, ast.AsyncFor)):
                        _scan_expr_for_unresolved(st.iter, local_scope)
                        for var_name in _collect_assigned_names(st.target):
                            local_scope.add(var_name)
                        _walk_statements(st.body)
                        _walk_statements(st.orelse)
                    elif isinstance(st, ast.While):
                        _scan_expr_for_unresolved(st.test, local_scope)
                        _walk_statements(st.body)
                        _walk_statements(st.orelse)
                    elif isinstance(st, ast.If):
                        _scan_expr_for_unresolved(st.test, local_scope)
                        _walk_statements(st.body)
                        _walk_statements(st.orelse)
                    elif isinstance(st, (ast.With, ast.AsyncWith)):
                        for item in st.items:
                            _scan_expr_for_unresolved(item.context_expr, local_scope)
                            if item.optional_vars:
                                for var_name in _collect_assigned_names(item.optional_vars):
                                    local_scope.add(var_name)
                        _walk_statements(st.body)
                    elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        local_scope.add(st.name)
                        _scan_expr_for_unresolved(st, local_scope)
                    elif isinstance(st, ast.Try) or type(st).__name__ == "TryStar":
                        _walk_statements(st.body)
                        for handler in st.handlers:
                            if handler.type is not None:
                                _scan_expr_for_unresolved(handler.type, local_scope)
                            if handler.name:
                                local_scope.add(handler.name)
                            _walk_statements(handler.body)
                        _walk_statements(st.orelse)
                        _walk_statements(st.finalbody)
                    elif hasattr(ast, "Match") and isinstance(st, ast.Match):
                        _scan_expr_for_unresolved(st.subject, local_scope)
                        for case in st.cases:
                            for pnode in ast.walk(case.pattern):
                                if hasattr(ast, "MatchAs") and isinstance(pnode, ast.MatchAs) and pnode.name:
                                    local_scope.add(pnode.name)
                                elif hasattr(ast, "MatchStar") and isinstance(pnode, ast.MatchStar) and pnode.name:
                                    local_scope.add(pnode.name)
                                elif hasattr(ast, "MatchMapping") and isinstance(pnode, ast.MatchMapping) and pnode.rest:
                                    local_scope.add(pnode.rest)
                            if case.guard:
                                _scan_expr_for_unresolved(case.guard, local_scope)
                            _walk_statements(case.body)
                    elif isinstance(st, (ast.Import, ast.ImportFrom)):
                        for alias in st.names:
                            local_scope.add((alias.asname or alias.name).split(".")[0])
                    elif isinstance(st, (ast.Global, ast.Nonlocal)):
                        local_scope.update(st.names)
                    elif isinstance(st, ast.Expr) and isinstance(st.value, ast.Call):
                        call = st.value
                        _scan_expr_for_unresolved(call, local_scope)
                        if (
                            isinstance(call.func, ast.Attribute)
                            and isinstance(call.func.value, ast.Name)
                            and call.func.value.id == "self"
                        ):
                            method_name = call.func.attr
                            line_start = st.lineno
                            line_end = getattr(st, "end_lineno", st.lineno) or st.lineno
                            snippet = "\n".join(lines[line_start - 1 : line_end]).strip()

                            if method_name == "play":
                                if not call.args:
                                    diagnostics.append(
                                        _make_diagnostic(
                                            "MC008",
                                            "`self.play()` called with zero arguments. At least one Animation is required.",
                                            lines=lines,
                                            line=st.lineno,
                                            column=st.col_offset + 1,
                                            end_line=line_end,
                                            suggestion="Pass an animation such as `self.play(Create(mobject))` or replace with `self.wait(1)`.",
                                            fixable=True,
                                        )
                                    )
                                run_time = 1.0
                                for kw in call.keywords:
                                    if kw.arg == "run_time":
                                        val = _extract_numeric_value(kw.value)
                                        if val is not None:
                                            if val <= 0:
                                                diagnostics.append(
                                                    _make_diagnostic(
                                                        "MC008",
                                                        f"Invalid `run_time={val}` in `self.play()`. Duration must be > 0 seconds.",
                                                        lines=lines,
                                                        line=kw.lineno if hasattr(kw, "lineno") else st.lineno,
                                                        column=(getattr(kw, "col_offset", st.col_offset) or 0) + 1,
                                                        suggestion="Set `run_time` to a positive value (> 0).",
                                                        fixable=True,
                                                    )
                                                )
                                            else:
                                                run_time = val
                                anim_names: list[str] = []
                                target_names: list[str] = []
                                for arg in call.args:
                                    if isinstance(arg, ast.Call) and isinstance(arg.func, ast.Name):
                                        anim_names.append(arg.func.id)
                                        if arg.args and isinstance(arg.args[0], ast.Name):
                                            target_names.append(arg.args[0].id)
                                    elif isinstance(arg, ast.Starred):
                                        anim_names.append("*animations")
                                    else:
                                        anim_names.append(ast.unparse(arg)[:32] if hasattr(ast, "unparse") else "Animation")
                                beat_index += 1
                                start_t = round(current_time, 2)
                                end_t = round(current_time + run_time, 2)
                                current_time = end_t
                                timeline.append(
                                    TimelineBeat(
                                        index=beat_index,
                                        kind="play",
                                        label=f"play({', '.join(anim_names[:2])})",
                                        code_snippet=snippet,
                                        line_start=line_start,
                                        line_end=line_end,
                                        start_time=start_t,
                                        duration=round(run_time, 2),
                                        end_time=end_t,
                                        animations=anim_names,
                                        targets=target_names,
                                    )
                                )
                            elif method_name == "wait":
                                wait_dur = 1.0
                                if call.args:
                                    val = _extract_numeric_value(call.args[0])
                                    if val is not None:
                                        if val <= 0:
                                            diagnostics.append(
                                                _make_diagnostic(
                                                    "MC008",
                                                    f"Invalid wait duration `{val}` in `self.wait()`. Duration must be > 0 seconds.",
                                                    lines=lines,
                                                    line=st.lineno,
                                                    column=st.col_offset + 1,
                                                    suggestion="Use a positive duration such as `self.wait(1.0)`.",
                                                    fixable=True,
                                                )
                                            )
                                        else:
                                            wait_dur = val
                                beat_index += 1
                                start_t = round(current_time, 2)
                                end_t = round(current_time + wait_dur, 2)
                                current_time = end_t
                                timeline.append(
                                    TimelineBeat(
                                        index=beat_index,
                                        kind="wait",
                                        label=f"wait({wait_dur}s)",
                                        code_snippet=snippet,
                                        line_start=line_start,
                                        line_end=line_end,
                                        start_time=start_t,
                                        duration=round(wait_dur, 2),
                                        end_time=end_t,
                                        animations=["Wait"],
                                        targets=[],
                                    )
                                )
                            elif method_name in {
                                "add",
                                "add_fixed_in_frame_mobjects",
                                "add_Fixed_orientation_mobjects",
                                "add_foreground_mobject",
                                "add_foreground_mobjects",
                                "add_background_mobject",
                                "add_transformable_mobject",
                                "add_vector",
                                "next_section",
                            }:
                                added = [
                                    ast.unparse(a)[:24] if hasattr(ast, "unparse") else "mobject"
                                    for a in call.args
                                ]
                                beat_index += 1
                                timeline.append(
                                    TimelineBeat(
                                        index=beat_index,
                                        kind="add",
                                        label=f"{method_name}({', '.join(added[:2])})",
                                        code_snippet=snippet,
                                        line_start=line_start,
                                        line_end=line_end,
                                        start_time=round(current_time, 2),
                                        duration=0.0,
                                        end_time=round(current_time, 2),
                                        animations=[method_name],
                                        targets=added,
                                    )
                                )
                            elif method_name in {
                                "move_camera",
                                "set_camera_orientation",
                                "begin_ambient_camera_rotation",
                                "stop_ambient_camera_rotation",
                                "apply_matrix",
                                "apply_transposed_matrix",
                                "apply_inverse",
                                "apply_nonlinear_transformation",
                                "apply_complex_function",
                                "apply_function",
                            }:
                                cam_dur = 1.0 if method_name not in {"set_camera_orientation", "stop_ambient_camera_rotation"} else 0.0
                                for kw in call.keywords:
                                    if kw.arg == "run_time":
                                        val = _extract_numeric_value(kw.value)
                                        if val and val > 0:
                                            cam_dur = val
                                beat_index += 1
                                start_t = round(current_time, 2)
                                end_t = round(current_time + cam_dur, 2)
                                current_time = end_t
                                timeline.append(
                                    TimelineBeat(
                                        index=beat_index,
                                        kind="camera",
                                        label=f"{method_name}()",
                                        code_snippet=snippet,
                                        line_start=line_start,
                                        line_end=line_end,
                                        start_time=start_t,
                                        duration=round(cam_dur, 2),
                                        end_time=end_t,
                                        animations=[method_name],
                                        targets=["camera"],
                                    )
                                )
                            elif method_name in class_method_nodes and method_name not in visited_helpers:
                                visited_helpers.add(method_name)
                                helper_fn = class_method_nodes[method_name]
                                saved_bound = set(construct_all_bound)
                                construct_all_bound.update(_function_bound_names(helper_fn))
                                for h_arg in [*helper_fn.args.posonlyargs, *helper_fn.args.args, *helper_fn.args.kwonlyargs]:
                                    local_scope.add(h_arg.arg)
                                _walk_statements(helper_fn.body)
                                construct_all_bound.clear()
                                construct_all_bound.update(saved_bound)
                    else:
                        _scan_expr_for_unresolved(st, local_scope)

            _walk_statements(construct_node.body)

            if not timeline:
                diagnostics.append(
                    _make_diagnostic(
                        "MC010",
                        f"`{selected_scene_node.name}.construct(self)` contains no `self.play()`, `self.wait()`, or `self.add()` calls.",
                        lines=lines,
                        line=construct_node.lineno,
                        column=construct_node.col_offset + 1,
                        suggestion="Add at least one `self.play(Create(...))` and `self.wait(1)` call so Manim emits video frames.",
                        fixable=True,
                    )
                )

    has_errors = any(d.severity == "error" for d in diagnostics)
    p2_ms = (time.perf_counter() - p2_start) * 1000.0
    stages.append(
        CompilationStageMetric(
            id="semantic_sandbox",
            name="Phase 2 · Strict Semantic & Sandbox Verifier",
            status="failed" if has_errors else "passed",
            duration_ms=round(p2_ms, 2),
            detail=(
                f"Found {sum(1 for d in diagnostics if d.severity == 'error')} error(s) in semantic/sandbox verification."
                if has_errors
                else f"Verified sandbox policy, Scene `{selected_scene_name}`, and {len(symbols)} symbols."
            ),
        )
    )

    # -------------------------------------------------------------------------
    # PHASE 3: IR Lowering & Source Execution Timeline
    # -------------------------------------------------------------------------
    p3_start = time.perf_counter()
    lowered_code = code
    if not has_errors:
        # 3.0 Auto-prepend Manim import if omitted (seamless compatibility)
        if not has_manim_import:
            lowered_code = "from manim import *\n\n" + lowered_code
            try:
                tree = ast.parse(lowered_code)
            except Exception:
                pass

        # 3.1 Transpile legacy ManimGL symbols to modern Manim Community (only when legacy symbols exist)
        if any(leg != mod and leg in lowered_code for leg, (mod, _) in LEGACY_MANIMGL_REPLACEMENTS.items()):
            try:
                legacy_transformer = _LegacyManimGLTransformer()
                cur_tree = ast.parse(lowered_code)
                transpiled_tree = legacy_transformer.visit(cur_tree)
                ast.fix_missing_locations(transpiled_tree)
                if legacy_transformer.transpiled_nodes:
                    lowered_code = ast.unparse(transpiled_tree)
                    tree = ast.parse(lowered_code)
            except Exception:
                pass

        # 3.2 Bind CSS color aliases if present
        lowered_code, color_reports = _inject_css_color_aliases(lowered_code, tree)
        for ln, col, color_name, hex_value in color_reports:
            diagnostics.append(
                _make_diagnostic(
                    "MC013",
                    f"`{color_name}` is not exported by Manim Community; bound to exact CSS color `ManimColor(\"{hex_value}\")`.",
                    lines=lines,
                    line=ln,
                    column=col,
                    end_line=ln,
                    end_column=col + len(color_name),
                    suggestion=f"Use a native Manim color (e.g. `TEAL`, `BLUE`, `PURE_CYAN`) or define `{color_name} = \"{hex_value}\"` explicitly.",
                    fixable=True,
                )
            )
        if not has_system_latex():
            transformer = _LatexFallbackTransformer()
            lowered_tree = transformer.visit(ast.parse(lowered_code))
            ast.fix_missing_locations(lowered_tree)
            if transformer.lowered_nodes:
                lowered_code = ast.unparse(lowered_tree)
                for ln, col, orig_fn, uni_txt in transformer.lowered_nodes:
                    diagnostics.append(
                        _make_diagnostic(
                            "MC011",
                            f"`{orig_fn}` lowered to Unicode Mathematical `Text(\"{uni_txt}\")` because system `latex`/`dvisvgm` is not installed.",
                            lines=lines,
                            line=ln,
                            column=col,
                            suggestion="Compiler automatically transpiled LaTeX math symbols to Unicode so rendering succeeds without TeX Live.",
                            fixable=False,
                        )
                    )

    p3_ms = (time.perf_counter() - p3_start) * 1000.0
    estimated_seconds = timeline[-1].end_time if timeline else 0.0
    stages.append(
        CompilationStageMetric(
            id="ir_lowering",
            name="Phase 3 · Timeline IR & Symbol Lowering",
            status="failed" if has_errors else ("warning" if any(d.severity == "warning" for d in diagnostics) else "passed"),
            duration_ms=round(p3_ms, 2),
            detail=f"Built {len(timeline)} timeline beat(s) (~{estimated_seconds:.1f}s) and {len(symbols)} symbol table entries.",
        )
    )

    ast_summary = {
        "total_lines": len(lines),
        "ast_nodes": total_ast_nodes,
        "total_ast_nodes": total_ast_nodes,
        "scenes_detected": available_scenes,
        "selected_scene": selected_scene_name,
        "mobject_count": sum(1 for s in symbols if s.kind == "mobject"),
        "animation_beats": len(timeline),
        "estimated_duration_sec": round(estimated_seconds, 2),
        "system_latex_available": has_system_latex(),
    }

    return CompilationResult(
        ok=not has_errors,
        status="checked" if not has_errors else "failed",
        scene_name=selected_scene_name,
        available_scenes=available_scenes,
        title=title or "Untitled Scene",
        description=description,
        quality=quality,
        diagnostics=diagnostics,
        symbols=symbols,
        timeline=timeline,
        stages=stages,
        ast_summary=ast_summary,
        total_duration_ms=(time.perf_counter() - t0) * 1000.0,
        estimated_video_seconds=estimated_seconds,
        lowered_code=lowered_code,
    )


def auto_fix_manim_source(code: str) -> dict[str, Any]:
    """Deterministically repair common strict-compiler errors in Manim source code."""
    initial = analyze_manim_source(code)
    fixed = code
    applied_fixes: list[str] = []

    if not fixed or not fixed.strip():
        fixed = (
            "from manim import *\n\n\n"
            "class AutoFixedScene(Scene):\n"
            "    def construct(self):\n"
            "        circle = Circle(color=BLUE)\n"
            "        self.play(Create(circle))\n"
            "        self.wait(1)\n"
        )
        applied_fixes.append("Generated valid Manim Scene scaffold for empty buffer.")
        post = analyze_manim_source(fixed)
        return {
            "changed": True,
            "fixed_code": fixed,
            "applied_fixes": applied_fixes,
            "analysis": post.to_dict(),
        }

    # 1. Remove forbidden imports (MC002)
    cleaned_lines: list[str] = []
    for ln in fixed.splitlines():
        m_imp = re.match(r"^\s*(?:import|from)\s+([a-zA-Z0-9_]+)", ln)
        if m_imp and m_imp.group(1) in FORBIDDEN_MODULES:
            applied_fixes.append(f"Removed forbidden sandbox import `{ln.strip()}` (MC002).")
            continue
        cleaned_lines.append(ln)
    fixed = "\n".join(cleaned_lines)

    # 2. Replace legacy ManimGL symbols (MC007)
    for legacy, (modern, _) in LEGACY_MANIMGL_REPLACEMENTS.items():
        if legacy != modern and re.search(rf"\b{legacy}\b", fixed):
            fixed = re.sub(rf"\b{legacy}\b", modern, fixed)
            applied_fixes.append(f"Replaced legacy `{legacy}` with `{modern}` (MC007).")

    # 3. Fix async def construct -> def construct & missing self (MC005 / MC006)
    if re.search(r"\basync\s+def\s+construct\b", fixed):
        fixed = re.sub(r"\basync\s+def\s+construct\b", "def construct", fixed)
        applied_fixes.append("Converted `async def construct` to synchronous `def construct` (MC005).")

    if re.search(r"\bdef\s+construct\s*\(\s*\)\s*:", fixed):
        fixed = re.sub(r"\bdef\s+construct\s*\(\s*\)\s*:", "def construct(self):", fixed)
        applied_fixes.append("Added missing `self` parameter to `def construct(self):` (MC006).")

    # 4. Fix empty self.play() (MC008)
    if re.search(r"self\.play\s*\(\s*\)", fixed):
        fixed = re.sub(r"self\.play\s*\(\s*\)", "self.wait(1)", fixed)
        applied_fixes.append("Replaced empty `self.play()` with `self.wait(1)` (MC008).")

    # 5. Fix negative/zero run_time or self.wait(0) (MC008)
    if re.search(r"run_time\s*=\s*-?\d+(?:\.\d+)?", fixed):
        def _fix_rt(m: re.Match[str]) -> str:
            val = float(m.group(1))
            if val <= 0:
                applied_fixes.append(f"Normalized invalid `run_time={val}` to `run_time=1.5` (MC008).")
                return "run_time=1.5"
            return m.group(0)
        fixed = re.sub(r"run_time\s*=\s*(-?\d+(?:\.\d+)?)", _fix_rt, fixed)

    if re.search(r"self\.wait\s*\(\s*(-?\d+(?:\.\d+)?)\s*\)", fixed):
        def _fix_wait(m: re.Match[str]) -> str:
            val = float(m.group(1))
            if val <= 0:
                applied_fixes.append(f"Normalized invalid `self.wait({val})` to `self.wait(1.0)` (MC008).")
                return "self.wait(1.0)"
            return m.group(0)
        fixed = re.sub(r"self\.wait\s*\(\s*(-?\d+(?:\.\d+)?)\s*\)", _fix_wait, fixed)

    # 6. Ensure `from manim import *` (MC003)
    if not re.search(r"^\s*(?:from\s+manim\s+import|import\s+manim\b)", fixed, re.MULTILINE):
        fixed = "from manim import *\n\n" + fixed.lstrip()
        applied_fixes.append("Added missing `from manim import *` directive (MC003).")

    # 7. Check if Scene subclass or construct() is still missing (MC004 / MC005)
    recheck = analyze_manim_source(fixed)
    codes = {d.code for d in recheck.diagnostics}
    if "MC004" in codes:
        body_lines: list[str] = []
        header_lines: list[str] = []
        for ln in fixed.splitlines():
            if re.match(r"^\s*(?:#|from\s+manim|import\s+)", ln):
                header_lines.append(ln)
            elif ln.strip():
                body_lines.append("        " + ln.strip())
        if not body_lines:
            body_lines = [
                "        circle = Circle(color=BLUE)",
                "        self.play(Create(circle))",
                "        self.wait(1)",
            ]
        elif not any("self.play" in b or "self.wait" in b or "self.add" in b for b in body_lines):
            body_lines.append("        self.wait(1)")
        fixed = (
            "\n".join(header_lines)
            + "\n\n\nclass AutoWrappedScene(Scene):\n    def construct(self):\n"
            + "\n".join(body_lines)
            + "\n"
        )
        applied_fixes.append("Wrapped loose statements inside `class AutoWrappedScene(Scene): def construct(self):` (MC004).")
    elif "MC005" in codes and recheck.scene_name:
        fixed = fixed.rstrip() + "\n    def construct(self):\n        circle = Circle(color=BLUE)\n        self.play(Create(circle))\n        self.wait(1)\n"
        applied_fixes.append(f"Added `def construct(self):` entrypoint to `{recheck.scene_name}` (MC005).")

    final_analysis = analyze_manim_source(fixed)
    return {
        "changed": bool(fixed != code),
        "fixed_code": fixed,
        "applied_fixes": applied_fixes,
        "initial_diagnostics_count": len(initial.diagnostics),
        "analysis": final_analysis.to_dict(),
    }
