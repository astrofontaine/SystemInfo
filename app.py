from __future__ import annotations

import getpass
import json
import logging
import os
import subprocess
import time
import uuid
from pathlib import Path
from logging.handlers import RotatingFileHandler

from flask import Flask, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
SCRIPT_PATH = BASE_DIR / "scripts" / "collect_system_info.ps1"
LOG_DIR = BASE_DIR / "logs"
LOG_PATH = LOG_DIR / "systeminfo.log"
ALLOWED_SECTIONS = {"CPU", "RAM", "DISK", "OS", "GPU"}

app = Flask(__name__)


def configure_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    if any(isinstance(handler, RotatingFileHandler) for handler in app.logger.handlers):
        return
    file_handler = RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    file_handler.setFormatter(formatter)
    app.logger.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.propagate = False


configure_logging()


@app.get("/")
def index() -> str:
    return render_template("index.html")


@app.post("/collect")
def collect():
    request_id = str(uuid.uuid4())
    sections = request.form.getlist("sections")
    if not sections:
        app.logger.warning("request_id=%s validation_error=no_sections", request_id)
        return jsonify({"error": "Select at least one data category."}), 400

    normalized = [item.strip().upper() for item in sections if item.strip()]
    invalid = [item for item in normalized if item not in ALLOWED_SECTIONS]
    if invalid:
        app.logger.warning("request_id=%s validation_error=invalid_sections invalid=%s", request_id, ",".join(invalid))
        return jsonify({"error": f"Invalid section(s): {', '.join(invalid)}"}), 400

    cmd = [
        "powershell.exe",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(SCRIPT_PATH),
        "-Sections",
        ",".join(normalized),
    ]
    cmd_display = subprocess.list2cmdline(cmd)
    context = (
        "request_id=%s remote_addr=%s method=%s path=%s user=%s pid=%s cwd=%s script=%s sections=%s cmd=\"%s\""
    )
    app.logger.info(
        context,
        request_id,
        request.remote_addr,
        request.method,
        request.path,
        getpass.getuser(),
        os.getpid(),
        os.getcwd(),
        SCRIPT_PATH,
        ",".join(normalized),
        cmd_display,
    )

    started = time.monotonic()
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
    except subprocess.TimeoutExpired:
        elapsed = round(time.monotonic() - started, 3)
        app.logger.error("request_id=%s powershell_timeout elapsed_sec=%s", request_id, elapsed)
        return jsonify({"error": "Collection timed out."}), 504
    except FileNotFoundError:
        elapsed = round(time.monotonic() - started, 3)
        app.logger.exception("request_id=%s powershell_not_found elapsed_sec=%s", request_id, elapsed)
        return jsonify({"error": "powershell.exe not found. Run this on Windows."}), 500
    except subprocess.CalledProcessError as exc:
        elapsed = round(time.monotonic() - started, 3)
        stderr = (exc.stderr or "").strip()
        stdout = (exc.stdout or "").strip()
        app.logger.error(
            "request_id=%s powershell_failed returncode=%s elapsed_sec=%s stdout=%r stderr=%r",
            request_id,
            exc.returncode,
            elapsed,
            stdout,
            stderr,
        )
        return jsonify({"error": "Collection failed.", "details": stderr}), 500

    elapsed = round(time.monotonic() - started, 3)
    output = (result.stdout or "").strip()
    stderr = (result.stderr or "").strip()
    app.logger.info(
        "request_id=%s powershell_success returncode=%s elapsed_sec=%s stdout_len=%s stderr_len=%s stderr=%r",
        request_id,
        result.returncode,
        elapsed,
        len(output),
        len(stderr),
        stderr,
    )
    if not output:
        app.logger.error("request_id=%s empty_stdout", request_id)
        return jsonify({"error": "No output returned from PowerShell."}), 500

    try:
        data = json.loads(output)
    except json.JSONDecodeError:
        app.logger.error("request_id=%s json_decode_error raw_output=%r", request_id, output)
        return jsonify({"error": "Unexpected PowerShell output.", "raw": output}), 500

    return jsonify(data)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080, debug=False)
