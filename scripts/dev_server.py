"""
Servidor local de desarrollo con Hot Reload (sin dependencias externas).
Vigila cambios en `src/` y `scripts/`, regenera el pipeline/dashboard automáticamente
y notifica al navegador vía Server-Sent Events (SSE) para recargar sin intervención manual.
"""
import http.server
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8050
WATCH_DIRS = [Path("src"), Path("scripts")]
DASHBOARD_FILE = Path("dashboard_ice_epm.html")

_lock = threading.Lock()
_version = str(time.time())


def _snapshot_mtimes() -> dict[str, float]:
    mtimes: dict[str, float] = {}
    for d in WATCH_DIRS:
        if d.exists():
            for p in d.rglob("*.py"):
                mtimes[str(p)] = p.stat().st_mtime
    if DASHBOARD_FILE.exists():
        mtimes[str(DASHBOARD_FILE)] = DASHBOARD_FILE.stat().st_mtime
    return mtimes


def _rebuild(changed_paths: list[str]) -> None:
    global _version
    env = os.environ.copy()
    env["PYTHONPATH"] = "."
    needs_pipeline = any(p.startswith("src" + os.sep) or "ejecutar_pipeline.py" in p for p in changed_paths)
    needs_dash = needs_pipeline or any("generar_dashboard.py" in p for p in changed_paths)

    if needs_pipeline:
        print("[HotReload] Cambios en lógica -> ejecutando pipeline...")
        subprocess.run([sys.executable, "scripts/ejecutar_pipeline.py"], env=env, check=False)
    if needs_dash:
        print("[HotReload] Regenerando dashboard_ice_epm.html...")
        subprocess.run([sys.executable, "scripts/generar_dashboard.py"], env=env, check=False)

    with _lock:
        _version = str(time.time())
    print(f"[HotReload] Listo (versión {_version}).")


def _watcher_loop() -> None:
    global _version
    prev = _snapshot_mtimes()
    while True:
        time.sleep(0.8)
        curr = _snapshot_mtimes()
        changed = [p for p, mt in curr.items() if prev.get(p) != mt]
        if changed:
            # Ignorar el propio cambio de dashboard_ice_epm.html si fue producto del rebuild
            py_changed = [p for p in changed if p.endswith(".py")]
            if py_changed:
                _rebuild(py_changed)
                curr = _snapshot_mtimes()
            else:
                with _lock:
                    _version = str(time.time())
            prev = curr


class DevHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return  # Silenciar logs HTTP verbosos

    def do_GET(self) -> None:
        if self.path == "/" or self.path == "/index.html":
            self.path = "/dashboard_ice_epm.html"
            return super().do_GET()

        if self.path == "/__version":
            with _lock:
                payload = json.dumps({"version": _version}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        super().do_GET()


def main() -> None:
    threading.Thread(target=_watcher_loop, daemon=True).start()
    server = http.server.ThreadingHTTPServer((HOST, PORT), DevHandler)
    print(f"Servidor con Hot Reload activo en http://{HOST}:{PORT}")
    print("Vigila cambios en src/, scripts/ y dashboard_ice_epm.html (Ctrl+C para salir).")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
        server.server_close()


if __name__ == "__main__":
    main()
