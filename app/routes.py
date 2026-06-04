from typing import Any

from flask import Blueprint, Response, jsonify, render_template, request

from app.gemini import GeminiClient

main_bp = Blueprint("main", __name__)

KEY_CODE = "code"
KEY_MODE = "mode"
DEFAULT_MODE = "review"
ERROR_INVALID_CONTENT = "Request must be application/json."
ERROR_INVALID_BODY = "Request JSON must be an object."
ERROR_MISSING_CODE = "Code is required in the request body."
HTTP_BAD_REQUEST = 400
HTTP_OK = 200


@main_bp.route("/", methods=["GET"])
def index() -> str:
    return render_template("index.html")


@main_bp.route("/health", methods=["GET"])
def health() -> tuple[Response, int]:
    return jsonify({"status": "ok"}), HTTP_OK


@main_bp.route("/analyze", methods=["POST"])
def analyze() -> tuple[Response, int] | Response:
    if not request.is_json:
        return _build_error(ERROR_INVALID_CONTENT, HTTP_BAD_REQUEST)

    data: Any = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _build_error(ERROR_INVALID_BODY, HTTP_BAD_REQUEST)

    code: str = str(data.get(KEY_CODE, "")).strip()
    mode: str = str(data.get(KEY_MODE, DEFAULT_MODE))

    if not code:
        return _build_error(ERROR_MISSING_CODE, HTTP_BAD_REQUEST)

    client = GeminiClient()
    result = client.analyze(code, mode)
    return jsonify(result)


def _build_error(message: str, status: int) -> tuple[Response, int]:
    error_response = {
        "issues": [],
        "unit_tests": "",
        "quality_score": 0,
        "summary": message,
    }
    return jsonify(error_response), status
