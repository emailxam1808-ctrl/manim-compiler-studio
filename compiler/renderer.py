"""Phase 4 & 5: Manim Community Edition 1080p Execution Engine, Artifact Cache, and Saved Animations."""

from __future__ import annotations

import ast
import functools
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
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

_RENDER_CONCURRENCY = 1 if (os.cpu_count() or 2) <= 2 else 2
_RENDER_SEMAPHORE = threading.BoundedSemaphore(_RENDER_CONCURRENCY)


def _terminate_process_group(proc: subprocess.Popen[str]) -> None:
    """Terminate a timed-out Manim subprocess along with any child ffmpeg or TeX workers."""
    try:
        if os.name != "nt":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except ProcessLookupError:
        pass
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def _run_manim_subprocess(
    cmd: list[str],
    cwd: str,
    env: dict[str, str],
    timeout_sec: int | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run Manim under a concurrency limiter; None or <= 0 waits indefinitely until render completes."""
    wait_timeout: int | None = int(timeout_sec) if (timeout_sec is not None and timeout_sec > 0) else None
    with _RENDER_SEMAPHORE:
        win_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            start_new_session=(os.name != "nt"),
            creationflags=win_flags,
        )
        try:
            stdout, stderr = proc.communicate(timeout=wait_timeout)
        except subprocess.TimeoutExpired:
            _terminate_process_group(proc)
            try:
                proc.communicate(timeout=5)
            except Exception:
                proc.wait()
            raise
        except BaseException:
            _terminate_process_group(proc)
            try:
                proc.wait(timeout=2)
            except Exception:
                pass
            raise
        return subprocess.CompletedProcess(cmd, proc.returncode, stdout=stdout, stderr=stderr)

SHARED_TEX_CACHE_DIR = ARTIFACTS_DIR / "_shared_tex_cache"
(SHARED_TEX_CACHE_DIR / "Tex").mkdir(parents=True, exist_ok=True)
(SHARED_TEX_CACHE_DIR / "texts").mkdir(parents=True, exist_ok=True)

SHARED_VIDEOS_CACHE_DIR = ARTIFACTS_DIR / "_shared_videos_cache"
(SHARED_VIDEOS_CACHE_DIR / "partial_movie_files").mkdir(parents=True, exist_ok=True)

SAVED_ANIMATIONS_DIR = PROJECT_ROOT / "saved_animations"
SAVED_ANIMATIONS_DIR.mkdir(parents=True, exist_ok=True)
SAVED_INDEX_FILE = SAVED_ANIMATIONS_DIR / "index.json"

# Fast encoder options shared across all 1080p presets:
# - silent: suppress banner and avoid PyPI update check across all Manim CE versions (0.18+)
COMMON_ENCODER_CLI_ARGS: list[str] = [
    "--silent",
]

# Every preset renders at Full HD 1080p (1920x1080) with zero watermarks and zero limits
QUALITY_PRESETS: dict[str, dict[str, Any]] = {
    "low": {
        "flag": "-qh",
        "cli_args": ["-r", "1920,1080", "--fps", "30", *COMMON_ENCODER_CLI_ARGS],
        "label": "1080p · 30 FPS (Nhanh)",
        "resolution": "1920x1080",
        "fps": 30,
    },
    "medium": {
        "flag": "-qh",
        "cli_args": ["-r", "1920,1080", "--fps", "30", *COMMON_ENCODER_CLI_ARGS],
        "label": "1080p · 30 FPS",
        "resolution": "1920x1080",
        "fps": 30,
    },
    "high": {
        "flag": "-qh",
        "cli_args": ["-qh", "-r", "1920,1080", "--fps", "60", *COMMON_ENCODER_CLI_ARGS],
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

# Launches the real Manim CLI after installing runtime accelerators:
# 1. Vietnamese-capable TexTemplate (T5 font encoding from vntex + UTF-8 input) whenever needed
# 2. Concurrency-safe in-memory + disk TeX SVG cache
# 3. Fast libx264 ultrafast encoding (crf=20)
# 4. DecimalNumber glyph cache & set_value deduplication
# 5. Adaptive downsampling for dense VMobject.set_points_smoothly, set_points_as_corners, and Polygon
# 6. Working & cached Text.set_text(new_text) inside updaters
MANIM_RUNTIME_LAUNCHER = (
    "import os, sys\n"
    "os.environ['MANIM_PLUGINS'] = ''\n"
    "import numpy as np\n"
    "try:\n"
    "    import av\n"
    "    _orig_add_stream = av.container.OutputContainer.add_stream\n"
    "    def _fast_add_stream(self, codec_name, rate=None, **kwargs):\n"
    "        stream = _orig_add_stream(self, codec_name, rate=rate, **kwargs)\n"
    "        if codec_name == 'libx264':\n"
    "            opts = dict(getattr(stream, 'options', None) or {})\n"
    "            opts.setdefault('preset', 'ultrafast')\n"
    "            opts.setdefault('tune', 'fastdecode')\n"
    "            opts.setdefault('threads', '0')\n"
    "            opts.setdefault('crf', '20')\n"
    "            stream.options = opts\n"
    "        return stream\n"
    "    av.container.OutputContainer.add_stream = _fast_add_stream\n"
    "except Exception:\n"
    "    pass\n"
    "from manim import config, TexTemplate\n"
    "import unicodedata as _ud\n"
    "import manim.utils.tex_file_writing as _tfw\n"
    "import manim.mobject.text.tex_mobject as _tm\n"
    "config['no_latex_cleanup'] = True\n"
    "config['log_to_file'] = False\n"
    "try:\n"
    "    config['plugins'] = []\n"
    "except Exception:\n"
    "    pass\n"
    "try:\n"
    "    config['notify_outdated_version'] = False\n"
    "except Exception:\n"
    "    pass\n"
    "try:\n"
    "    config['max_inflight_encoders'] = 4\n"
    "except Exception:\n"
    "    pass\n"
    "_VN_TEX_TEMPLATE = None\n"
    "def _get_vn_tex_template():\n"
    "    global _VN_TEX_TEMPLATE\n"
    "    if _VN_TEX_TEMPLATE is None:\n"
    "        _VN_TEX_TEMPLATE = TexTemplate()\n"
    "        _VN_TEX_TEMPLATE.add_to_preamble(r'\\usepackage[T5]{fontenc}' '\\n' r'\\usepackage[utf8]{inputenc}')\n"
    "    return _VN_TEX_TEMPLATE\n"
    "_orig_tex_to_svg_file = _tfw.tex_to_svg_file\n"
    "_svg_memo = {}\n"
    "def _strip_vn_accents(s):\n"
    "    s = s.replace('đ', 'd').replace('Đ', 'D')\n"
    "    return _ud.normalize('NFKD', s).encode('ascii', 'ignore').decode('ascii')\n"
    "def _fast_tex_to_svg_file(expression, environment=None, tex_template=None):\n"
    "    if not isinstance(expression, str):\n"
    "        expression = str(expression)\n"
    "    use_vn = False\n"
    "    if not expression.isascii():\n"
    "        if tex_template is None or 'T5' not in getattr(tex_template, 'body', ''):\n"
    "            tex_template = _get_vn_tex_template()\n"
    "            use_vn = True\n"
    "    key = (expression, environment, id(tex_template))\n"
    "    cached_svg = _svg_memo.get(key)\n"
    "    if cached_svg is not None and cached_svg.exists():\n"
    "        return cached_svg\n"
    "    try:\n"
    "        svg_file = _orig_tex_to_svg_file(expression, environment=environment, tex_template=tex_template)\n"
    "    except Exception:\n"
    "        if use_vn or not expression.isascii():\n"
    "            ascii_expr = _strip_vn_accents(expression)\n"
    "            svg_file = _orig_tex_to_svg_file(ascii_expr, environment=environment, tex_template=config['tex_template'])\n"
    "        else:\n"
    "            raise\n"
    "    for ext in ('.log', '.aux', '.dvi', '.xdv'):\n"
    "        try:\n"
    "            svg_file.with_suffix(ext).unlink(missing_ok=True)\n"
    "        except Exception:\n"
    "            pass\n"
    "    _svg_memo[key] = svg_file\n"
    "    return svg_file\n"
    "_tfw.tex_to_svg_file = _fast_tex_to_svg_file\n"
    "_tm.tex_to_svg_file = _fast_tex_to_svg_file\n"
    "try:\n"
    "    from manim.mobject.text.numbers import DecimalNumber\n"
    "    _orig_str_to_mob = DecimalNumber._string_to_mob\n"
    "    _GLOBAL_DEC_CACHE = {}\n"
    "    def _fast_string_to_mob(self, string, *args, **kwargs):\n"
    "        key = (string, getattr(self, '_font_size', 48), str(getattr(self, 'color', '')))\n"
    "        cached = _GLOBAL_DEC_CACHE.get(key)\n"
    "        if cached is None:\n"
    "            mob = _orig_str_to_mob(self, string, *args, **kwargs)\n"
    "            if hasattr(mob, 'id_to_vgroup_dict'):\n"
    "                mob.id_to_vgroup_dict = {}\n"
    "            _GLOBAL_DEC_CACHE[key] = mob\n"
    "            cached = mob\n"
    "        return cached.copy()\n"
    "    DecimalNumber._string_to_mob = _fast_string_to_mob\n"
    "    _orig_dec_set_val = DecimalNumber.set_value\n"
    "    def _fast_dec_set_val(self, number, *args, **kwargs):\n"
    "        try:\n"
    "            ndp = getattr(self, 'num_decimal_places', 2)\n"
    "            rounded = round(float(number), ndp)\n"
    "            if getattr(self, '_last_rounded_val', None) == rounded and len(self.submobjects) > 0:\n"
    "                self.number = number\n"
    "                return self\n"
    "            self._last_rounded_val = rounded\n"
    "        except Exception:\n"
    "            pass\n"
    "        return _orig_dec_set_val(self, number, *args, **kwargs)\n"
    "    DecimalNumber.set_value = _fast_dec_set_val\n"
    "except Exception:\n"
    "    pass\n"
    "try:\n"
    "    from manim.mobject.types.vectorized_mobject import VMobject\n"
    "    from manim.mobject.geometry.polygram import Polygon\n"
    "    _orig_set_points_smoothly = VMobject.set_points_smoothly\n"
    "    def _fast_set_points_smoothly(self, points, *args, **kwargs):\n"
    "        pts = np.asarray(points)\n"
    "        if len(pts) > 36:\n"
    "            idx = np.linspace(0, len(pts) - 1, 36).astype(int)\n"
    "            pts = pts[idx]\n"
    "        return _orig_set_points_smoothly(self, pts, *args, **kwargs)\n"
    "    VMobject.set_points_smoothly = _fast_set_points_smoothly\n"
    "    _orig_set_points_as_corners = VMobject.set_points_as_corners\n"
    "    def _fast_set_points_as_corners(self, points, *args, **kwargs):\n"
    "        pts = np.asarray(points)\n"
    "        if len(pts) > 140:\n"
    "            idx = np.linspace(0, len(pts) - 1, 140).astype(int)\n"
    "            pts = pts[idx]\n"
    "        return _orig_set_points_as_corners(self, pts, *args, **kwargs)\n"
    "    VMobject.set_points_as_corners = _fast_set_points_as_corners\n"
    "    _orig_polygon_init = Polygon.__init__\n"
    "    def _fast_polygon_init(self, *vertices, **kwargs):\n"
    "        if len(vertices) > 140:\n"
    "            step = max(1, (len(vertices) - 2) // 136)\n"
    "            vertices = (vertices[0], *vertices[1:-1:step], vertices[-1])\n"
    "        return _orig_polygon_init(self, *vertices, **kwargs)\n"
    "    Polygon.__init__ = _fast_polygon_init\n"
    "except Exception:\n"
    "    pass\n"
    "try:\n"
    "    from manim.mobject.text.text_mobject import Text\n"
    "    def _working_text_set_text(self, new_text):\n"
    "        new_str = str(new_text)\n"
    "        if getattr(self, 'original_text', None) == new_str or getattr(self, 'text', None) == new_str:\n"
    "            return self\n"
    "        try:\n"
    "            cache = getattr(self, '_set_text_cache', None)\n"
    "            if cache is None:\n"
    "                cache = {}\n"
    "                self._set_text_cache = cache\n"
    "            pos = self.get_center().copy()\n"
    "            if new_str not in cache:\n"
    "                replacement = Text(\n"
    "                    new_str,\n"
    "                    font=getattr(self, 'font', ''),\n"
    "                    font_size=getattr(self, 'font_size', 48),\n"
    "                    color=self.get_color(),\n"
    "                    weight=getattr(self, 'weight', 'NORMAL'),\n"
    "                    slant=getattr(self, 'slant', 'NORMAL'),\n"
    "                )\n"
    "                cache[new_str] = replacement.copy()\n"
    "            target = cache[new_str].copy()\n"
    "            target.move_to(pos)\n"
    "            self.become(target)\n"
    "            self.text = new_str\n"
    "            self.original_text = new_str\n"
    "        except Exception:\n"
    "            pass\n"
    "        return self\n"
    "    Text.set_text = _working_text_set_text\n"
    "except Exception:\n"
    "    pass\n"
    "try:\n"
    "    from manim.scene.scene_file_writer import VideoSegmentEncoder\n"
    "    from fractions import Fraction\n"
    "    _orig_write_frame = VideoSegmentEncoder.write_frame\n"
    "    def _fast_write_frame(self, pixels, *, repeat=1):\n"
    "        self._validate_frame(pixels, repeat)\n"
    "        time_base = Fraction(self.spec.frame_rate.denominator, self.spec.frame_rate.numerator)\n"
    "        try:\n"
    "            if repeat == 1:\n"
    "                frame = av.VideoFrame.from_ndarray(pixels, format='rgba')\n"
    "                frame.pts = self._next_pts\n"
    "                frame.time_base = time_base\n"
    "                self._next_pts += 1\n"
    "                for packet in self._stream.encode(frame):\n"
    "                    self._container.mux(packet)\n"
    "            else:\n"
    "                base_frame = av.VideoFrame.from_ndarray(pixels, format='rgba')\n"
    "                base_frame.time_base = time_base\n"
    "                for _ in range(repeat):\n"
    "                    base_frame.pts = self._next_pts\n"
    "                    self._next_pts += 1\n"
    "                    for packet in self._stream.encode(base_frame):\n"
    "                        self._container.mux(packet)\n"
    "        except BaseException as error:\n"
    "            raise self._operation_error('encode', error) from error\n"
    "    VideoSegmentEncoder.write_frame = _fast_write_frame\n"
    "except Exception:\n"
    "    pass\n"
    "try:\n"
    "    import subprocess as _sp\n"
    "    from manim.scene.scene_file_writer import SceneFileWriter as _SFW\n"
    "    _orig_open_pipe = _SFW.open_movie_pipe\n"
    "    def _fast_open_pipe(self, file_path=None):\n"
    "        _orig_popen = _sp.Popen\n"
    "        def _hooked_popen(cmd, *args, **kwargs):\n"
    "            if isinstance(cmd, list) and '-vcodec' in cmd and 'libx264' in cmd:\n"
    "                out_path = cmd[-1]\n"
    "                fast_opts = ['-preset', 'ultrafast', '-tune', 'fastdecode', '-threads', '0', '-crf', '20']\n"
    "                cmd = cmd[:-1] + fast_opts + [out_path]\n"
    "            return _orig_popen(cmd, *args, **kwargs)\n"
    "        _sp.Popen = _hooked_popen\n"
    "        try:\n"
    "            return _orig_open_pipe(self, file_path=file_path)\n"
    "        finally:\n"
    "            _sp.Popen = _orig_popen\n"
    "    _SFW.open_movie_pipe = _fast_open_pipe\n"
    "except Exception:\n"
    "    pass\n"
    "try:\n"
    "    from manim.renderer.cairo_renderer import CairoRenderer as _CR\n"
    "    from manim.scene.scene import Scene as _Sc\n"
    "    _orig_cr_save_static = _CR.save_static_frame_data\n"
    "    def _fast_cr_save_static(self, scene, static_mobjects):\n"
    "        if getattr(self, 'skip_animations', False):\n"
    "            self.static_image = None\n"
    "            return None\n"
    "        return _orig_cr_save_static(self, scene, static_mobjects)\n"
    "    _CR.save_static_frame_data = _fast_cr_save_static\n"
    "    _orig_cr_render = _CR.render\n"
    "    def _fast_cr_render(self, scene, time, moving_mobjects=None):\n"
    "        if getattr(self, 'skip_animations', False):\n"
    "            return\n"
    "        return _orig_cr_render(self, scene, time, moving_mobjects)\n"
    "    _CR.render = _fast_cr_render\n"
    "    _orig_cr_update_frame = _CR.update_frame\n"
    "    def _fast_cr_update_frame(self, scene, mobjects=None, include_submobjects=True, ignore_skipping=True, **kwargs):\n"
    "        if getattr(self, 'skip_animations', False):\n"
    "            return\n"
    "        return _orig_cr_update_frame(self, scene, mobjects=mobjects, include_submobjects=include_submobjects, ignore_skipping=ignore_skipping, **kwargs)\n"
    "    _CR.update_frame = _fast_cr_update_frame\n"
    "    _orig_play_internal = _Sc.play_internal\n"
    "    def _fast_play_internal(self, skip_rendering=False):\n"
    "        if getattr(self.renderer, 'skip_animations', False) and getattr(self, 'stop_condition', None) is None:\n"
    "            self.duration = self.get_run_time(self.animations)\n"
    "            self.update_to_time(self.duration)\n"
    "            for animation in self.animations:\n"
    "                animation.finish()\n"
    "                animation.clean_up_from_scene(self)\n"
    "            self.renderer.static_image = None\n"
    "            return\n"
    "        return _orig_play_internal(self, skip_rendering=skip_rendering)\n"
    "    _Sc.play_internal = _fast_play_internal\n"
    "except Exception:\n"
    "    pass\n"
    "from manim.__main__ import main\n"
    "sys.argv = ['manim', *sys.argv[1:]]\n"
    "main()\n"
)

VIETNAMESE_TEX_LAUNCHER = MANIM_RUNTIME_LAUNCHER


def _is_executable_file(path_str: str) -> bool:
    """Return True if path_str points to a runnable file on Windows or POSIX."""
    if not path_str or not os.path.isfile(path_str):
        return False
    if os.name == "nt":
        return True
    return os.access(path_str, os.X_OK)


@functools.lru_cache(maxsize=4)
def resolve_manim_python(manim_bin: str) -> str:
    """Locate the Python interpreter associated with the Manim executable."""
    manim_path = Path(manim_bin)
    candidates_roots = [manim_path]
    try:
        resolved = manim_path.resolve()
        if resolved != manim_path:
            candidates_roots.append(resolved)
    except Exception:
        pass

    for root in candidates_roots:
        for py_name in ("python.exe", "python", "python3.exe", "python3"):
            sibling = root.with_name(py_name)
            if _is_executable_file(str(sibling)):
                return str(sibling)

    if manim_path.name.lower() in {"python", "python3", "python.exe", "python3.exe"} and _is_executable_file(manim_bin):
        return manim_bin

    try:
        if manim_path.suffix.lower() not in {".exe", ".dll"}:
            with open(manim_bin, "rb") as f:
                first_line = f.readline(512).decode("utf-8", errors="ignore").strip()
            if first_line.startswith("#!"):
                shebang = first_line[2:].strip().split()
                if shebang and _is_executable_file(shebang[0]):
                    return shebang[0]
    except Exception:
        pass
    return sys.executable


def needs_vietnamese_tex(code: str) -> bool:
    """True if any LaTeX-backed Mobject receives a string literal containing non-ASCII characters."""
    if code.isascii() or not any(cls_name in code for cls_name in TEX_BACKED_CLASSES):
        return False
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


def find_rendered_mp4(media_dir: Path, target_scene: str, fps: int = 30) -> Path | None:
    """Locate the rendered scene MP4, checking predictable deterministic paths first in O(1)."""
    deterministic = [
        media_dir / "videos" / "scene_unit" / f"1080p{fps}" / f"{target_scene}.mp4",
        media_dir / "videos" / "scene_unit" / f"{fps}fps" / f"{target_scene}.mp4",
        media_dir / "videos" / "scene_unit" / f"1080p{fps}fps" / f"{target_scene}.mp4",
        media_dir / f"{target_scene}.mp4",
        media_dir / "scene_unit.mp4",
    ]
    for p in deterministic:
        if p.is_file() and p.stat().st_size > 0:
            return p
    # Fallback with early-exit generator
    first_candidate = None
    for p in media_dir.rglob("*.mp4"):
        if "partial_movie_files" in p.parts:
            continue
        if p.stem == target_scene:
            return p
        if first_candidate is None:
            first_candidate = p
    return first_candidate


@functools.lru_cache(maxsize=4)
def resolve_manim_executable() -> str:
    """Locate the installed Manim CE executable across Windows, macOS, and Linux."""
    exe_dir = Path(sys.executable).parent
    exe_resolved_dir = Path(sys.executable).resolve().parent
    repo_root = Path(__file__).resolve().parent.parent
    candidates = [
        os.environ.get("MANIM_EXECUTABLE", ""),
        str(exe_dir / "manim.exe"),
        str(exe_dir / "manim"),
        str(exe_resolved_dir / "manim.exe"),
        str(exe_resolved_dir / "manim"),
        str(repo_root / ".venv" / "Scripts" / "manim.exe"),
        str(repo_root / ".venv" / "bin" / "manim"),
        str(Path.home() / ".local" / "share" / "mamba" / "envs" / "manim" / "bin" / "manim"),
        str(Path.home() / ".local" / "bin" / "manim"),
        shutil.which("manim") or "",
        shutil.which("manim.exe") or "",
    ]
    for candidate in candidates:
        if _is_executable_file(candidate):
            return candidate
    try:
        import importlib.util

        if importlib.util.find_spec("manim") is not None:
            return sys.executable
    except Exception:
        pass
    raise FileNotFoundError("Manim executable not found on system.")


def _build_manim_subprocess_env(
    manim_bin: str,
    manim_python: str,
    effective_code: str,
    has_tex: bool,
    base_env: dict[str, str] | None = None,
    path_sep: str | None = None,
) -> dict[str, str]:
    """Build cross-platform subprocess env for Manim, TeX, and bundled ffmpeg."""
    env = dict(os.environ if base_env is None else base_env)
    sep = os.pathsep if path_sep is None else path_sep
    is_win = os.name == "nt" or str(env.get("OS", "")).lower().startswith("windows")

    candidates: list[str] = [
        str(Path(manim_python).parent),
        str(Path(manim_bin).parent),
    ]
    if is_win:
        appdata = env.get("APPDATA", "")
        localappdata = env.get("LOCALAPPDATA", "")
        if appdata:
            candidates.append(str(Path(appdata) / "TinyTeX" / "bin" / "windows"))
        if localappdata:
            candidates.append(str(Path(localappdata) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64"))
        candidates.append(r"C:\Program Files\MiKTeX\miktex\bin\x64")
    else:
        candidates.extend([
            str(Path.home() / "Library" / "TinyTeX" / "bin" / "universal-darwin"),
            str(Path.home() / ".TinyTeX" / "bin" / "x86_64-linux"),
            str(Path.home() / ".local" / "share" / "mamba" / "envs" / "manim" / "bin"),
            str(Path.home() / ".local" / "bin"),
            "/opt/homebrew/bin",
            "/usr/local/bin",
        ])

    existing_parts = [p for p in env.get("PATH", os.defpath).split(sep) if p]
    merged: list[str] = []
    seen: set[str] = set()
    for part in [*candidates, *existing_parts]:
        if part and part not in seen:
            seen.add(part)
            merged.append(part)
    env["PATH"] = sep.join(merged)
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    if has_tex and needs_vietnamese_tex(effective_code):
        env["MANIM_VIETNAMESE_TEX"] = "1"
    return env


def _canonicalize_code_for_cache(code: str, scene_name: str | None = None) -> str:
    """Produce a canonical AST source string stripped of comments, whitespace, docstrings, and unrelated Scene classes."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        stripped = [
            ln.split("#", 1)[0].strip()
            for ln in code.splitlines()
            if ln.split("#", 1)[0].strip()
        ]
        return "\n".join(stripped)

    # Prune other top-level Scene classes not referenced by target scene_name
    if scene_name:
        top_classes = {
            n.name: n for n in tree.body if isinstance(n, ast.ClassDef)
        }
        if scene_name in top_classes and len(top_classes) > 1:
            needed_classes: set[str] = {scene_name}
            queue = [scene_name]
            while queue:
                curr = queue.pop()
                cls_node = top_classes.get(curr)
                if not cls_node:
                    continue
                for sub in ast.walk(cls_node):
                    if isinstance(sub, ast.Name) and sub.id in top_classes and sub.id not in needed_classes:
                        needed_classes.add(sub.id)
                        queue.append(sub.id)
            tree.body = [
                stmt for stmt in tree.body
                if not (isinstance(stmt, ast.ClassDef) and stmt.name not in needed_classes)
            ]

    # Strip docstrings from Module, ClassDef, FunctionDef, AsyncFunctionDef
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            ):
                node.body.pop(0)
                if not node.body and not isinstance(node, ast.Module):
                    node.body.append(ast.Pass())

    try:
        return ast.unparse(tree)
    except Exception:
        return code


