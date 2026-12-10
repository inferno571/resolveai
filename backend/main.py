"""Local ResolveAI API and compiled interface."""
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory
from resolveai.diagnose import GUIDES, REFERENCES, compare_paths, diagnose
from resolveai.model import HYDROGEN, TextRoute, settings
from resolveai.evidence import PASSAGES, catalog, retrieve

web_root = Path(__file__).resolve().parents[1] / "frontend" / "dist"
app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 256 * 1024


@app.get("/api/health")
def health():
    return {"name": "ResolveAI", "status": "running"}


@app.get("/api/sources")
def sources():
    return {"references": [{"title": title, "url": url} for title, url in REFERENCES.items()],
            "documents": catalog(), "passage_count": len(PASSAGES),
            "guide_count": len(GUIDES), "openrouter_model": settings().openrouter_model,
            "model_available": any(k.get_secret_value().strip() for k in
                                   (settings().gemini_api_key, settings().openrouter_api_key))}


def body_text(body, key, maximum):
    value = body.get(key) if isinstance(body, dict) else None
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= maximum:
        abort(422, f"Enter a {key} value between 1 and {maximum} characters.")
    return value.strip()


@app.post("/api/diagnose")
def resolution():
    body = request.get_json(silent=True)
    problem = body_text(body, "error", 12000)
    lab = body_text(body, "lab", 120) if body.get("lab") else ""
    route = TextRoute(body.get("model", HYDROGEN))
    result = diagnose(problem, body.get("use_model", True) is True, lab, route)
    return {**result, "model_used": route.used, "model_error": route.error}


@app.post("/api/sources/search")
def search_manuals():
    body = request.get_json(silent=True)
    query = body_text(body, "query", 320)
    return {"passages": retrieve(query, lab=body.get("lab"))}


@app.post("/api/interpreters")
def interpreters():
    body = request.get_json(silent=True)
    try:
        return compare_paths(body_text(body, "IDE path", 2048), body_text(body, "terminal path", 2048))
    except ValueError as err:
        abort(422, str(err))


@app.after_request
def cache_policy(response):
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(413)
@app.errorhandler(422)
def bad_input(error):
    return jsonify(detail=error.description), error.code


@app.get("/")
@app.get("/<path:path>")
def workspace(path="index.html"):
    return send_from_directory(web_root, path)
