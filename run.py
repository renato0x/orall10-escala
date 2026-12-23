"""Inicializador local da Escala de Auxiliares (Orall10) em janela modo aplicativo."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

import uvicorn

from app.main import app as fastapi_app
from app.storage import APP_ROOT


def _ensure_stdio() -> None:
    """Garante stdout/stderr válidos ao rodar via pythonw.exe ou executável congelado."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    log_dir = APP_ROOT / "data"
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        log_handle = open(log_dir / "app.log", "a", encoding="utf-8", buffering=1)
    except OSError:
        log_handle = open(os.devnull, "w", encoding="utf-8")

    if sys.stdout is None:
        sys.stdout = log_handle
    if sys.stderr is None:
        sys.stderr = log_handle


def _is_orall10_running(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=0.6) as res:
            return res.status == 200
    except Exception:
        return False


def _find_free_port(preferred: int = 8410) -> int:
    for port in range(preferred, preferred + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return preferred


def _find_app_browser() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    for binary in ("msedge", "chrome"):
        resolved = shutil.which(binary)
        if resolved:
            return resolved
    return None


def _open_window(url: str, delay: float = 0.8) -> None:
    if delay > 0:
        time.sleep(delay)
    browser = _find_app_browser()
    if browser:
        profile_dir = APP_ROOT / "data" / ".app-profile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.Popen(
                [
                    browser,
                    f"--app={url}",
                    f"--user-data-dir={profile_dir}",
                    "--start-maximized",
                    "--no-first-run",
                    "--no-default-browser-check",
                ]
            )
            return
        except OSError:
            pass
    webbrowser.open(url)


def main() -> None:
    _ensure_stdio()
    preferred_port = int(os.environ.get("ORALL10_PORT", "8410"))
    if _is_orall10_running(preferred_port):
        _open_window(f"http://127.0.0.1:{preferred_port}", delay=0)
        return

    port = preferred_port if "ORALL10_PORT" in os.environ else _find_free_port(preferred_port)
    url = f"http://127.0.0.1:{port}"
    print(f"Iniciando Escala de Auxiliares (Orall10) em {url}")
    threading.Thread(target=_open_window, args=(url,), daemon=True).start()
    uvicorn.run(
        fastapi_app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        use_colors=False,
    )


if __name__ == "__main__":
    main()
