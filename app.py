"""Web page for the research crew."""

from __future__ import annotations

import logging
import os
import re
import secrets
from datetime import datetime
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, session

MAX_QUESTION = 500
REPORT_NAME = re.compile(r"[\w -]+\.md")
log = logging.getLogger(__name__)


def create_app(reports: Path, research, answer) -> Flask:
    """The two functions are passed in, so the tests can run without a language model."""
    app = Flask(__name__)
    # Without SECRET_KEY, a new one is made at each start and open chats are forgotten.
    app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    app.config.update(SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=64 * 1024)
    reports.mkdir(parents=True, exist_ok=True)

    def report_path(name: str) -> Path:
        path = reports / name
        if not REPORT_NAME.fullmatch(name) or not path.is_file():
            abort(404)
        return path

    @app.get("/")
    def home():
        session.clear()
        return render_template("index.html")

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.post("/chats")
    def new_chat():
        session.clear()
        return "", 204

    @app.get("/reports")
    def list_reports():
        return jsonify(sorted((p.name for p in reports.glob("*.md")), reverse=True))

    @app.get("/reports/<name>")
    def open_report(name: str):
        content = report_path(name).read_text(encoding="utf-8")
        session["report"] = name
        return jsonify(content=content)

    @app.post("/messages")
    def message():
        text = str((request.get_json(silent=True) or {}).get("text", "")).strip()
        if not text or len(text) > MAX_QUESTION:
            return jsonify(error=f"Write a question of up to {MAX_QUESTION} characters."), 400
        current = session.get("report")
        try:
            if current and (reports / current).is_file():
                return jsonify(text=answer((reports / current).read_text(encoding="utf-8"), text), kind="answer")
            report = research(text)
        except Exception:
            log.exception("The language model failed")
            return jsonify(error="The language model didn't answer. Check that Ollama is running, then try again."), 502
        topic = re.sub(r"[^A-Za-z0-9 -]", "", text)[:40].strip() or "report"
        name = f"{datetime.now():%Y-%m-%d_%H-%M-%S}_{topic}.md"
        (reports / name).write_text(f"# {text}\n\n{report}\n", encoding="utf-8")
        session["report"] = name
        return jsonify(text=report, kind="report")

    return app


def main() -> None:
    from waitress import serve

    from crew import answer, research

    logging.basicConfig(level=logging.INFO)
    host, port = os.getenv("HOST", "127.0.0.1"), int(os.getenv("PORT", "5000"))
    print(f"Open http://localhost:{port}")
    serve(create_app(Path(os.getenv("REPORTS_DIR", "reports")), research, answer), host=host, port=port)


if __name__ == "__main__":
    main()
