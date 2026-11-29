# Contributing / Kontribusi

1. Fork, branch, `pip install -e ".[dev]"`.
2. Run `ruff check .`, `ruff format .`, `pytest -q` before pushing.
3. Open a PR using the template.

## Rules
- Read `AGENTS.md`. It applies to humans and AI tools equally.
- Changes to `sysaide/core/safety.py` need a test and a written reason in the PR (what is being protected or unprotected, and why that is safe).
- Add every new string to both `en.json` and `id.json`.
- AI-assisted PRs are welcome if you have read and understood every line. PRs with unverified claims, invented APIs, or padding will be closed.

Bahasa Indonesia: aturan di atas berlaku sama. PR boleh dalam bahasa Indonesia atau Inggris.
