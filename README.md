# AI Code Quality Assistant

Web application for software quality analysis powered by Gemini. Built as a university project for the Software Testing and Quality Assurance course, it uses a Flask backend to accept a code snippet and an analysis mode, build a task-specific prompt, send it to Gemini, normalize the response into a fixed JSON schema, and return structured results to the browser. The frontend renders quality score, issue cards with line numbers and fixes, and generated pytest tests inside a simple tabbed UI built with HTML, CSS, JavaScript and CodeMirror.

## Stack

Backend: Flask + Pydantic Settings  
LLM: Gemini 2.5 Flash  
Prompting: task-specific prompts for review, test generation and bug hunting  
Frontend: HTML + CSS + vanilla JavaScript  
Editor: CodeMirror 6  
API client: Gemini integration with normalized JSON responses  
Containerization: Docker + Docker Compose  
Quality: ruff, black, mypy, pytest, pre-commit  
CI: GitHub Actions  
Dependency updates: Dependabot  

## Setup

```bash
git clone https://github.com/Nazar570/ai-code-quality-assistant.git
cd ai-code-quality-assistant

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

Copy the local env file and add your Gemini API key:

```bash
cp .env.example .env
```

Example:

```env
GEMINI_API_KEY=your_real_key_here
MODEL_NAME=gemini-2.5-flash
FLASK_APP=app:create_app
FLASK_ENV=development
FLASK_DEBUG=false
SECRET_KEY=change-me
```

Get the key from: https://aistudio.google.com/app/apikey

## Running locally

Start the Flask app:

```bash
flask --app app:create_app run --host 0.0.0.0 --port 5001
```

Open the UI at:

```text
http://localhost:5001
```

## Docker

Run the application through Docker Compose:

```bash
docker compose up --build
```

Stop it with:

```bash
docker compose down
```

The container exposes the app on:

```text
http://localhost:5001
```

## Endpoints

### API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | liveness check |
| POST | /analyze | analyze code in one of the supported modes |

Example request:

```bash
curl -X POST http://localhost:5001/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "code": "def append_item(item, items=[]):\n    items.append(item)\n    return items",
    "mode": "bugs"
  }'
```

Supported modes:

- `review`
- `tests`
- `bugs`

The response is normalized into a stable schema:

```json
{
  "issues": [
    {
      "type": "Mutable Default Argument",
      "line": 1,
      "description": "Using a mutable default argument can cause shared state across calls.",
      "fix": "Use None as the default and create a new list inside the function."
    }
  ],
  "unit_tests": "",
  "quality_score": 35,
  "summary": "The function contains a mutable default argument that can lead to unexpected behavior."
}
```

## Prompt flow

The app supports three focused analysis paths:

- **Code Review** — checks SOLID violations, Law of Demeter violations, anti-patterns and code smells
- **Test Generator** — generates pytest tests with edge cases and missing coverage in mind
- **Bug Hunter** — flags logical errors, mutable defaults, risky patterns and potential vulnerabilities

Each mode uses its own prompt builder and the model is instructed to return JSON only, so the frontend can render the output without post-processing raw prose.

## Tests

Run unit tests:

```bash
pytest
```

Run the full quality gate the same way CI does:

```bash
make check
```

That runs:

```text
ruff + black --check + mypy + pytest
```

## CI

GitHub Actions runs the checks on every push and pull request to `main` and `master`:

- ruff
- black --check
- mypy
- pytest with coverage

## Manual checks

Health check:

```bash
curl -s http://127.0.0.1:5001/health | python3 -m json.tool
```

Review mode:

```bash
curl -s -X POST http://127.0.0.1:5001/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "code": "class UserManager:\n    def __init__(self):\n        self.db = DatabaseConnection()\n\n    def process_user(self, user_data):\n        self.db.save(user_data)\n        self.send_email(user_data[\"email\"])\n        self.update_analytics(user_data)\n\n    def send_email(self, email):\n        pass\n\n    def update_analytics(self, data):\n        pass",
    "mode": "review"
  }' | python3 -m json.tool
```

Test generation mode:

```bash
curl -s -X POST http://127.0.0.1:5001/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "code": "def calculate_discount(price: float, discount_pct: float) -> float:\n    if price < 0:\n        raise ValueError(\"Price cannot be negative\")\n    if not 0 <= discount_pct <= 100:\n        raise ValueError(\"Discount must be between 0 and 100\")\n    return price * (1 - discount_pct / 100)",
    "mode": "tests"
  }' | python3 -m json.tool
```

Bug hunting mode:

```bash
curl -s -X POST http://127.0.0.1:5001/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "code": "def append_item(item, items=[]):\n    items.append(item)\n    return items",
    "mode": "bugs"
  }' | python3 -m json.tool
```