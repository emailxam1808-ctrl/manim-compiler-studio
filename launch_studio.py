#!/usr/bin/env python3
"""Cross-platform 1-click bootstrapper & browser launcher for Manim Studio (Windows & macOS)."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
MAX_PORT_SCAN = 35
PLAYGROUND_PATH = "/vi/playground"


def _configure_console_utf8() -> None:
    """Avoid cp1252/charmap Unicode errors on Windows terminals."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def venv_layout(root: Path, is_windows: bool | None = None) -> tuple[Path, Path, str]:
    """Return (venv_dir, python_executable, ffmpeg_filename) for target OS."""
    win = (os.name == "nt") if is_windows is None else is_windows
    venv_dir = root / ".venv"
    if win:
        return venv_dir, venv_dir / "Scripts" / "python.exe", "ffmpeg.exe"
    return venv_dir, venv_dir / "bin" / "python", "ffmpeg"


def _python_can_import(py_exe: str, module_name: str) -> bool:
    """Check whether a target Python interpreter has a module installed."""
    if not py_exe or not os.path.isfile(py_exe):
        return False
    probe = (
        "import importlib.util, sys; "
        f"sys.exit(0 if importlib.util.find_spec({module_name!r}) is not None else 1)"
    )
    try:
        res = subprocess.run(
            [py_exe, "-c", probe],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return res.returncode == 0
    except Exception:
        return False


def _has_ffmpeg_binary(extra_dir: Path | None = None) -> bool:
    """Check whether ffmpeg is runnable via extra_dir or global PATH."""
    ffmpeg_name = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    if extra_dir is not None and (extra_dir / ffmpeg_name).is_file():
        return True
    return shutil.which("ffmpeg") is not None


def _ensure_ffmpeg_in_dir(py_exe: str, target_bin_dir: Path) -> bool:
    """Ensure ffmpeg(.exe) is available inside target_bin_dir using imageio-ffmpeg if needed."""
    if _has_ffmpeg_binary(target_bin_dir):
        return True
    ffmpeg_name = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    try:
        probe = subprocess.run(
            [py_exe, "-c", "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        src_path = Path(probe.stdout.strip())
        if probe.returncode == 0 and src_path.is_file():
            dst_path = target_bin_dir / ffmpeg_name
            target_bin_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dst_path)
            if os.name != "nt":
                os.chmod(dst_path, 0o755)
            return True
    except Exception:
        pass
    return _has_ffmpeg_binary(target_bin_dir)


def find_ready_python(root: Path) -> str | None:
    """Locate an already-configured Python interpreter that has both Manim and FFmpeg."""
    _, venv_py, _ = venv_layout(root)
    candidates = [
        str(venv_py),
        sys.executable,
        str(Path.home() / ".local" / "share" / "mamba" / "envs" / "manim" / "bin" / "python"),
    ]
    seen: set[str] = set()
    for py_exe in candidates:
        if not py_exe or py_exe in seen:
            continue
        seen.add(py_exe)
        if not _python_can_import(py_exe, "manim"):
            continue
        bin_dir = Path(py_exe).parent
        if _ensure_ffmpeg_in_dir(py_exe, bin_dir):
            return py_exe
    return None


def _ensure_macos_cairo_deps() -> dict[str, str]:
    """Ensure Homebrew Cairo/Pango/pkg-config are visible (and auto-installed via brew if missing) on macOS."""
    env = os.environ.copy()
    if sys.platform != "darwin":
        return env

    extra_bins = ["/opt/homebrew/bin", "/usr/local/bin"]
    cur_parts = [p for p in env.get("PATH", "").split(os.pathsep) if p]
    for b in reversed(extra_bins):
        if os.path.isdir(b) and b not in cur_parts:
            cur_parts.insert(0, b)
    env["PATH"] = os.pathsep.join(cur_parts)

    pkg_dirs = [
        "/opt/homebrew/opt/cairo/lib/pkgconfig",
        "/opt/homebrew/opt/pango/lib/pkgconfig",
        "/opt/homebrew/lib/pkgconfig",
        "/usr/local/lib/pkgconfig",
    ]
    existing_pkg = [p for p in pkg_dirs if os.path.isdir(p)]
    if existing_pkg:
        cur_pkg = env.get("PKG_CONFIG_PATH", "")
        env["PKG_CONFIG_PATH"] = os.pathsep.join([*existing_pkg, *([cur_pkg] if cur_pkg else [])])

    pkg_config = shutil.which("pkg-config", path=env["PATH"])
    cairo_ok = False
    if pkg_config:
        probe = subprocess.run([pkg_config, "--exists", "cairo"], env=env, capture_output=True)
        cairo_ok = probe.returncode == 0

    if not cairo_ok:
        brew = shutil.which("brew", path=env["PATH"])
        if brew:
            print("[macOS] Dang cai thu vien do hoa Cairo/Pango/FFmpeg qua Homebrew (chi lan dau)...", flush=True)
            subprocess.run([brew, "install", "cairo", "pango", "pkg-config", "ffmpeg"], env=env, check=False)
    return env


def _bootstrap_venv(root: Path) -> str:
    """Create local .venv and install Manim + imageio-ffmpeg on first run."""
    if sys.version_info < (3, 9):
        raise RuntimeError(
            f"Can Python >= 3.9 (phien ban hien tai: {sys.version.split()[0]}). "
            "Vui long cai Python 3.10 - 3.12 roi chay lai."
        )

    venv_dir, venv_py, _ = venv_layout(root)
    if not venv_py.is_file():
        print("[1/3] Dang tao moi truong ao cuc bo (.venv)...", flush=True)
        subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], check=True)

    pip_env = _ensure_macos_cairo_deps()
    print("[2/3] Dang cai dat Manim CE va FFmpeg tich hop (lan dau co the mat 2-5 phut)...", flush=True)
    subprocess.run(
        [str(venv_py), "-m", "pip", "install", "--upgrade", "pip", "setuptools", "wheel"],
        env=pip_env,
        check=True,
    )

    req_file = root / "requirements.txt"
    install_cmd = (
        [str(venv_py), "-m", "pip", "install", "-r", str(req_file)]
        if req_file.is_file()
        else [str(venv_py), "-m", "pip", "install", "manim>=0.18.0", "imageio-ffmpeg>=0.5.1"]
    )
    try:
        subprocess.run(install_cmd, env=pip_env, check=True)
    except subprocess.CalledProcessError as exc:
        if sys.platform == "darwin":
            print(
                "\n[Loi cai dat tren macOS] Neu thieu thu vien he thong Cairo/Pango, hay chay:\n"
                "  brew install cairo pango pkg-config ffmpeg\n"
                "sau do nhap dup lai Chay_Mac.command.",
                flush=True,
            )
        raise RuntimeError(f"Cai dat Manim that bai (ma loi {exc.returncode}).") from exc

    print("[3/3] Dang kiem tra FFmpeg cho render video 1080p...", flush=True)
    if not _ensure_ffmpeg_in_dir(str(venv_py), venv_py.parent):
        print(
            "[Canh bao] Chua tim thay ffmpeg tu imageio-ffmpeg hoac PATH he thong. "
            "Neu render video bi loi, hay cai FFmpeg roi chay lai.",
            flush=True,
        )
    return str(venv_py)


