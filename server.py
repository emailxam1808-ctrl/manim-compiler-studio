#!/usr/bin/env python3
"""HTTP Server for AnimG 1080p Unlimited Playground & Manim Strict Compiler Studio."""

from __future__ import annotations

import importlib.metadata
import json
import mimetypes
import os
import re
import socket
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from compiler import (
    MANIM_TEMPLATES,
    SAVED_ANIMATIONS_DIR,
    analyze_manim_source,
    auto_fix_manim_source,
    compile_and_render,
    generate_manim_from_prompt,
    get_async_compile_job_status,
    list_saved_animations,
    start_async_compile_job,
)
from compiler.analyzer import has_system_latex
from compiler.diagnostics import COMPILER_RULES
from compiler.renderer import (
    ARTIFACTS_DIR,
    COMPILE_JOBS_HISTORY,
    QUALITY_PRESETS,
    resolve_manim_executable,
)

PROJECT_ROOT = Path(__file__).resolve().parent
WEB_DIR = PROJECT_ROOT / "web"

ANIMG_LOGO_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg width="200" height="200" viewBox="0 0 200 200" fill="none" xmlns="http://www.w3.org/2000/svg">
  <circle cx="100" cy="100" r="95" fill="#001E2B" />
  <circle cx="100" cy="100" r="78" stroke="#00ED64" stroke-width="8" fill="none" />
  <circle cx="100" cy="100" r="58" stroke="#FFFFFF" stroke-width="7" fill="none" />
  <path d="M85 122L100 74L115 122" stroke="#00ED64" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" fill="none" />
  <path d="M89 108H111" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round" />
