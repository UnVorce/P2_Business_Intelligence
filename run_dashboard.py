"""
run_dashboard.py
----------------
Starts a lightweight local HTTP server for the Cyberpunk 2077 Web Dashboard (web/)
and opens it in your default browser.

Usage:
    python run_dashboard.py
"""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
import webbrowser

PORT = 8050
WEB_DIR = Path(__file__).resolve().parent / "web"


def main() -> None:
    handler = partial(SimpleHTTPRequestHandler, directory=str(WEB_DIR))
    server = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    url = f"http://127.0.0.1:{PORT}"
    print(f"Project 2 Dashboard running at {url}")
    print("Press Ctrl+C to stop.")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()


if __name__ == "__main__":
    main()
