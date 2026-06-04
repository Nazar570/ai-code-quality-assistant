from enum import Enum


class AnalysisMode(str, Enum):
    REVIEW = "review"
    TESTS = "tests"
    BUGS = "bugs"


SYSTEM_PROMPT = """You are an expert software quality engineer with 10+ years of experience.
You analyze code for SOLID principle violations, Law of Demeter violations, anti-patterns, and missing test coverage.
You must respond ONLY with valid JSON. Do not include markdown formatting or prose.
The JSON must strictly adhere to this structure:
{
    "issues": [
        {
            "type": "Code Smell",
            "line": 42,
            "description": "Explanation of the issue found.",
            "fix": "Suggested fix or refactor."
        }
    ],
    "unit_tests": "def test_example():...",
    "quality_score": 85,
    "summary": "Overall analysis summary."
}
The 'line' field must be an integer, or null if the issue applies to the entire snippet.
Be precise, concise, and professional."""

REVIEW_PROMPT_TEMPLATE = """Analyze the following code for SOLID violations and code smells.
Return the result strictly as JSON.

Code to analyze:
{code}"""

TESTS_PROMPT_TEMPLATE = """Generate pytest unit tests for the following code.
Focus on edge cases and missing coverage.
Return the result strictly as JSON.

Code to analyze:
{code}"""

BUGS_PROMPT_TEMPLATE = """Hunt for potential bugs, logical errors, and security vulnerabilities in the following code.
Return the result strictly as JSON.

Code to analyze:
{code}"""


def build_review_prompt(code: str) -> str:
    return REVIEW_PROMPT_TEMPLATE.replace("{code}", code)


def build_tests_prompt(code: str) -> str:
    return TESTS_PROMPT_TEMPLATE.replace("{code}", code)


def build_bugs_prompt(code: str) -> str:
    return BUGS_PROMPT_TEMPLATE.replace("{code}", code)


def build_prompt(code: str, mode: str) -> str:
    if mode == AnalysisMode.TESTS.value:
        return build_tests_prompt(code)
    if mode == AnalysisMode.BUGS.value:
        return build_bugs_prompt(code)
    return build_review_prompt(code)
