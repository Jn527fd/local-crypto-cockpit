# Contributing

Thanks for taking a look at Local Crypto Cockpit. This project is a local-first crypto dashboard and product lab, so contributions should preserve privacy, testability, and clear user-facing behavior.

## Development Principles

- Keep the app useful when running locally with Docker Compose.
- Prefer small, readable changes over broad rewrites.
- Avoid adding external services unless they are optional and disabled by default.
- Use environment variables for configuration.
- Do not commit secrets, local databases, model artifacts, or generated cache files.
- Keep prediction and market briefing features transparent about their limitations.

## Setup

Install runtime and development dependencies:

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m playwright install chromium
```

Run the app:

```bash
python app.py
```

Or run it with Docker:

```bash
docker compose up --build
```

## Quality Gate

Before opening a pull request, run:

```bash
python scripts/quality_check.py
```

Useful focused checks:

```bash
python -m unittest discover -s tests
python -m unittest discover -s tests_browser
node --check static/app.js
docker compose build
docker compose run --rm app python scripts/smoke_check.py
```

## Pull Request Checklist

- The change is scoped to one clear behavior or documentation improvement.
- Unit, integration, or browser tests were added when behavior changed.
- The app still works without live exchange credentials or committed secrets.
- New user-facing behavior is documented in `README.md` or `docs/architecture.md` when relevant.
- Financial prediction features include appropriate caveats and fallbacks.

## Reporting Issues

When reporting a bug, include:

- Your operating system.
- Whether you ran with Docker Compose or local Python.
- The command you ran.
- The browser and viewport if the issue is visual.
- Any relevant terminal output, excluding secrets.
