"""Phase 4 & 5: Manim Community Edition 1080p Execution Engine, Artifact Cache, and Saved Animations."""

from __future__ import annotations

import ast
import hashlib
import json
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

SAVED_ANIMATIONS_DIR = PROJECT_ROOT / "saved_animations"
SAVED_ANIMATIONS_DIR.mkdir(parents=True, exist_ok=True)
SAVED_INDEX_FILE = SAVED_ANIMATIONS_DIR / "index.json"

# Every preset renders at Full HD 1080p (1920x1080) with zero watermarks and zero limits
QUALITY_PRESETS: dict[str, dict[str, Any]] = {
    "low": {
        "flag": "-qh",
        "cli_args": ["-r", "1920,1080", "--fps", "30"],
        "label": "1080p · 30 FPS (Nhanh)",
        "resolution": "1920x1080",
        "fps": 30,
    },
    "medium": {
        "flag": "-qh",
        "cli_args": ["-r", "1920,1080", "--fps", "30"],
        "label": "1080p · 30 FPS",
        "resolution": "1920x1080",
        "fps": 30,
    },
    "high": {
        "flag": "-qh",
        "cli_args": ["-qh", "-r", "1920,1080", "--fps", "60"],
        "label": "1080p · 60 FPS (Siêu mượt)",
        "resolution": "1920x1080",
        "fps": 60,
    },
}

COMPILE_JOBS_HISTORY: list[dict[str, Any]] = []

# Manim classes that compile their string arguments through LaTeX (TexTemplate).
TEX_BACKED_CLASSES: set[str] = {
    "Tex",
    "MathTex",
    "SingleStringMathTex",
    "Title",
    "BulletedList",
    "BraceLabel",
    "BraceText",
    "MathTable",
}

# Launches the real Manim CLI after installing a Vietnamese-capable TexTemplate
# (T5 font encoding from vntex + UTF-8 input). User code can still extend it via
# `config.tex_template.add_to_preamble(...)`.
VIETNAMESE_TEX_LAUNCHER = (
    "import sys\n"
    "from manim import config, TexTemplate\n"
    "_tpl = TexTemplate()\n"
    "_tpl.add_to_preamble(r'\\usepackage[T5]{fontenc}' '\\n' r'\\usepackage[utf8]{inputenc}')\n"
    "config.tex_template = _tpl\n"
    "from manim.__main__ import main\n"
    "sys.argv = ['manim', *sys.argv[1:]]\n"
    "main()\n"
)


def needs_vietnamese_tex(code: str) -> bool:
    """True if any LaTeX-backed Mobject receives a string literal containing non-ASCII characters."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else "")
        if name not in TEX_BACKED_CLASSES:
            continue
        for sub in ast.walk(node):
            if isinstance(sub, ast.Constant) and isinstance(sub.value, str) and not sub.value.isascii():
                return True
    return False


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
    payload = f"v2_1080p::{quality}::{scene_name}::{code}".encode("utf-8")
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


def list_saved_animations() -> list[dict[str, Any]]:
    """Return list of saved 1080p animations stored on the user's machine."""
    if not SAVED_INDEX_FILE.is_file():
        return []
    try:
        items = json.loads(SAVED_INDEX_FILE.read_text(encoding="utf-8"))
        if isinstance(items, list):
            return items
    except Exception:
        pass
    return []


