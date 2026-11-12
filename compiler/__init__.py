"""Manim Strict Compiler Studio package."""

from .analyzer import analyze_manim_source, auto_fix_manim_source
from .diagnostics import (
    COMPILER_RULES,
    CompilerDiagnostic,
    CompilationResult,
    CompilationStageMetric,
    SymbolEntry,
    TimelineBeat,
)
from .renderer import (
    SAVED_ANIMATIONS_DIR,
    _canonicalize_code_for_cache,
    compile_and_render,
    find_rendered_mp4,
    get_async_compile_job_status,
    list_saved_animations,
    start_async_compile_job,
)
from .templates import MANIM_TEMPLATES, generate_manim_from_prompt, get_template_by_id

__all__ = [
    "COMPILER_RULES",
    "CompilerDiagnostic",
    "CompilationResult",
    "CompilationStageMetric",
    "SymbolEntry",
    "TimelineBeat",
    "SAVED_ANIMATIONS_DIR",
    "_canonicalize_code_for_cache",
    "analyze_manim_source",
    "auto_fix_manim_source",
    "compile_and_render",
    "find_rendered_mp4",
    "start_async_compile_job",
    "get_async_compile_job_status",
    "list_saved_animations",
    "MANIM_TEMPLATES",
    "get_template_by_id",
    "generate_manim_from_prompt",
]
