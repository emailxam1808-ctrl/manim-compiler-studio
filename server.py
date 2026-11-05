#!/usr/bin/env python3
"""HTTP Server for Manim Strict Compiler Studio."""

from __future__ import annotations

import json
import mimetypes
import os
import re
import subprocess
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from compiler import (
    MANIM_TEMPLATES,
    analyze_manim_source,
    auto_fix_manim_source,
    compile_and_render,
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


def _get_manim_version() -> str:
    try:
        bin_path = resolve_manim_executable()
        proc = subprocess.run([bin_path, "--version"], capture_output=True, text=True, timeout=5, check=False)
        return (proc.stdout or proc.stderr or "Manim CE").strip().splitlines()[0]
    except Exception:
        return "Unavailable"


MANIM_VERSION_STR = _get_manim_version()


class ManimCompilerRequestHandler(BaseHTTPRequestHandler):
    server_version = "ManimStrictCompiler/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Keep logs concise
        pass

    def _send_json(self, payload: dict[str, Any], status: int = HTTPStatus.OK) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json(
                {
                    "ok": True,
                    "compiler": "Manim Strict Compiler Studio v1.0",
                    "manim_version": MANIM_VERSION_STR,
                    "latex_native": has_system_latex(),
                    "latex_mode": "Native TeX/dvisvgm" if has_system_latex() else "Compiler Unicode Math Lowering (MC011)",
                    "quality_presets": QUALITY_PRESETS,
                    "rules": COMPILER_RULES,
                }
            )
            return

        if path == "/api/templates":
            self._send_json({"ok": True, "templates": MANIM_TEMPLATES})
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
            self._serve_file_with_range(target_file, content_type="video/mp4")
            return

        # Serve static frontend files
        if path in {"/", "/index.html"}:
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
        self.send_header("Content-Type", f"{ctype or 'application/octet-stream'}; charset=utf-8" if (ctype or "").startswith("text/") or (ctype or "") == "application/javascript" else (ctype or "application/octet-stream"))
        self.send_header("Content-Length", str(len(raw_bytes)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(raw_bytes)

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
                    self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                    self.send_header("Content-Length", str(length))
                    self.end_headers()
                    self.wfile.write(chunk)
                    return

        raw = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(file_size))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except Exception as exc:
            self._send_json({"ok": False, "error": f"Invalid JSON payload: {exc}"}, HTTPStatus.BAD_REQUEST)
            return

        if path == "/api/compile/check":
            code = str(body.get("code", ""))
            scene_name = body.get("scene_name")
            quality = str(body.get("quality", "low"))
            res = analyze_manim_source(code, target_scene=scene_name, quality=quality)
            self._send_json(res.to_dict())
            return

        if path in {"/api/compile/render", "/api/playground/render", "/api/public/compile"}:
            code = str(body.get("code", ""))
            scene_name = body.get("scene_name")
            quality = str(body.get("quality", "low"))
            res = compile_and_render(code, scene_name=scene_name, quality=quality)
            self._send_json(res.to_dict())
            return

        if path in {"/api/compile/fix", "/api/playground/fix-code"}:
            code = str(body.get("code", ""))
            fixed_res = auto_fix_manim_source(code)
            self._send_json({"ok": True, **fixed_res})
            return

        self._send_json({"ok": False, "error": f"Unknown endpoint {path}"}, HTTPStatus.NOT_FOUND)


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), ManimCompilerRequestHandler)


if __name__ == "__main__":
    host = os.environ.get("MANIM_STUDIO_HOST", "127.0.0.1")
    port = int(os.environ.get("MANIM_STUDIO_PORT", "8765"))
    httpd = create_server(host, port)
    print(f"Manim Strict Compiler Studio listening on http://{host}:{port} ({MANIM_VERSION_STR})")
    httpd.serve_forever()
