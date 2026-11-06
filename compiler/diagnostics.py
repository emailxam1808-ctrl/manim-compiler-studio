"""Strict compiler diagnostic codes, data structures, and rules for Manim."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


COMPILER_RULES: dict[str, dict[str, str]] = {
    "MC001": {
        "severity": "error",
        "phase": "lexical_ast",
        "title": "Python Syntax / Indentation Error",
        "rule": "Source code must be syntactically valid Python 3.12 grammar.",
    },
    "MC002": {
        "severity": "error",
        "phase": "semantic_sandbox",
        "title": "Sandbox Security Violation",
        "rule": "System/network modules and dynamic execution primitives (os, sys, subprocess, socket, shutil, open, eval, exec, __import__) are strictly prohibited.",
    },
    "MC003": {
        "severity": "warning",
        "phase": "semantic_sandbox",
        "title": "Missing Manim Import Directive",
        "rule": "Every Manim compilation unit should import Manim; the compiler automatically prepends `from manim import *` if omitted.",
    },
    "MC004": {
        "severity": "error",
        "phase": "semantic_sandbox",
        "title": "Missing Scene Subclass Declaration",
        "rule": "At least one class must inherit from a valid Manim Scene base (`Scene`, `ThreeDScene`, `MovingCameraScene`, `LinearTransformationScene`, `VectorScene`, `ZoomedScene`).",
    },
    "MC005": {
        "severity": "error",
        "phase": "semantic_sandbox",
        "title": "Invalid or Missing construct() Entrypoint",
        "rule": "Each Scene class must define a synchronous `def construct(self):` method as its deterministic animation entrypoint.",
    },
    "MC006": {
        "severity": "error",
        "phase": "semantic_sandbox",
        "title": "Malformed construct() Signature",
        "rule": "The `construct` method must accept `self` as its first positional parameter.",
    },
    "MC007": {
        "severity": "warning",
        "phase": "semantic_sandbox",
        "title": "Deprecated ManimGL / Legacy API Symbol",
        "rule": "Legacy ManimGL symbols (`ShowCreation`, `TextMobject`, `TexMobject`, `CONFIG`) are automatically transpiled to Manim Community equivalents.",
    },
    "MC008": {
        "severity": "error",
        "phase": "semantic_sandbox",
        "title": "Invalid Animation / Timeline Invocation",
        "rule": "`self.play()` requires at least one animation or mobject method argument, and `run_time` / `self.wait()` durations must be strictly in (0, 60] seconds.",
    },
    "MC009": {
        "severity": "error",
        "phase": "semantic_sandbox",
        "title": "Unresolved Identifier in Scene Scope",
        "rule": "All referenced variables, Mobjects, and Animations inside `construct(self)` must be defined in scope or imported from Manim/math/numpy.",
    },
    "MC010": {
        "severity": "warning",
        "phase": "ir_lowering",
        "title": "Empty Animation Timeline",
        "rule": "`construct(self)` contains no `self.play()`, `self.wait()`, or `self.add()` calls; the scene will not emit playable frames.",
    },
    "MC011": {
        "severity": "warning",
        "phase": "ir_lowering",
        "title": "LaTeX Compiler Lowering Notice",
        "rule": "When a system TeX distribution (`latex`/`dvisvgm`) is absent, `MathTex`/`Tex` nodes are automatically lowered to Unicode Mathematical Text Mobjects.",
    },
    "MC012": {
        "severity": "error",
        "phase": "manim_runtime",
        "title": "Manim Runtime Execution Error",
        "rule": "Code must execute without runtime exceptions inside the Manim Community rendering engine.",
    },
    "MC013": {
        "severity": "warning",
        "phase": "ir_lowering",
        "title": "Non-Manim Color Constant Resolved",
        "rule": "Color names such as `CYAN`, `MAGENTA`, `LIME` are CSS/web colors that Manim Community does not export; the compiler binds them to their exact CSS hex values on the import line (line numbers preserved).",
    },
}


@dataclass
class CompilerDiagnostic:
    code: str
    severity: str  # "error" | "warning" | "info"
    phase: str
    title: str
    message: str
    line: int
    column: int
    end_line: int | None = None
    end_column: int | None = None
    source_line: str = ""
    pointer: str = ""
    suggestion: str = ""
    fixable: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SymbolEntry:
    name: str
    kind: str  # "scene_class" | "mobject" | "animation" | "variable" | "function" | "import"
    type_name: str
    line: int
    column: int
    scope: str
    details: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TimelineBeat:
    index: int
    kind: str  # "play" | "wait" | "add" | "camera"
    label: str
    code_snippet: str
    line_start: int
    line_end: int
    start_time: float
    duration: float
    end_time: float
    animations: list[str] = field(default_factory=list)
    targets: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CompilationStageMetric:
    id: str
    name: str
    status: str  # "passed" | "warning" | "failed" | "skipped"
    duration_ms: float
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CompilationResult:
    ok: bool
    status: str  # "compiled" | "checked" | "failed"
    scene_name: str | None
    available_scenes: list[str]
    title: str
    description: str
    quality: str
    diagnostics: list[CompilerDiagnostic] = field(default_factory=list)
    symbols: list[SymbolEntry] = field(default_factory=list)
    timeline: list[TimelineBeat] = field(default_factory=list)
    stages: list[CompilationStageMetric] = field(default_factory=list)
    ast_summary: dict[str, Any] = field(default_factory=dict)
    video_url: str | None = None
    source_code_url: str | None = None
    job_id: str | None = None
    cache_hit: bool = False
    total_duration_ms: float = 0.0
    estimated_video_seconds: float = 0.0
    compiler_stdout: str = ""
    compiler_stderr: str = ""
    lowered_code: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "status": self.status,
            "scene_name": self.scene_name,
            "available_scenes": self.available_scenes,
            "title": self.title,
            "description": self.description,
            "quality": self.quality,
            "diagnostics": [d.to_dict() for d in self.diagnostics],
            "symbols": [s.to_dict() for s in self.symbols],
            "timeline": [t.to_dict() for t in self.timeline],
            "stages": [s.to_dict() for s in self.stages],
            "ast_summary": self.ast_summary,
            "video_url": self.video_url,
            "source_code_url": self.source_code_url,
            "job_id": self.job_id,
            "cache_hit": self.cache_hit,
            "total_duration_ms": round(self.total_duration_ms, 2),
            "estimated_video_seconds": round(self.estimated_video_seconds, 2),
            "compiler_stdout": self.compiler_stdout,
            "compiler_stderr": self.compiler_stderr,
            "lowered_code": self.lowered_code,
        }
