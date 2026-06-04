from typing import Any
from unittest.mock import MagicMock, patch

from app.gemini import GeminiClient

MOCK_CODE = "def test(): pass"
EMPTY_CODE = ""
INVALID_MODE = "invalid_mode_xyz"
VALID_MODE = "review"

KEY_QUALITY_SCORE = "quality_score"
KEY_ISSUES = "issues"
KEY_LINE = "line"
KEY_UNIT_TESTS = "unit_tests"
KEY_SUMMARY = "summary"

SCORE_OVER_MAX = 150
SCORE_UNDER_MIN = -50
SCORE_EXPECTED = 80
MAX_SCORE = 100
MIN_SCORE = 0
EXPECTED_LINE = 42

MOCK_MARKDOWN_JSON = """```json
{
  "issues": [],
  "unit_tests": "tests",
  "quality_score": 80,
  "summary": "good"
}
```"""

MOCK_INVALID_JSON = "This is not JSON at all."
KEYWORD_SOLID = "SOLID"


def build_mock_response(ok: bool = True, payload: dict[str, Any] | None = None) -> MagicMock:
    response = MagicMock()
    response.ok = ok
    response.json.return_value = payload or {}
    return response


def test_analyze_empty_code_returns_error() -> None:
    client = GeminiClient()
    result = client.analyze(EMPTY_CODE, VALID_MODE)
    assert result[KEY_QUALITY_SCORE] == MIN_SCORE
    assert "No code provided" in result[KEY_SUMMARY]


@patch("app.gemini.requests.post")
def test_analyze_invalid_mode_falls_back(mock_post: MagicMock) -> None:
    mock_post.return_value = build_mock_response(
        payload={
            "candidates": [
                {"content": {"parts": [{"text": '{"issues":[],"unit_tests":"","quality_score":70,"summary":"ok"}'}]}}
            ]
        }
    )

    client = GeminiClient()
    client.analyze(MOCK_CODE, INVALID_MODE)

    json_payload = mock_post.call_args.kwargs["json"]
    prompt_text = json_payload["contents"][0]["parts"][0]["text"]
    assert KEYWORD_SOLID in prompt_text


@patch("app.gemini.requests.post")
def test_markdown_json_parsed_correctly(mock_post: MagicMock) -> None:
    mock_post.return_value = build_mock_response(
        payload={"candidates": [{"content": {"parts": [{"text": MOCK_MARKDOWN_JSON}]}}]}
    )

    client = GeminiClient()
    result = client.analyze(MOCK_CODE, VALID_MODE)

    assert result[KEY_QUALITY_SCORE] == SCORE_EXPECTED
    assert result[KEY_UNIT_TESTS] == "tests"


@patch("app.gemini.requests.post")
def test_invalid_json_returns_error(mock_post: MagicMock) -> None:
    mock_post.return_value = build_mock_response(
        payload={"candidates": [{"content": {"parts": [{"text": MOCK_INVALID_JSON}]}}]}
    )

    client = GeminiClient()
    result = client.analyze(MOCK_CODE, VALID_MODE)

    assert result[KEY_QUALITY_SCORE] == MIN_SCORE
    assert "Failed to parse" in result[KEY_SUMMARY]


def test_normalization_clamps_score() -> None:
    client = GeminiClient()

    result_high = client.normalize_response({KEY_QUALITY_SCORE: SCORE_OVER_MAX})
    assert result_high[KEY_QUALITY_SCORE] == MAX_SCORE

    result_low = client.normalize_response({KEY_QUALITY_SCORE: SCORE_UNDER_MIN})
    assert result_low[KEY_QUALITY_SCORE] == MIN_SCORE


def test_invalid_issue_line_becomes_null() -> None:
    client = GeminiClient()
    data: dict[str, Any] = {KEY_ISSUES: [{KEY_LINE: "not-an-int"}]}

    result = client.normalize_response(data)

    assert result[KEY_ISSUES][0][KEY_LINE] is None


def test_valid_issue_line_parsed() -> None:
    client = GeminiClient()
    data: dict[str, Any] = {KEY_ISSUES: [{KEY_LINE: str(EXPECTED_LINE)}]}

    result = client.normalize_response(data)

    assert result[KEY_ISSUES][0][KEY_LINE] == EXPECTED_LINE


@patch("app.gemini.requests.post")
def test_upstream_api_error_returns_stable_schema(mock_post: MagicMock) -> None:
    mock_post.return_value = build_mock_response(
        ok=False,
        payload={"error": {"message": "API key not valid"}},
    )

    client = GeminiClient()
    result = client.analyze(MOCK_CODE, VALID_MODE)

    assert result == {
        "issues": [],
        "unit_tests": "",
        "quality_score": 0,
        "summary": "API key not valid",
    }
