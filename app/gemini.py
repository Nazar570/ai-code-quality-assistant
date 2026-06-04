import json
from typing import Any

import requests

from app.config import get_settings
from app.prompts import SYSTEM_PROMPT, AnalysisMode, build_prompt

EMPTY_STRING = ""
ERROR_SCORE = 0
MAX_SCORE = 100
REQUEST_TIMEOUT = 30

KEY_ISSUES = "issues"
KEY_UNIT_TESTS = "unit_tests"
KEY_QUALITY_SCORE = "quality_score"
KEY_SUMMARY = "summary"

KEY_TYPE = "type"
KEY_LINE = "line"
KEY_DESCRIPTION = "description"
KEY_FIX = "fix"

ERROR_NO_CODE = "No code provided for analysis."
ERROR_DECODE = "Failed to parse model response into JSON."
ERROR_EMPTY_MODEL_RESPONSE = "Model returned an empty response."
UNKNOWN_TYPE = "Unknown"


class GeminiClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def analyze(self, code: str, mode: str) -> dict[str, Any]:
        clean_code = code.strip()
        if not clean_code:
            return self._build_error_response(ERROR_NO_CODE)

        safe_mode = mode if mode in {item.value for item in AnalysisMode} else AnalysisMode.REVIEW.value
        prompt = build_prompt(clean_code, safe_mode)
        full_prompt = f"{SYSTEM_PROMPT}\n\n{prompt}"

        try:
            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": full_prompt,
                            }
                        ]
                    }
                ]
            }
            response = requests.post(
                self._build_url(),
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=REQUEST_TIMEOUT,
            )
            data = response.json()
        except requests.RequestException as error:
            return self._build_error_response(str(error))
        except ValueError:
            return self._build_error_response(ERROR_DECODE)

        if not response.ok:
            return self._build_error_response(self._extract_api_error(data))

        text = self._extract_text(data)
        if not text:
            return self._build_error_response(ERROR_EMPTY_MODEL_RESPONSE)

        return self._parse_json(text)

    def _build_url(self) -> str:
        model_name = self.settings.model_name
        api_key = self.settings.gemini_api_key
        return f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"

    def _extract_api_error(self, data: dict[str, Any]) -> str:
        error = data.get("error")
        if not isinstance(error, dict):
            return "Upstream Gemini API error."
        message = error.get("message")
        if isinstance(message, str) and message.strip():
            return message.strip()
        return "Upstream Gemini API error."

    def _extract_text(self, data: dict[str, Any]) -> str:
        candidates = data.get("candidates")
        if not isinstance(candidates, list) or not candidates:
            return EMPTY_STRING

        first_candidate = candidates[0]
        if not isinstance(first_candidate, dict):
            return EMPTY_STRING

        content = first_candidate.get("content")
        if not isinstance(content, dict):
            return EMPTY_STRING

        parts = content.get("parts")
        if not isinstance(parts, list):
            return EMPTY_STRING

        text_chunks: list[str] = []
        for part in parts:
            if isinstance(part, dict):
                text = part.get("text")
                if isinstance(text, str):
                    text_chunks.append(text)

        return "\n".join(text_chunks).strip()

    def _parse_json(self, text: str) -> dict[str, Any]:
        clean_text = self._strip_markdown_fences(text)

        try:
            result = json.loads(clean_text)
        except json.JSONDecodeError:
            return self._build_error_response(ERROR_DECODE)

        if not isinstance(result, dict):
            return self._build_error_response(ERROR_DECODE)

        return self.normalize_response(result)

    def _strip_markdown_fences(self, text: str) -> str:
        clean_text = text.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        elif clean_text.startswith("```"):
            clean_text = clean_text[3:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]
        return clean_text.strip()

    def normalize_response(self, data: dict[str, Any]) -> dict[str, Any]:
        issues_raw = data.get(KEY_ISSUES, [])
        normalized_issues: list[dict[str, Any]] = []

        if isinstance(issues_raw, list):
            for issue in issues_raw:
                if isinstance(issue, dict):
                    normalized_issues.append(self._normalize_issue(issue))

        score = self._normalize_score(data.get(KEY_QUALITY_SCORE))
        unit_tests = data.get(KEY_UNIT_TESTS, EMPTY_STRING)
        summary = data.get(KEY_SUMMARY, EMPTY_STRING)

        return {
            KEY_ISSUES: normalized_issues,
            KEY_UNIT_TESTS: unit_tests if isinstance(unit_tests, str) else EMPTY_STRING,
            KEY_QUALITY_SCORE: score,
            KEY_SUMMARY: summary if isinstance(summary, str) else EMPTY_STRING,
        }

    def _normalize_score(self, value: Any) -> int:
        try:
            score = int(value)
        except (TypeError, ValueError):
            return ERROR_SCORE
        return max(ERROR_SCORE, min(MAX_SCORE, score))

    def _normalize_issue(self, issue: dict[str, Any]) -> dict[str, Any]:
        line_value = issue.get(KEY_LINE)
        try:
            line_int = int(line_value) if line_value is not None else None
        except (TypeError, ValueError):
            line_int = None

        issue_type = issue.get(KEY_TYPE, UNKNOWN_TYPE)
        description = issue.get(KEY_DESCRIPTION, EMPTY_STRING)
        fix = issue.get(KEY_FIX, EMPTY_STRING)

        return {
            KEY_TYPE: issue_type if isinstance(issue_type, str) else UNKNOWN_TYPE,
            KEY_LINE: line_int,
            KEY_DESCRIPTION: description if isinstance(description, str) else EMPTY_STRING,
            KEY_FIX: fix if isinstance(fix, str) else EMPTY_STRING,
        }

    def _build_error_response(self, error_message: str) -> dict[str, Any]:
        return {
            KEY_ISSUES: [],
            KEY_UNIT_TESTS: EMPTY_STRING,
            KEY_QUALITY_SCORE: ERROR_SCORE,
            KEY_SUMMARY: error_message,
        }
