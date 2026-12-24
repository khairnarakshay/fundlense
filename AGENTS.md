# FundLense coding guide

These instructions apply throughout the repository. Start from the directory containing `manage.py`.

## Before editing

- Check `git status --short` and inspect relevant diffs. Preserve existing edits and untracked work. Some bytecode is tracked, so use Python's `-B` option and leave generated files out of changes.
- Use [ARCHITECTURE.md](ARCHITECTURE.md) for orientation and [README.md](README.md) for the AI design. Confirm active behavior in settings, URL patterns, callers and tests. The Django package is spelled `FundLens`.
- For substantial changes, inspect dependencies, outline affected files, contracts and data impact, then wait for approval before editing unless the user has already authorized the plan. Keep changes focused and explain new dependencies.

## Codex workflows

- To propose a new endpoint, use [create-django-api](.agents/skills/create-django-api/SKILL.md). Example request: `$create-django-api Add a paginated endpoint for the signed-in user's holdings.`
- For delegated frontend work, explicitly request the [front_developer agent](.codex/agents/front-developer.toml). Example request: `Use the front_developer subagent to review the chat history page on mobile.`
- For ordinary changes, use the relevant task skill below. Keep shared utilities in `core` only when multiple apps need them. Keep business rules in the owning app and preserve existing API contracts unless the requested change requires otherwise.

## Find the owner

| Area | Entry points |
| --- | --- |
| Routes and configuration | `FundLens/urls.py`, `FundLens/settings.py` |
| Identity and access | `accounts` for users and OTP, `permission` for roles, `core` for authentication and shared utilities |
| Fund data | `mutual_fund` for schemes, NAV history and imports |
| Statements and valuations | `cas_parser` for ingestion and scheme resolution, `portfolio` for analytics and dashboard APIs |
| AI and knowledge | `ai_intelligence` for analysis, chat, retrieval and providers |
| Pages | `frontend` for Django views, templates and browser JavaScript |

## Task skills

Read the matching workflow when working in these areas. For changes spanning multiple layers, trace the contract across them.

- [Django APIs](.agents/skills/fundlense-api/SKILL.md) covers serializers, services, ownership and responses.
- [Frontend](.agents/skills/fundlense-frontend/SKILL.md) covers page wiring, authenticated requests and UI checks.
- [AI chat and retrieval](.agents/skills/fundlense-ai/SKILL.md) covers grounding, isolation and offline tests.

## Protect financial data

- Keep secrets, OTPs, PANs, tokens, private chats and statements out of logs, fixtures, commits and responses to the developer. Use synthetic data. Treat `.env` and `cas_statements/` as private.
- Scope private reads and writes to the authenticated owner. Check related objects as well as the parent. Preserve existing authentication and authorization.
- Compute metrics in Python. Preserve the existing precision, rounding, cash-flow signs and valuation dates. For calculation changes, include a small example with independently computed expectations and cover missing NAV or empty holdings where relevant.
- Inspect migration dependencies before changing models. Include and review migrations for schema changes. Get explicit approval before destructive database operations. Keep imports, reindexing and live provider calls out of routine verification.

## Run and verify

Use a compatible virtual environment with `python -m pip install -r requirements.txt` for setup. Check local configuration before connecting to PostgreSQL. See [Windows pgvector setup](pgvector_windows.md) or [Linux pgvector setup](pgvector_linux.md). Use an isolated test database for database tests.

```sh
python -B manage.py check
python -B manage.py test ai_intelligence.tests.tests_chat_service
python -B manage.py test frontend.tests
python -B manage.py makemigrations --check --dry-run
python -B manage.py runserver
```

Choose test labels for the changed behavior. The examples target chat and pages. Prefer explicit AI module labels because both `ai_intelligence/tests.py` and `ai_intelligence/tests/` exist. Run the migration check for model changes and the local server for interactive checks.

Review new files and run `git diff --check` plus `git status --short`. Summarize behavior changes, checks actually run, blockers and remaining risks.