def is_manim_studio_alive(host: str, port: int, timeout: float = 1.2) -> bool:
    """Return True if our Manim Studio /api/health endpoint responds cleanly."""
    url = f"http://{host}:{port}/api/health"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            if resp.status != 200:
                return False
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        return bool(data.get("ok") and "compiler" in data)
    except Exception:
        return False


def is_port_free(host: str, port: int) -> bool:
    """Return True if host:port can be bound locally."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((host, port))
            return True
        except OSError:
            return False


def pick_launch_port(host: str, preferred_port: int = DEFAULT_PORT) -> tuple[int, bool]:
    """Return (port, already_running). Reuses active Manim Studio or finds free port."""
    probe_host = "127.0.0.1" if host in {"0.0.0.0", "::", ""} else host
    if is_manim_studio_alive(probe_host, preferred_port):
        return preferred_port, True

    for candidate in range(preferred_port, preferred_port + MAX_PORT_SCAN):
        if is_port_free(probe_host, candidate):
            return candidate, False
    raise RuntimeError(f"Khong tim thay cong TCP trong trong dai {preferred_port}-{preferred_port + MAX_PORT_SCAN - 1}.")


def _build_server_env(manim_python: str) -> dict[str, str]:
    """Build subprocess environment pointing server.py to the chosen Manim Python."""
    env = os.environ.copy()
    bin_dir = str(Path(manim_python).parent)
    existing_path = env.get("PATH", os.defpath)
    env["PATH"] = f"{bin_dir}{os.pathsep}{existing_path}" if existing_path else bin_dir

    exe_suffix = ".exe" if os.name == "nt" else ""
    manim_cli = Path(manim_python).parent / f"manim{exe_suffix}"
    if manim_cli.is_file():
        env["MANIM_EXECUTABLE"] = str(manim_cli)
    else:
        env["MANIM_EXECUTABLE"] = manim_python
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _spawn_detached_server(ready_python: str, host: str, port: int, root: Path) -> subprocess.Popen[bytes]:
    """Start server.py as a detached background daemon so closing cmd/Terminal does not kill it."""
    log_dir = root / ".manim_builds"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "server.log"
    log_file = open(log_path, "ab")

    server_cmd = [
        ready_python,
        str(root / "server.py"),
        "--host",
        host,
        "--port",
        str(port),
    ]
    kwargs: dict[str, Any] = {
        "cwd": str(root),
        "env": _build_server_env(ready_python),
        "stdin": subprocess.DEVNULL,
        "stdout": log_file,
        "stderr": log_file,
        "close_fds": True,
    }
    if os.name == "nt":
        flags = (
            getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
            | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        )
        kwargs["creationflags"] = flags
    else:
        kwargs["start_new_session"] = True

    try:
        proc = subprocess.Popen(server_cmd, **kwargs)
    finally:
        log_file.close()
    try:
        (log_dir / "server.pid").write_text(str(proc.pid), encoding="utf-8")
    except Exception:
        pass
    return proc


def main(argv: list[str] | None = None) -> int:
    _configure_console_utf8()

    parser = argparse.ArgumentParser(description="Manim Studio Local Bootstrap & Auto-Open Launcher")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Local bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Preferred TCP port (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open the web browser")
    parser.add_argument("--foreground", action="store_true", help="Keep attached to console instead of running in background")
    parser.add_argument("--install-only", action="store_true", help="Prepare environment and exit without starting server")
    parser.add_argument("--dry-run", action="store_true", help="Inspect environment and port plan without changes")
    args = parser.parse_args(argv)

    print("============================================================", flush=True)
    print("  Manim Studio - Local Compiler Playground (Windows & Mac)", flush=True)
    print("============================================================", flush=True)

    ready_python = find_ready_python(ROOT_DIR)
    if args.dry_run:
        probe_host = "127.0.0.1" if args.host in {"0.0.0.0", "::", ""} else args.host
        port, already_running = pick_launch_port(probe_host, args.port)
        summary = {
            "root": str(ROOT_DIR),
            "platform": sys.platform,
            "ready_python": ready_python,
            "host": args.host,
            "port": port,
            "already_running": already_running,
            "url": f"http://{probe_host}:{port}{PLAYGROUND_PATH}",
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
        return 0

    if ready_python is None:
        ready_python = _bootstrap_venv(ROOT_DIR)

    if args.install_only:
        print(f"Moi truong da san sang: {ready_python}", flush=True)
        return 0

    browser_host = "127.0.0.1" if args.host in {"0.0.0.0", "::", ""} else args.host
    port, already_running = pick_launch_port(browser_host, args.port)
    target_url = f"http://{browser_host}:{port}{PLAYGROUND_PATH}"

    if already_running:
        print(f"Manim Studio dang chay san tai: {target_url}", flush=True)
        if not args.no_browser:
            webbrowser.open(target_url)
        return 0

    print(f"Dang khoi dong may chu cuc bo (chay ngam) tai: {target_url}", flush=True)
    server_proc = _spawn_detached_server(ready_python, args.host, port, ROOT_DIR)

    opened = False
    deadline = time.monotonic() + 30.0
    while time.monotonic() < deadline:
        if server_proc.poll() is not None:
            raise RuntimeError(f"May chu dung dot ngot voi ma loi {server_proc.returncode}.")
        if is_manim_studio_alive(browser_host, port, timeout=1.0):
            if not args.no_browser:
                print(f"Da san sang! Dang mo trinh duyet: {target_url}", flush=True)
                webbrowser.open(target_url)
                opened = True
            break
        time.sleep(0.25)

    if not opened and not args.no_browser and server_proc.poll() is None:
        print(f"Mo trinh duyet thu cong neu chua tu mo: {target_url}", flush=True)
        webbrowser.open(target_url)

    print(
        f"[OK] May chu da chay ngam (PID {server_proc.pid}) tai {target_url}.\n"
        "Ban co the dong cua so nay ma trang web van tiep tuc hoat dong binh thuong!",
        flush=True,
    )
    if args.foreground:
        try:
            return server_proc.wait()
        except KeyboardInterrupt:
            server_proc.terminate()
            return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
