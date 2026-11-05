"""Phase 4 & 5: Manim Community Edition Execution Engine, Artifact Cache, and Job Ledger."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from .analyzer import _make_diagnostic, analyze_manim_source
from .diagnostics import (
    CompilationResult,
    CompilationStageMetric,
    CompilerDiagnostic,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = PROJECT_ROOT / ".manim_builds"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

QUALITY_PRESETS: dict[str, dict[str, Any]] = {
    "low": {
        "flag": "-ql",
        "label": "Low · 480p 15 FPS",
        "resolution": "854x480",
        "fps": 15,
    },
    "medium": {
        "flag": "-qm",
        "label": "Medium · 720p 30 FPS",
        "resolution": "1280x720",
        "fps": 30,
    },
    "high": {
        "flag": "-qh",
        "label": "High · 1080p 60 FPS",
        "resolution": "1920x1080",
        "fps": 60,
    },
}

COMPILE_JOBS_HISTORY: list[dict[str, Any]] = []


def resolve_manim_executable() -> str:
    """Locate the installed Manim CE executable."""
    candidates = [
        os.environ.get("MANIM_EXECUTABLE", ""),
        str(Path.home() / ".local" / "share" / "mamba" / "envs" / "manim" / "bin" / "manim"),
        str(Path.home() / ".local" / "bin" / "manim"),
        shutil.which("manim") or "",
    ]
    for candidate in candidates:
        if candidate and os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    raise FileNotFoundError("Manim executable not found on system.")


def _compute_job_id(code: str, scene_name: str, quality: str) -> str:
    payload = f"v1::{quality}::{scene_name}::{code}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


def _extract_runtime_error_line(stderr_text: str, script_name: str = "scene_unit.py") -> tuple[int, str]:
    """Extract line number and exception summary from a Manim Python traceback."""
    lines = stderr_text.splitlines()
    matched_line = 1
    for line in reversed(lines):
        if script_name in line:
            m = re.search(r"line\s+(\d+)", line)
            if m:
                matched_line = int(m.group(1))
                break
    exc_summary = "Runtime execution failed inside Manim."
    for line in reversed(lines):
        stripped = line.strip()
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*(?:Error|Exception)\s*:", stripped):
            exc_summary = stripped
            break
    return matched_line, exc_summary


def compile_and_render(
    code: str,
    scene_name: str | None = None,
    quality: str = "low",
    timeout_sec: int = 120,
) -> CompilationResult:
    """Execute the full 5-phase Manim compilation pipeline and produce an MP4 artifact."""
    t0 = time.perf_counter()
    quality_key = quality if quality in QUALITY_PRESETS else "low"
    preset = QUALITY_PRESETS[quality_key]

    # Phases 1, 2, 3: Static & Semantic & IR Lowering
    result = analyze_manim_source(code, target_scene=scene_name, quality=quality_key)
    if not result.ok or not result.scene_name:
        result.total_duration_ms = (time.perf_counter() - t0) * 1000.0
        _record_job(result)
        return result

    target_scene = result.scene_name
    effective_code = result.lowered_code or code
    job_id = _compute_job_id(effective_code, target_scene, quality_key)
    result.job_id = job_id

    job_dir = ARTIFACTS_DIR / job_id
    output_mp4 = job_dir / f"{target_scene}.mp4"

    # Check segment/artifact cache
    p4_start = time.perf_counter()
    if output_mp4.is_file() and output_mp4.stat().st_size > 0:
        p4_ms = (time.perf_counter() - p4_start) * 1000.0
        result.cache_hit = True
        result.status = "compiled"
        result.video_url = f"/api/artifacts/{job_id}/{target_scene}.mp4"
        result.stages.append(
            CompilationStageMetric(
                id="manim_render",
                name=f"Phase 4 · Manim CE Engine ({preset['label']})",
                status="passed",
                duration_ms=round(p4_ms, 2),
                detail=f"Cache hit ({job_id[:8]}): Reused verified MP4 artifact ({output_mp4.stat().st_size // 1024} KB).",
            )
        )
        result.stages.append(
            CompilationStageMetric(
                id="artifact_mux",
                name="Phase 5 · Artifact Packaging & Timeline Sync",
                status="passed",
                duration_ms=0.2,
                detail=f"Bound {len(result.timeline)} source execution beat(s) to `{target_scene}.mp4`.",
            )
        )
        result.compiler_stdout = f"[CACHE HIT] Reusing verified artifact {output_mp4.name} ({output_mp4.stat().st_size} bytes)."
        result.total_duration_ms = (time.perf_counter() - t0) * 1000.0
        _record_job(result)
        return result

    # Run real Manim Community Edition in an isolated temporary build workspace
    try:
        manim_bin = resolve_manim_executable()
    except FileNotFoundError as exc:
        result.ok = False
        result.status = "failed"
        result.diagnostics.append(
            _make_diagnostic(
                "MC012",
                str(exc),
                lines=code.splitlines(),
                line=1,
                column=1,
            )
        )
        result.stages.append(
            CompilationStageMetric(
                id="manim_render",
                name=f"Phase 4 · Manim CE Engine ({preset['label']})",
                status="failed",
                duration_ms=0.0,
                detail=str(exc),
            )
        )
        result.total_duration_ms = (time.perf_counter() - t0) * 1000.0
        _record_job(result)
        return result

    with tempfile.TemporaryDirectory(prefix="manim_compile_") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        script_path = tmp_dir / "scene_unit.py"
        media_dir = tmp_dir / "media"
        script_path.write_text(effective_code, encoding="utf-8")

        env = os.environ.copy()
        mamba_bin = str(Path.home() / ".local" / "share" / "mamba" / "envs" / "manim" / "bin")
        local_bin = str(Path.home() / ".local" / "bin")
        env["PATH"] = f"{mamba_bin}:{local_bin}:{env.get('PATH', '/usr/bin:/bin')}"

        cmd = [
            manim_bin,
            "render",
            preset["flag"],
            "--format",
            "mp4",
            "--media_dir",
            str(media_dir),
            "--output_file",
            f"{target_scene}.mp4",
            "--verbosity",
            "WARNING",
            "--progress_bar",
            "none",
            str(script_path),
            target_scene,
        ]

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(tmp_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                check=False,
            )
        except subprocess.TimeoutExpired:
            p4_ms = (time.perf_counter() - p4_start) * 1000.0
            result.ok = False
            result.status = "failed"
            result.diagnostics.append(
                _make_diagnostic(
                    "MC012",
                    f"Manim rendering exceeded hard timeout of {timeout_sec}s.",
                    lines=code.splitlines(),
                    line=1,
                    column=1,
                    suggestion="Reduce `run_time`, lower quality to `low`, or simplify complex Mobjects.",
                )
            )
            result.stages.append(
                CompilationStageMetric(
                    id="manim_render",
                    name=f"Phase 4 · Manim CE Engine ({preset['label']})",
                    status="failed",
                    duration_ms=round(p4_ms, 2),
                    detail=f"Timed out after {timeout_sec}s.",
                )
            )
            result.total_duration_ms = (time.perf_counter() - t0) * 1000.0
            _record_job(result)
            return result

        p4_ms = (time.perf_counter() - p4_start) * 1000.0
        result.compiler_stdout = proc.stdout or ""
        result.compiler_stderr = proc.stderr or ""

        if proc.returncode != 0:
            err_line, exc_summary = _extract_runtime_error_line(result.compiler_stderr or result.compiler_stdout)
            result.ok = False
            result.status = "failed"
            result.diagnostics.append(
                _make_diagnostic(
                    "MC012",
                    f"Manim Runtime Error: {exc_summary}",
                    lines=code.splitlines(),
                    line=err_line,
                    column=1,
                    suggestion="Inspect the Compiler Output log and fix the offending Manim construct call.",
                )
            )
            result.stages.append(
                CompilationStageMetric(
                    id="manim_render",
                    name=f"Phase 4 · Manim CE Engine ({preset['label']})",
                    status="failed",
                    duration_ms=round(p4_ms, 2),
                    detail=exc_summary[:120],
                )
            )
            result.total_duration_ms = (time.perf_counter() - t0) * 1000.0
            _record_job(result)
            return result

        # Find the rendered MP4 file in media_dir/videos
        mp4_candidates = [
            p
            for p in media_dir.rglob("*.mp4")
            if "partial_movie_files" not in p.parts
        ]
        if not mp4_candidates:
            result.ok = False
            result.status = "failed"
            result.diagnostics.append(
                _make_diagnostic(
                    "MC010",
                    f"Scene `{target_scene}` finished without emitting an MP4 video file.",
                    lines=code.splitlines(),
                    line=1,
                    column=1,
                    suggestion="Ensure `construct(self)` invokes `self.play(...)` or `self.wait(...)`.",
                )
            )
            result.stages.append(
                CompilationStageMetric(
                    id="manim_render",
                    name=f"Phase 4 · Manim CE Engine ({preset['label']})",
                    status="failed",
                    duration_ms=round(p4_ms, 2),
                    detail="No playable MP4 output produced.",
                )
            )
            result.total_duration_ms = (time.perf_counter() - t0) * 1000.0
            _record_job(result)
            return result

        p5_start = time.perf_counter()
        job_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(mp4_candidates[0], output_mp4)
        size_kb = max(1, output_mp4.stat().st_size // 1024)
        p5_ms = (time.perf_counter() - p5_start) * 1000.0

        result.stages.append(
            CompilationStageMetric(
                id="manim_render",
                name=f"Phase 4 · Manim CE Engine ({preset['label']})",
                status="passed",
                duration_ms=round(p4_ms, 2),
                detail=f"Rendered `{target_scene}.mp4` ({preset['resolution']} @ {preset['fps']} FPS, {size_kb} KB).",
            )
        )
        result.stages.append(
            CompilationStageMetric(
                id="artifact_mux",
                name="Phase 5 · Artifact Packaging & Timeline Sync",
                status="passed",
                duration_ms=round(p5_ms, 2),
                detail=f"Published `/api/artifacts/{job_id}/{target_scene}.mp4` with {len(result.timeline)} synchronized timeline beats.",
            )
        )
        result.ok = True
        result.status = "compiled"
        result.video_url = f"/api/artifacts/{job_id}/{target_scene}.mp4"
        result.total_duration_ms = (time.perf_counter() - t0) * 1000.0
        _record_job(result)
        return result


def _record_job(res: CompilationResult) -> None:
    COMPILE_JOBS_HISTORY.insert(
        0,
        {
            "job_id": res.job_id or f"chk_{int(time.time() * 1000)}",
            "scene_name": res.scene_name or "UnknownScene",
            "title": res.title,
            "quality": res.quality,
            "status": res.status,
            "ok": res.ok,
            "cache_hit": res.cache_hit,
            "duration_ms": round(res.total_duration_ms, 2),
            "video_url": res.video_url,
            "diagnostics_count": len(res.diagnostics),
            "errors_count": sum(1 for d in res.diagnostics if d.severity == "error"),
            "warnings_count": sum(1 for d in res.diagnostics if d.severity == "warning"),
            "timestamp": time.time(),
        },
    )
    del COMPILE_JOBS_HISTORY[30:]
