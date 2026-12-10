"""Rowcheck's synchronous HTTP interface. Each upload is processed in memory."""
from pathlib import Path
from flask import Flask, abort, jsonify, request, send_from_directory

from rowcheck.inspect_file import DELIMITERS, MAX_BYTES, inspect_bytes
from rowcheck.model import settings
from rowcheck.references import SOURCES, lookup

web_root = Path(__file__).resolve().parents[1] / "frontend" / "dist"
app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = MAX_BYTES


@app.get("/api/health")
def health():
    return {"name": "Rowcheck", "status": "running"}


@app.get("/api/sources")
def sources():
    return {"sources": list(SOURCES.values()),
            "model_available": bool(settings().openrouter_api_key.get_secret_value().strip())}


@app.post("/api/references")
def references():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, "Submit a documentation question.")
    question = body.get("question")
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 320:
        abort(422, "Enter a question of 1 to 320 characters.")
    return lookup(question.strip(), body.get("use_model") is True)


def check_upload(export=False):
    dialect = request.args.get("dialect", "auto")
    if dialect not in {"auto", *DELIMITERS}:
        abort(422, "Choose a supported separator.")
    try:
        return inspect_bytes(request.get_data(cache=False), dialect, export)
    except ValueError as exc:
        abort(422, str(exc))


@app.post("/api/inspect")
def inspect():
    return check_upload()


@app.post("/api/normalize")
def normalize():
    data = check_upload(export=True)
    if not isinstance(data, bytes):
        abort(409, "A corrected copy is available only for a verified format change.")
    return app.response_class(data, mimetype="text/csv", headers={
        "Content-Disposition": 'attachment; filename="corrected.csv"'})


@app.after_request
def cache_policy(response):
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(400)
@app.errorhandler(409)
@app.errorhandler(413)
@app.errorhandler(422)
def bad_input(error):
    message = "Choose a file of 2 MiB or less." if error.code == 413 else error.description
    return jsonify(detail=message), error.code


@app.get("/")
@app.get("/<path:path>")
def workspace(path="index.html"):
    return send_from_directory(web_root, path)