</svg>
"""


def _get_manim_version() -> str:
    try:
        return f"Manim Community v{importlib.metadata.version('manim')}"
    except Exception:
        try:
            resolve_manim_executable()
            return "Manim Community v0.18+"
        except Exception:
            return "Unavailable"


MANIM_VERSION_STR = _get_manim_version()


def _parse_optional_timeout(raw_val: Any) -> int | None:
    """Return explicit positive timeout in seconds, or None for unlimited render duration."""
    if raw_val is None or isinstance(raw_val, bool) or raw_val == "":
        return None
    try:
        val = int(float(raw_val))
    except (TypeError, ValueError):
        return None
    return val if val > 0 else None


class ManimCompilerRequestHandler(BaseHTTPRequestHandler):
    server_version = "AnimG1080pCompiler/2.0"

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def setup(self) -> None:
        super().setup()
        try:
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass

    def handle_one_request(self) -> None:
        try:
            super().handle_one_request()
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def _safe_write(self, data: bytes) -> None:
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def _send_json(self, payload: dict[str, Any], status: int = HTTPStatus.OK) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self._safe_write(raw)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_HEAD(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path.startswith("/api/artifacts/"):
            rel = path[len("/api/artifacts/") :]
            if ".." not in rel and not rel.startswith("/"):
                target_file = (ARTIFACTS_DIR / rel).resolve()
                if str(target_file).startswith(str(ARTIFACTS_DIR.resolve())) and target_file.is_file():
                    ctype = "text/x-python; charset=utf-8" if target_file.suffix.lower() == ".py" else "video/mp4"
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Length", str(target_file.stat().st_size))
                    self.end_headers()
                    return
            self.send_response(HTTPStatus.NOT_FOUND)
            self.end_headers()
            return
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path.startswith("/api/compile/status/"):
            job_id = path[len("/api/compile/status/") :].strip("/")
            status_payload = get_async_compile_job_status(job_id)
            if status_payload.get("result") and isinstance(status_payload["result"], dict):
                res_dict = status_payload["result"]
                res_dict["resolution"] = "1920x1080"
                res_dict["saved_dir"] = str(SAVED_ANIMATIONS_DIR)
                if not res_dict.get("ok"):
                    diags = res_dict.get("diagnostics") or []
                    first_err = next((d for d in diags if d.get("severity") == "error"), None)
                    res_dict["error"] = (
                        f"[{first_err['code']}] Line {first_err['line']}: {first_err['message']}"
                        if first_err
                        else (res_dict.get("compiler_stderr") or "Render failed.")
                    )
            self._send_json(status_payload)
            return

        if path == "/logo.svg":
            raw = ANIMG_LOGO_SVG.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self._safe_write(raw)
            return

        if path == "/api/health":
            self._send_json(
                {
                    "ok": True,
                    "compiler": "AnimG 1080p Unlimited Manim Compiler v2.0",
                    "manim_version": MANIM_VERSION_STR,
                    "resolution": "1920x1080",
                    "unlimited_renders": True,
                    "watermark": False,
                    "saved_animations_dir": str(SAVED_ANIMATIONS_DIR),
                    "latex_native": has_system_latex(),
                    "latex_mode": "Native TeX/dvisvgm" if has_system_latex() else "Compiler Unicode Math Lowering (MC011)",
                    "quality_presets": QUALITY_PRESETS,
                    "rules": COMPILER_RULES,
                }
            )
            return

        if path == "/api/playground/usage":
            self._send_json(
                {
                    "ok": True,
                    "plan": "pro",
                    "unlimited": True,
                    "remaining": 999999,
                    "passStatus": "active",
                    "passRemainingHours": None,
                    "resolution": "1920x1080",
                    "fps": 60,
                    "watermark": False,
                }
            )
            return

        if path in {"/api/templates", "/api/library"}:
            self._send_json({"ok": True, "templates": MANIM_TEMPLATES})
            return

        if path == "/api/saved-animations":
            self._send_json(
                {
                    "ok": True,
                    "saved_dir": str(SAVED_ANIMATIONS_DIR),
                    "animations": list_saved_animations(),
                }
            )
            return

        if path == "/api/jobs":
            self._send_json({"ok": True, "jobs": COMPILE_JOBS_HISTORY})
            return

        if path.startswith("/api/artifacts/"):
            rel = path[len("/api/artifacts/") :]
            if ".." in rel or rel.startswith("/"):
                self._send_json({"ok": False, "error": "Invalid artifact path."}, HTTPStatus.BAD_REQUEST)
                return
            target_file = (ARTIFACTS_DIR / rel).resolve()
            if not str(target_file).startswith(str(ARTIFACTS_DIR.resolve())) or not target_file.is_file():
                self._send_json({"ok": False, "error": "Artifact not found."}, HTTPStatus.NOT_FOUND)
                return
            if target_file.suffix.lower() == ".py":
                raw = target_file.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/x-python; charset=utf-8")
                self.send_header("Content-Disposition", f'attachment; filename="{target_file.name}"')
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self._safe_write(raw)
                return
            self._serve_file_with_range(target_file, content_type="video/mp4")
            return

        # SPA routes from animg.app/vi/playground
        spa_routes = {
            "/",
            "/index.html",
            "/playground",
            "/vi",
            "/vi/playground",
            "/en/playground",
            "/creator",
            "/vi/creator",
            "/library",
            "/vi/library",
            "/examples",
            "/vi/examples",
            "/explore",
            "/vi/explore",
        }
        if path in spa_routes:
            static_file = WEB_DIR / "index.html"
        else:
            clean_rel = path.lstrip("/")
            if clean_rel.startswith("web/"):
                clean_rel = clean_rel[len("web/") :]
            static_file = (WEB_DIR / clean_rel).resolve()

        if not str(static_file).startswith(str(WEB_DIR.resolve())) or not static_file.is_file():
            self._send_json({"ok": False, "error": "Not found"}, HTTPStatus.NOT_FOUND)
            return

        ctype, _ = mimetypes.guess_type(str(static_file))
        raw_bytes = static_file.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header(
            "Content-Type",
            f"{ctype or 'application/octet-stream'}; charset=utf-8"
            if (ctype or "").startswith("text/") or (ctype or "") == "application/javascript"
            else (ctype or "application/octet-stream"),
        )
        self.send_header("Content-Length", str(len(raw_bytes)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self._safe_write(raw_bytes)

    def _serve_file_with_range(self, file_path: Path, content_type: str = "video/mp4") -> None:
        file_size = file_path.stat().st_size
        range_header = self.headers.get("Range")
        if range_header:
            m = re.match(r"bytes=(\d+)-(\d*)", range_header)
            if m:
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else file_size - 1
                end = min(end, file_size - 1)
                if start <= end < file_size:
                    length = end - start + 1
                    with file_path.open("rb") as f:
                        f.seek(start)
                        chunk = f.read(length)
                    self.send_response(HTTPStatus.PARTIAL_CONTENT)
                    self.send_header("Content-Type", content_type)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Cache-Control", "public, max-age=300")
                    self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                    self.send_header("Content-Length", str(length))
                    self.end_headers()
                    self._safe_write(chunk)
                    return

        raw = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "public, max-age=300")
        self.send_header("Content-Length", str(file_size))
        self.end_headers()
        self._safe_write(raw)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except Exception as exc:
            self._send_json({"ok": False, "error": f"Invalid JSON payload: {exc}"}, HTTPStatus.BAD_REQUEST)
            return

        try:
            if path == "/api/compile/check":
                code = str(body.get("code", ""))
                scene_name = body.get("scene_name")
                quality = str(body.get("quality", "high"))
                res = analyze_manim_source(code, target_scene=scene_name, quality=quality)
                payload = res.to_dict()
                payload["resolution"] = "1920x1080"
                self._send_json(payload)
                return

            if path == "/api/compile/start":
                code = str(body.get("code", ""))
                scene_name = body.get("scene_name")
                quality = str(body.get("quality", "low"))
                timeout_sec = _parse_optional_timeout(body.get("timeout_sec"))
                job_payload = start_async_compile_job(
                    code,
                    scene_name=scene_name,
                    quality=quality,
                    timeout_sec=timeout_sec,
                )
                if job_payload.get("result") and isinstance(job_payload["result"], dict):
                    res_dict = job_payload["result"]
                    res_dict["resolution"] = "1920x1080"
                    res_dict["saved_dir"] = str(SAVED_ANIMATIONS_DIR)
                    if not res_dict.get("ok"):
                        diags = res_dict.get("diagnostics") or []
                        first_err = next((d for d in diags if d.get("severity") == "error"), None)
                        res_dict["error"] = (
                            f"[{first_err['code']}] Line {first_err['line']}: {first_err['message']}"
                            if first_err
                            else (res_dict.get("compiler_stderr") or "Render failed.")
                        )
                self._send_json(job_payload)
                return

            if path in {"/api/compile/render", "/api/playground/render", "/api/public/compile"}:
                code = str(body.get("code", ""))
                scene_name = body.get("scene_name")
                quality = str(body.get("quality", "high"))
                timeout_sec = _parse_optional_timeout(body.get("timeout_sec"))
                res = compile_and_render(code, scene_name=scene_name, quality=quality, timeout_sec=timeout_sec)
                payload = res.to_dict()
                payload["resolution"] = "1920x1080"
                payload["saved_dir"] = str(SAVED_ANIMATIONS_DIR)
                if not res.ok:
                    first_err = next((d for d in res.diagnostics if d.severity == "error"), None)
                    payload["error"] = (
                        f"[{first_err.code}] Line {first_err.line}: {first_err.message}"
                        if first_err
                        else (res.compiler_stderr or "Render failed.")
                    )
                self._send_json(payload)
                return

            if path in {"/api/compile/fix", "/api/playground/fix-code"}:
                code = str(body.get("code", ""))
                fixed_res = auto_fix_manim_source(code)
                self._send_json({"ok": True, **fixed_res})
                return

            if path == "/api/creator/generate":
                prompt = str(body.get("prompt", ""))
                subject = str(body.get("subject", "math"))
                model = str(body.get("model", "auto"))
                gen = generate_manim_from_prompt(prompt, subject=subject, model=model)
                analysis = analyze_manim_source(gen["code"], quality="high")
                self._send_json(
                    {
                        "ok": True,
                        **gen,
                        "analysis": analysis.to_dict(),
                    }
                )
                return

            self._send_json({"ok": False, "error": f"Unknown endpoint {path}"}, HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self._send_json(
                {
                    "ok": False,
                    "status": "failed",
                    "done": True,
                    "error": f"Server error: {exc}",
                    "diagnostics": [],
                },
                HTTPStatus.INTERNAL_SERVER_ERROR,
            )


class ManimHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 64


def create_server(host: str = "0.0.0.0", port: int = 8765) -> ManimHTTPServer:
    return ManimHTTPServer((host, port), ManimCompilerRequestHandler)


def resolve_bind_config(environ: Any = None) -> tuple[str, int]:
    """Resolve bind host and port across local, Hugging Face Spaces (8765), and cloud PORT envs."""
    env = os.environ if environ is None else environ
    host = str(env.get("MANIM_STUDIO_HOST") or "0.0.0.0")
    raw_port = env.get("MANIM_STUDIO_PORT") or env.get("PORT") or "8765"
    try:
        port = int(raw_port)
    except (TypeError, ValueError):
        port = 8765
    return host, port


def main(argv: list[str] | None = None) -> int:
    import argparse
    import sys
    import threading
    import webbrowser

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

    default_host, default_port = resolve_bind_config()
    parser = argparse.ArgumentParser(description="Manim Studio Local Server")
    parser.add_argument("--host", default=default_host, help="Bind host address")
    parser.add_argument("--port", type=int, default=default_port, help="Bind TCP port")
    parser.add_argument(
        "--open-browser",
        action="store_true",
        default=(os.environ.get("MANIM_OPEN_BROWSER", "").strip() == "1"),
        help="Automatically open the Playground in the default browser",
    )
    args = parser.parse_args(argv)

    httpd = create_server(args.host, args.port)
    actual_port = httpd.server_address[1]
    browser_host = "127.0.0.1" if args.host in {"0.0.0.0", "::", ""} else args.host
    playground_url = f"http://{browser_host}:{actual_port}/vi/playground"
    print(
        f"AnimG 1080p Unlimited Playground listening on http://{args.host}:{actual_port} ({MANIM_VERSION_STR})",
        flush=True,
    )
    if args.open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(playground_url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