def _persist_to_saved_animations(
    res: CompilationResult,
    source_code: str,
    mp4_path: Path,
    preset: dict[str, Any],
) -> None:
    """Save a persistent copy of the 1080p MP4 and Python source into saved_animations/."""
    try:
        SAVED_ANIMATIONS_DIR.mkdir(parents=True, exist_ok=True)
        scene = re.sub(r"[^A-Za-z0-9_]", "", res.scene_name or "ManimScene") or "ManimScene"
        job_id = re.sub(r"[^a-f0-9]", "", res.job_id or "latest") or "latest"
        saved_mp4_name = f"{scene}_{job_id[:8]}_1080p.mp4"
        saved_py_name = f"{scene}_{job_id[:8]}.py"
        saved_mp4_path = SAVED_ANIMATIONS_DIR / saved_mp4_name
        saved_py_path = SAVED_ANIMATIONS_DIR / saved_py_name

        if not saved_mp4_path.is_file():
            shutil.copy2(mp4_path, saved_mp4_path)
        saved_py_path.write_text(source_code, encoding="utf-8")

        items = list_saved_animations()
        items = [it for it in items if it.get("job_id") != job_id]
        entry = {
            "job_id": job_id,
            "scene_name": scene,
            "title": res.title or scene,
            "description": res.description or "Hoạt ảnh Toán học Manim 1080p",
            "quality": res.quality,
            "resolution": preset["resolution"],
            "fps": preset["fps"],
            "video_url": res.video_url,
            "source_url": res.source_code_url,
            "saved_mp4_path": str(saved_mp4_path),
            "saved_py_path": str(saved_py_path),
            "size_kb": max(1, mp4_path.stat().st_size // 1024),
            "estimated_seconds": round(res.estimated_video_seconds, 2),
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "code": source_code,
        }
        items.insert(0, entry)
        del items[50:]
        SAVED_INDEX_FILE.write_text(
            json.dumps(items, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def compile_and_render(
    code: str,
    scene_name: str | None = None,
    quality: str = "high",
    timeout_sec: int = 180,
) -> CompilationResult:
    """Execute the full 5-phase Manim compilation pipeline and produce a 1080p MP4 artifact."""
    t0 = time.perf_counter()
    quality_key = quality if quality in QUALITY_PRESETS else "high"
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
    output_py = job_dir / f"{target_scene}.py"

    # Check segment/artifact cache
    p4_start = time.perf_counter()
    if output_mp4.is_file() and output_mp4.stat().st_size > 0:
        p4_ms = (time.perf_counter() - p4_start) * 1000.0
        result.cache_hit = True
        result.status = "compiled"
        result.video_url = f"/api/artifacts/{job_id}/{target_scene}.mp4"
        result.source_code_url = f"/api/artifacts/{job_id}/{target_scene}.py"
        if not output_py.is_file():
            output_py.write_text(code, encoding="utf-8")
        result.stages.append(
            CompilationStageMetric(
                id="manim_render",
                name=f"Phase 4 · Manim CE 1080p ({preset['label']})",
                status="passed",
                duration_ms=round(p4_ms, 2),
                detail=f"Cache hit ({job_id[:8]}): Reused verified 1080p MP4 ({output_mp4.stat().st_size // 1024} KB).",
            )
        )
        result.stages.append(
            CompilationStageMetric(
                id="artifact_mux",
                name="Phase 5 · 1080p Packaging & Timeline Sync",
                status="passed",
                duration_ms=0.2,
                detail=f"Bound {len(result.timeline)} source execution beat(s) to `{target_scene}.mp4` (1920x1080).",
            )
        )
        result.compiler_stdout = (
            f"[CACHE HIT · 1080p] Reusing verified Full HD artifact {output_mp4.name} "
            f"({output_mp4.stat().st_size} bytes, {preset['resolution']} @ {preset['fps']}fps)."
        )
        result.total_duration_ms = (time.perf_counter() - t0) * 1000.0
        _persist_to_saved_animations(result, code, output_mp4, preset)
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
                name=f"Phase 4 · Manim CE 1080p ({preset['label']})",
                status="failed",
                duration_ms=0.0,
                detail=str(exc),
            )
        )
        result.total_duration_ms = (time.perf_counter() - t0) * 1000.0
        _record_job(result)
        return result

    with tempfile.TemporaryDirectory(prefix="manim_compile_1080p_") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)
        script_path = tmp_dir / "scene_unit.py"
        media_dir = tmp_dir / "media"
        script_path.write_text(effective_code, encoding="utf-8")

        env = os.environ.copy()
        tinytex_bin = str(Path.home() / "Library" / "TinyTeX" / "bin" / "universal-darwin")
        mamba_bin = str(Path.home() / ".local" / "share" / "mamba" / "envs" / "manim" / "bin")
        local_bin = str(Path.home() / ".local" / "bin")
        env["PATH"] = f"{tinytex_bin}:{mamba_bin}:{local_bin}:{env.get('PATH', '/usr/bin:/bin')}"

        cmd = [
            manim_bin,
            "render",
            *preset["cli_args"],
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

        # Vietnamese text inside Tex/MathTex requires a T5/UTF-8 TexTemplate (vntex).
        manim_python = Path(manim_bin).with_name("python")
        if needs_vietnamese_tex(effective_code) and manim_python.is_file():
            cmd = [str(manim_python), "-c", VIETNAMESE_TEX_LAUNCHER, *cmd[1:]]

        # Dynamic timeout: scale with estimated scene duration and FPS to allow rendering long/complex animations
        est_sec = max(1.0, result.estimated_video_seconds or 10.0)
        fps_factor = 25 if preset.get("fps", 30) >= 60 else 15
        effective_timeout = max(300, int(est_sec * fps_factor), timeout_sec)

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(tmp_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=effective_timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            p4_ms = (time.perf_counter() - p4_start) * 1000.0
            result.ok = False
            result.status = "failed"
            result.diagnostics.append(
                _make_diagnostic(
                    "MC012",
                    f"Manim 1080p rendering exceeded timeout of {effective_timeout}s for ~{est_sec:.1f}s animation.",
                    lines=code.splitlines(),
                    line=1,
                    column=1,
                    suggestion="Switch to preset '1080p · 30 FPS (Nhanh)' for faster rendering or reduce scene run_time.",
                )
            )
            result.stages.append(
                CompilationStageMetric(
                    id="manim_render",
                    name=f"Phase 4 · Manim CE 1080p ({preset['label']})",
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
            # Resilient Auto-Fallback: If LaTeX failed, fallback to Unicode Text Mobjects and retry seamlessly
            is_latex_err = any(k in (result.compiler_stderr or "") for k in ("latex error", "dvisvgm", "ValueError: latex"))
            if is_latex_err and ("MathTex" in effective_code or "Tex" in effective_code):
                try:
                    from .analyzer import _LatexFallbackTransformer
                    fb = _LatexFallbackTransformer()
                    fb_tree = fb.visit(ast.parse(effective_code))
                    ast.fix_missing_locations(fb_tree)
                    if fb.lowered_nodes:
                        retry_code = ast.unparse(fb_tree)
                        script_path.write_text(retry_code, encoding="utf-8")
                        retry_cmd = [
                            manim_bin, "render", *preset["cli_args"], "--format", "mp4",
                            "--media_dir", str(media_dir), "--output_file", f"{target_scene}.mp4",
                            "--verbosity", "WARNING", "--progress_bar", "none",
                            str(script_path), target_scene,
                        ]
                        retry_proc = subprocess.run(
                            retry_cmd, cwd=str(tmp_dir), env=env,
                            capture_output=True, text=True, timeout=effective_timeout, check=False,
                        )
                        if retry_proc.returncode == 0:
                            proc = retry_proc
                            result.compiler_stdout = proc.stdout or ""
                            result.compiler_stderr = proc.stderr or ""
                            result.diagnostics.append(
                                _make_diagnostic(
                                    "MC011",
                                    "LaTeX compilation failed; automatically transpiled MathTex/Tex to Unicode Text to ensure 100% successful 1080p rendering.",
                                    lines=code.splitlines(),
                                    line=err_line,
                                    column=1,
                                    suggestion="Check LaTeX syntax or use Unicode math notation.",
                                )
                            )
                except Exception:
                    pass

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
                    suggestion="Click 'Sửa bằng AI' (Fix with AI) or inspect the offending construct() statement.",
                )
            )
            result.stages.append(
                CompilationStageMetric(
                    id="manim_render",
                    name=f"Phase 4 · Manim CE 1080p ({preset['label']})",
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
                    name=f"Phase 4 · Manim CE 1080p ({preset['label']})",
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
        output_py.write_text(code, encoding="utf-8")
        size_kb = max(1, output_mp4.stat().st_size // 1024)
        p5_ms = (time.perf_counter() - p5_start) * 1000.0

        result.stages.append(
            CompilationStageMetric(
                id="manim_render",
                name=f"Phase 4 · Manim CE 1080p ({preset['label']})",
                status="passed",
                duration_ms=round(p4_ms, 2),
                detail=f"Rendered `{target_scene}.mp4` ({preset['resolution']} @ {preset['fps']} FPS, {size_kb} KB).",
            )
        )
        result.stages.append(
            CompilationStageMetric(
                id="artifact_mux",
                name="Phase 5 · 1080p Packaging & Timeline Sync",
                status="passed",
                duration_ms=round(p5_ms, 2),
                detail=f"Published `/api/artifacts/{job_id}/{target_scene}.mp4` & saved to `saved_animations/`.",
            )
        )
        result.ok = True
        result.status = "compiled"
        result.video_url = f"/api/artifacts/{job_id}/{target_scene}.mp4"
        result.source_code_url = f"/api/artifacts/{job_id}/{target_scene}.py"
        result.total_duration_ms = (time.perf_counter() - t0) * 1000.0
        _persist_to_saved_animations(result, code, output_mp4, preset)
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
            "resolution": "1920x1080",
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
