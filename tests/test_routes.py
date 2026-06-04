from typing import Any
from unittest.mock import MagicMock, patch

from flask.testing import FlaskClient

ROUTE_INDEX = "/"
ROUTE_ANALYZE = "/analyze"
CONTENT_TYPE_TEXT = "text/plain"
KEY_CODE = "code"
KEY_MODE = "mode"
MODE_REVIEW = "review"
MOCK_CODE = "def hello(): pass"
HTTP_OK = 200
HTTP_BAD_REQUEST = 400
SCORE_PERFECT = 100


def test_index_returns_200(client: FlaskClient) -> None:
    response = client.get(ROUTE_INDEX)
    assert response.status_code == HTTP_OK


def test_analyze_non_json_returns_400(client: FlaskClient) -> None:
    response = client.post(
        ROUTE_ANALYZE,
        data=MOCK_CODE,
        content_type=CONTENT_TYPE_TEXT,
    )
    assert response.status_code == HTTP_BAD_REQUEST


def test_analyze_invalid_body_returns_400(client: FlaskClient) -> None:
    invalid_body: list[str] = ["not", "an", "object"]
    response = client.post(ROUTE_ANALYZE, json=invalid_body)
    assert response.status_code == HTTP_BAD_REQUEST


def test_analyze_missing_code_returns_400(client: FlaskClient) -> None:
    payload = {KEY_MODE: MODE_REVIEW}
    response = client.post(ROUTE_ANALYZE, json=payload)
    assert response.status_code == HTTP_BAD_REQUEST


@patch("app.routes.GeminiClient")
def test_analyze_success_returns_200(
    mock_client_class: MagicMock,
    client: FlaskClient,
) -> None:
    mock_instance = MagicMock()
    mock_instance.analyze.return_value = {
        "issues": [],
        "unit_tests": "",
        "quality_score": SCORE_PERFECT,
        "summary": "Perfect",
    }
    mock_client_class.return_value = mock_instance

    payload: dict[str, Any] = {
        KEY_CODE: MOCK_CODE,
        KEY_MODE: MODE_REVIEW,
    }

    response = client.post(ROUTE_ANALYZE, json=payload)

    assert response.status_code == HTTP_OK
    assert response.is_json
    assert response.get_json()["quality_score"] == SCORE_PERFECT
