"""Manim Strict Compiler Studio package."""

from .analyzer import analyze_manim_source, auto_fix_manim_source
from .diagnostics import (
    CompilerDiagnostic,
    CompilationResult,
    CompilationStageMetric,
    SymbolEntry,
    TimelineBeat,
)
from .renderer import compile_and_render
from .templates import MANIM_TEMPLATES, get_template_by_id

__all__ = [
    "CompilerDiagnostic",
    "CompilationResult",
    "CompilationStageMetric",
    "SymbolEntry",
    "TimelineBeat",
    "analyze_manim_source",
    "auto_fix_manim_source",
    "compile_and_render",
    "MANIM_TEMPLATES",
    "get_template_by_id",
]
