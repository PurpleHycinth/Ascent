import os
import socket
import sys
import threading
import webbrowser

import streamlit.web.cli as stcli


def resource_path(relative_path):
    # Works both in dev and inside a PyInstaller onefile bundle
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def user_data_dir():
    # A location every non-admin user can always write to, on Windows and macOS.
    # This is where Streamlit's config/cache and any app-generated files should live -
    # NEVER write next to the exe itself (that folder may be read-only, e.g. Program Files).
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
    else:
        base = os.path.expanduser("~/Library/Application Support") if sys.platform == "darwin" \
            else os.path.expanduser("~/.local/share")
    path = os.path.join(base, "ASCENT")
    os.makedirs(path, exist_ok=True)
    return path


def free_port(preferred=8501):
    # If 8501 is already taken (another copy running, or another app), pick any free port
    # instead of failing - avoids a confusing "won't start" symptom that looks like a permissions issue.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", preferred))
            return preferred
        except OSError:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]


def open_browser(port):
    webbrowser.open(f"http://localhost:{port}")


if __name__ == "__main__":
    # Redirect Streamlit's config/cache to a guaranteed-writable per-user folder.
    # This is what most often causes "needs admin" symptoms: Streamlit tries to write
    # ~/.streamlit under whatever HOME resolves to, which can be wrong/locked in some
    # corporate Windows environments or when launched from a read-only install location.
    data_dir = user_data_dir()
    os.environ.setdefault("STREAMLIT_CONFIG_DIR", os.path.join(data_dir, ".streamlit"))
    os.environ.setdefault("XDG_CACHE_HOME", os.path.join(data_dir, "cache"))

    app_path = resource_path("app.py")
    port = free_port(8501)

    threading.Timer(1.5, open_browser, args=(port,)).start()

    sys.argv = [
        "streamlit",
        "run",
        app_path,
        "--global.developmentMode=false",
        f"--server.port={port}",
        "--server.address=127.0.0.1",   # loopback-only: never triggers the Windows Firewall prompt
        "--server.headless=true",
        "--browser.gatherUsageStats=false",
        "--server.enableXsrfProtection=false",
    ]
    sys.exit(stcli.main())