def _compute_legacy_job_id(code: str, scene_name: str, quality: str) -> str:
    payload = f"v2_1080p::{quality}::{scene_name}::{code}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


def _compute_job_id(code: str, scene_name: str, quality: str) -> str:
    canonical = _canonicalize_code_for_cache(code, scene_name=scene_name)
    payload = f"v2_1080p::{quality}::{scene_name}::{canonical}".encode("utf-8")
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
    timeout_sec: int | None = None,
    precomputed_analysis: CompilationResult | None = None,
) -> CompilationResult:
    """Execute the full 5-phase Manim compilation pipeline and produce a 1080p MP4 artifact."""
    t0 = time.perf_counter()
    quality_key = quality if quality in QUALITY_PRESETS else "high"
    preset = QUALITY_PRESETS[quality_key]

    # Phases 1, 2, 3: Static & Semantic & IR Lowering (reuse precomputed analysis if available)
    if (
        precomputed_analysis is not None
        and precomputed_analysis.ok
        and precomputed_analysis.scene_name
        and (scene_name is None or precomputed_analysis.scene_name == scene_name)
    ):
        result = precomputed_analysis
    else:
        result = analyze_manim_source(code, target_scene=scene_name, quality=quality_key)

    if not result.ok or not result.scene_name:
        result.total_duration_ms = (time.perf_counter() - t0) * 1000.0
        _record_job(result)
        return result

    target_scene = result.scene_name
    effective_code = result.lowered_code or code
    job_id = _compute_job_id(effective_code, target_scene, quality_key)
    if not (ARTIFACTS_DIR / job_id / f"{target_scene}.mp4").is_file():
        legacy_id = _compute_legacy_job_id(effective_code, target_scene, quality_key)
        if (ARTIFACTS_DIR / legacy_id / f"{target_scene}.mp4").is_file():
            job_id = legacy_id
    result.job_id = job_id

    job_dir = ARTIFACTS_DIR / job_id
    output_mp4 = job_dir / f"{target_scene}.mp4"
    output_py = job_dir / f"{target_scene}.py"
    runtime_diag_file = job_dir / "runtime_diagnostics.json"

    # Check segment/artifact cache
    p4_start = time.perf_counter()
    if output_mp4.is_file() and output_mp4.stat().st_size > 0:
        p4_ms = (time.perf_counter() - p4_start) * 1000.0
        result.cache_hit = True
        result.status = "compiled"
        result.video_url = f"/api/artifacts/{job_id}/{target_scene}.mp4"
        result.source_code_url = f"/api/artifacts/{job_id}/{target_scene}.py"
        try:
            if not output_py.is_file() or output_py.read_text(encoding="utf-8") != code:
                output_py.write_text(code, encoding="utf-8")
        except Exception:
            pass
        if runtime_diag_file.is_file():
            try:
                saved_diags = json.loads(runtime_diag_file.read_text(encoding="utf-8"))
                existing_codes = {(d.code, d.line) for d in result.diagnostics}
                for sd in saved_diags:
                    if (sd.get("code"), sd.get("line")) not in existing_codes:
                        result.diagnostics.append(
                            CompilerDiagnostic(
                                code=sd["code"],
                                severity=sd["severity"],
                                phase=sd["phase"],
                                title=sd["title"],
                                message=sd["message"],
                                line=sd["line"],
                                column=sd["column"],
                                end_line=sd["end_line"],
                                end_column=sd["end_column"],
                                source_line=sd.get("source_line", ""),
                                pointer=sd.get("pointer", ""),
                                suggestion=sd.get("suggestion", ""),
                                fixable=sd.get("fixable", False),
                            )
                        )
            except Exception:
                pass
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
        media_dir.mkdir(parents=True, exist_ok=True)
        has_tex = any(cls_name in effective_code for cls_name in TEX_BACKED_CLASSES)
        has_text = has_tex or any(
            kw in effective_code for kw in ("Text(", "MarkupText(", "Code(", "Paragraph(")
        )
        try:
            if has_tex and not (media_dir / "Tex").exists():
                (media_dir / "Tex").symlink_to(SHARED_TEX_CACHE_DIR / "Tex", target_is_directory=True)
            if has_text and not (media_dir / "texts").exists():
                (media_dir / "texts").symlink_to(SHARED_TEX_CACHE_DIR / "texts", target_is_directory=True)
            shared_partial_dir = SHARED_VIDEOS_CACHE_DIR / "partial_movie_files"
            fps_dir = f"1080p{preset.get('fps', 30)}"
            partial_target = media_dir / "videos" / "scene_unit" / fps_dir / "partial_movie_files"
            partial_target.parent.mkdir(parents=True, exist_ok=True)
            if not partial_target.exists():
                partial_target.symlink_to(shared_partial_dir, target_is_directory=True)
        except Exception:
            pass

        script_path.write_text(effective_code, encoding="utf-8")

        manim_python = resolve_manim_python(manim_bin)
        env = _build_manim_subprocess_env(manim_bin, manim_python, effective_code, has_tex)
        cmd = [
            manim_python,
            "-c",
            MANIM_RUNTIME_LAUNCHER,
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

        # No hard timeout by default: wait indefinitely until Manim finishes rendering (unless caller sets positive timeout_sec)
        est_sec = max(1.0, result.estimated_video_seconds or 10.0)
        effective_timeout: int | None = int(timeout_sec) if (timeout_sec is not None and timeout_sec > 0) else None

        try:
            proc = _run_manim_subprocess(
                cmd,
                cwd=str(tmp_dir),
                env=env,
                timeout_sec=effective_timeout,
            )
        except subprocess.TimeoutExpired:
            p4_ms = (time.perf_counter() - p4_start) * 1000.0
            result.ok = False
            result.status = "failed"
            result.diagnostics.append(
                _make_diagnostic(
                    "MC012",
                    f"Manim 1080p rendering exceeded explicit timeout of {effective_timeout}s for ~{est_sec:.1f}s animation.",
                    lines=code.splitlines(),
                    line=1,
                    column=1,
                    suggestion="Leave timeout_sec unset/None for unlimited rendering time.",
                )
            )
            result.stages.append(
                CompilationStageMetric(
                    id="manim_render",
                    name=f"Phase 4 · Manim CE 1080p ({preset['label']})",
                    status="failed",
                    duration_ms=round(p4_ms, 2),
                    detail=f"Timed out after {effective_timeout}s.",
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
                            manim_python, "-c", MANIM_RUNTIME_LAUNCHER,
                            "render", *preset["cli_args"], "--format", "mp4",
                            "--media_dir", str(media_dir), "--output_file", f"{target_scene}.mp4",
                            "--verbosity", "WARNING", "--progress_bar", "none",
                            str(script_path), target_scene,
                        ]
                        retry_proc = _run_manim_subprocess(
                            retry_cmd,
                            cwd=str(tmp_dir),
                            env=env,
                            timeout_sec=effective_timeout,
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

        # Find the rendered MP4 file in media_dir (predictable direct paths checked first in O(1))
        rendered_mp4 = find_rendered_mp4(media_dir, target_scene, preset.get("fps", 30))
        if not rendered_mp4 or not rendered_mp4.is_file():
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
        shutil.copy2(rendered_mp4, output_mp4)
        output_py.write_text(code, encoding="utf-8")
        if result.diagnostics:
            try:
                runtime_diag_file.write_text(
                    json.dumps([d.to_dict() for d in result.diagnostics], ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
            except Exception:
                pass
        size_kb = max(1, output_mp4.stat().st_size // 1024)
        p5_ms = (time.perf_counter() - p5_start) * 1000.0

        render_sec = max(0.001, p4_ms / 1000.0)
        est_sec = max(0.1, result.estimated_video_seconds or 1.0)
        speed_factor = est_sec / render_sec
        render_fps = (est_sec * preset["fps"]) / render_sec

        result.stages.append(
            CompilationStageMetric(
                id="manim_render",
                name=f"Phase 4 · Manim CE 1080p ({preset['label']})",
                status="passed",
                duration_ms=round(p4_ms, 2),
                detail=(
                    f"Rendered `{target_scene}.mp4` ({preset['resolution']} @ {preset['fps']} FPS, {size_kb} KB) "
                    f"· Tốc độ: {render_fps:.1f} FPS ({speed_factor:.2f}× Realtime)."
                ),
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


ASYNC_COMPILE_JOBS: dict[str, dict[str, Any]] = {}
ASYNC_JOBS_LOCK = threading.Lock()


def start_async_compile_job(
    code: str,
    scene_name: str | None = None,
    quality: str = "low",
    timeout_sec: int | None = None,
) -> dict[str, Any]:
    """Start an asynchronous Manim compilation & 1080p render job or return cached/instant results."""
    t0 = time.perf_counter()
    quality_key = quality if quality in QUALITY_PRESETS else "low"

    # Run Phases 1-3 synchronously (<15ms) so static errors or cache hits return immediately
    static_res = analyze_manim_source(code, target_scene=scene_name, quality=quality_key)
    if not static_res.ok or not static_res.scene_name:
        static_res.total_duration_ms = (time.perf_counter() - t0) * 1000.0
        fail_job_id = f"err_{int(time.time() * 1000)}"
        static_res.job_id = fail_job_id
        _record_job(static_res)
        res_dict = static_res.to_dict()
        payload = {
            "ok": False,
            "job_id": fail_job_id,
            "status": "failed",
            "done": True,
            "elapsed_sec": round(static_res.total_duration_ms / 1000.0, 2),
            "result": res_dict,
        }
        with ASYNC_JOBS_LOCK:
            ASYNC_COMPILE_JOBS[fail_job_id] = payload
        return payload

    target_scene = static_res.scene_name
    effective_code = static_res.lowered_code or code
    job_id = _compute_job_id(effective_code, target_scene, quality_key)
    if not (ARTIFACTS_DIR / job_id / f"{target_scene}.mp4").is_file():
        legacy_id = _compute_legacy_job_id(effective_code, target_scene, quality_key)
        if (ARTIFACTS_DIR / legacy_id / f"{target_scene}.mp4").is_file():
            job_id = legacy_id
    output_mp4 = ARTIFACTS_DIR / job_id / f"{target_scene}.mp4"

    # Instant Cache Hit: return compiled MP4 immediately without spawning a thread
    if output_mp4.is_file() and output_mp4.stat().st_size > 0:
        cached_res = compile_and_render(
            code,
            scene_name=target_scene,
            quality=quality_key,
            timeout_sec=timeout_sec,
            precomputed_analysis=static_res,
        )
        res_dict = cached_res.to_dict()
        payload = {
            "ok": cached_res.ok,
            "job_id": job_id,
            "status": cached_res.status,
            "done": True,
            "cache_hit": True,
            "elapsed_sec": round(cached_res.total_duration_ms / 1000.0, 2),
            "result": res_dict,
        }
        with ASYNC_JOBS_LOCK:
            ASYNC_COMPILE_JOBS[job_id] = payload
        return payload

    with ASYNC_JOBS_LOCK:
        existing = ASYNC_COMPILE_JOBS.get(job_id)
        if existing and existing.get("status") == "running" and not existing.get("done"):
            existing["elapsed_sec"] = round(time.time() - existing.get("started_at", time.time()), 1)
            return dict(existing)

        job_state: dict[str, Any] = {
            "ok": True,
            "job_id": job_id,
            "scene_name": target_scene,
            "quality": quality_key,
            "status": "running",
            "done": False,
            "started_at": time.time(),
            "elapsed_sec": 0.0,
            "estimated_seconds": static_res.estimated_video_seconds,
            "partial_result": static_res.to_dict(),
            "result": None,
        }
        ASYNC_COMPILE_JOBS[job_id] = job_state
        if len(ASYNC_COMPILE_JOBS) > 60:
            oldest_keys = sorted(
                ASYNC_COMPILE_JOBS.keys(),
                key=lambda k: ASYNC_COMPILE_JOBS[k].get("started_at", 0.0),
            )[:20]
            for k in oldest_keys:
                if ASYNC_COMPILE_JOBS[k].get("done"):
                    ASYNC_COMPILE_JOBS.pop(k, None)

    def _worker() -> None:
        try:
            final_res = compile_and_render(
                code,
                scene_name=target_scene,
                quality=quality_key,
                timeout_sec=timeout_sec,
                precomputed_analysis=static_res,
            )
            res_dict = final_res.to_dict()
            with ASYNC_JOBS_LOCK:
                started = ASYNC_COMPILE_JOBS.get(job_id, {}).get("started_at", time.time())
                ASYNC_COMPILE_JOBS[job_id] = {
                    "ok": final_res.ok,
                    "job_id": job_id,
                    "scene_name": target_scene,
                    "quality": quality_key,
                    "status": final_res.status,
                    "done": True,
                    "started_at": started,
                    "elapsed_sec": round(time.time() - started, 2),
                    "result": res_dict,
                }
        except Exception as exc:
            with ASYNC_JOBS_LOCK:
                started = ASYNC_COMPILE_JOBS.get(job_id, {}).get("started_at", time.time())
                ASYNC_COMPILE_JOBS[job_id] = {
                    "ok": False,
                    "job_id": job_id,
                    "scene_name": target_scene,
                    "quality": quality_key,
                    "status": "failed",
                    "done": True,
                    "started_at": started,
                    "elapsed_sec": round(time.time() - started, 2),
                    "error": str(exc),
                    "result": None,
                }

    t = threading.Thread(target=_worker, name=f"manim_job_{job_id[:8]}", daemon=True)
    t.start()
    return dict(job_state)


def get_async_compile_job_status(job_id: str) -> dict[str, Any]:
    """Poll the status of an asynchronous Manim compilation & render job."""
    clean_id = re.sub(r"[^A-Za-z0-9_]", "", job_id or "")
    with ASYNC_JOBS_LOCK:
        job = ASYNC_COMPILE_JOBS.get(clean_id)
        if job is not None:
            snapshot = dict(job)
            if not snapshot.get("done"):
                snapshot["elapsed_sec"] = round(time.time() - snapshot.get("started_at", time.time()), 1)
            return snapshot

    # Fallback: check if artifact directory on disk already has a completed build
    job_dir = ARTIFACTS_DIR / clean_id
    if job_dir.is_dir():
        mp4s = list(job_dir.glob("*.mp4"))
        pys = list(job_dir.glob("*.py"))
        if mp4s and mp4s[0].stat().st_size > 0:
            scene_name = mp4s[0].stem
            src_code = pys[0].read_text(encoding="utf-8") if pys else ""
            if src_code:
                recovered = compile_and_render(src_code, scene_name=scene_name, quality="low")
                return {
                    "ok": recovered.ok,
                    "job_id": clean_id,
                    "scene_name": scene_name,
                    "status": recovered.status,
                    "done": True,
                    "elapsed_sec": 0.1,
                    "result": recovered.to_dict(),
                }

    return {
        "ok": False,
        "job_id": clean_id,
        "status": "not_found",
        "done": False,
        "error": f"Compile job `{clean_id}` not found.",
    }
