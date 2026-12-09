# FundLense Architecture

This document describes the architecture **verified from the current source tree**. It does not assume that incomplete or commented code is active. Statements labeled **Unverified** or **Assumption** are not established facts.

## 1. Project and runtime overview

FundLense is a Django 6.1/Django REST Framework backend with server-rendered Django templates in `frontend/`. The project name/package is `FundLens`, while the product and some module comments use the name `FundLense`.

The project root contains:

- `FundLens/`: Django project settings, root URL routing, WSGI/ASGI entry points.
- `accounts/`: custom user model and email/OTP authentication.
- `permission/`: module, permission, role, and user-override models.
- `core/`: shared base models, authentication, OTP hashing, response envelope, pagination, choices, and email templates.
- `mutual_fund/`: mutual-fund master data, NAV history, return statistics, portfolio-statistics data, and data-import management commands.
- `cas_parser/`: CAS PDF ingestion, parsed statement storage, ownership checks, and scheme resolution.
- `portfolio/`: portfolio aggregation, transaction filtering, value-history, XIRR/SIP helpers, and dashboard APIs.
- `ai_intelligence/`: deterministic portfolio analysis, LLM integrations, RAG, vector storage, memory scaffolding, and AI APIs.
- `frontend/`: Django templates, static JavaScript, and page routes.
- `cas_statements/`: uploaded or sample PDF files under date/product directories.
- `manage.py`: Django management entry point.
- `requirements.txt`: Python dependencies.
- `.env`: local environment configuration; `.gitignore` excludes it.

`FundLens/settings.py` adds `accounts`, `permission`, `core`, `mutual_fund`, `cas_parser`, `frontend`, and `ai_intelligence` to `INSTALLED_APPS`. It does **not** include `portfolio` in `INSTALLED_APPS`, although `portfolio/` is included explicitly by the root URL configuration and imports CAS models/services.

### Verified runtime facts

- PostgreSQL is the configured database, with database name `lense`, host `localhost`, and timezone `Asia/Kolkata` in a connection option.
- `settings.py` has `DEBUG = True`, permits all hosts, and enables Django CORS broadly.
- The custom user model is `accounts.User`.
- Time zone handling is enabled with `USE_TZ = True`; Django `TIME_ZONE` is UTC.
- `django.contrib.postgres` and `pgvector` support pgvector-backed AI models.
- DRF authentication defaults to cookie JWT, bearer JWT, session, basic, and token authentication.
- DRF's global default permission is `IsAuthenticated`.
- Static files include `frontend/static/`.

## 2. Django applications and responsibilities

### `accounts`

`accounts/models.py` defines:

- `User`, extending `django.contrib.auth.models.AbstractUser`.
- `OTP`, with a unique `(user, otp_type)` constraint.

`User` adds middle name, mobile, email verification state, PAN, audit timestamps, and a many-to-many relationship to `permission.Role`.

`OTP` stores a hashed OTP, purpose, resend/attempt counters, expiry, verification state, and timestamps.

`accounts/views.py` implements signup, OTP resend/verification, login, logout, forgot-password, and set-password API views. `accounts/serializers.py` provides request validation. `accounts/services/otp_services.py` owns OTP creation and validation. `accounts/portfolio_parser.py` exists, but no import or URL reference was found in the inspected source; its runtime role is **Unverified**.

### `permission`

`permission/models.py` defines `Module`, `Permission`, `Role`, and `UserPermission`. Roles relate to users through `accounts.User.roles`, and roles relate to permissions through many-to-many fields.

The app is installed and its models are migrated, but no custom permission class or view-level role/permission authorization was found in the inspected source. It should therefore be described as a data model/subsystem, not as an enforced authorization layer.

### `core`

`core/` contains shared infrastructure:

- `core/models.py`: abstract `BaseModel` with timestamps and created/updated users.
- `core/response.py`: centralized `api_response(st, msg, data=None, pagination=None)`.
- `core/authenticate.py`: cookie-aware JWT authentication.
- `core/pagination.py`: shared list pagination and allowed page sizes.
- `core/otp_hash.py`: keyed HMAC-SHA256 OTP hashing and constant-time verification.
- `core/choices.py`: shared plan, option, fund type, risk, RTA, and OTP choices.
- `core/mail_otp_templates.py`: SMTP OTP email delivery.

### `mutual_fund`

`mutual_fund/models.py` owns the mutual-fund catalog and market-data models:

- `FundCategory`
- `FundSubCategory`
- `MutualFundAMC`
- `MutualFundMaster`
- `MutualFundsScheme`
- `MutualFundPortfolioStat`
- `MutualFundNAV`
- `MutualFundReturnStat`
- `MutualFundNavSyncLog`

Important relationships:

- AMC → fund masters via `fund_house`.
- Fund subcategory → fund masters via `category`.
- Fund master → schemes.
- One NAV row per `(scheme, nav_date)`.
- One portfolio-stat row and one return-stat row per scheme.
- NAV sync logs are keyed by NAV date, not by scheme.

The app exposes scheme search/filter and NAV-history APIs. It also contains management commands for external master-data and NAV synchronization.

### `cas_parser`

`cas_parser/models.py` stores uploaded and parsed statements:

- `CASStatement` is owned by a user.
- `CASFolio` belongs to a statement.
- `CASSchemeHolding` belongs to a folio and may link to a `MutualFundsScheme`; the link is nullable.
- `CASValuation` belongs to a holding.
- `CASTransaction` belongs to a holding.

The upload, statement, transaction, summary, allocation, and value-history APIs are under this app in `cas_parser/urls.py`.

### `portfolio`

`portfolio/` has no models of its own. It reads the CAS and mutual-fund models and provides shared portfolio services plus an API surface.

Important shared services in `portfolio/services/api_services/`:

- `holdings.py`: current-holding de-duplication and valuation/cost/live-value helpers.
- `allocation.py`: AMC and asset-type allocation.
- `insights.py`: top and needs-attention holdings.
- `returns_by_category.py`: category-return summaries.
- `value_history.py`: invested and NAV-valued portfolio history.

Both `portfolio/urls.py` and `cas_parser/urls.py` register overlapping portfolio endpoints. The root URL configuration exposes them under `/portfolio/v1/` and `/cas_parser/v1/`, respectively.

### `ai_intelligence`

`ai_intelligence/models.py` contains conversation, message, memory, knowledge-document, and pgvector chunk models.

The app is organized by responsibility:

- `application/`: chat, portfolio report, and analysis orchestration.
- `domain/`: Pydantic schemas, exceptions, policies, and guardrails.
- `llm/`: provider configuration and chat-model factory.
- `embeddings/`: embedding providers and dimension validation.
- `rag/`: chunking, ingestion, retrieval, and pgvector access.
- `memory/`: conversation window, persistence, summarization, and long-term memory.
- `portfolio/`: portfolio snapshot/context and deterministic analysis engine.
- `prompts/`: system/report prompt construction.
- `observability/`: privacy-aware LangSmith tracing helpers.

The current chat endpoint is portfolio-aware and single-turn; persistent conversation and RAG components exist but are not wired into that endpoint.

### `frontend`

`frontend/` provides Django-rendered pages for home, dashboard, AI chat, statements, and placeholder routes. Views use HTMX-style `HX-Request` fragment responses.

The static JavaScript includes authentication guards, secure-fetch/cookie handling, secure storage helpers, and loader behavior. The templates are the UI shell, while most data is retrieved by browser calls to the REST APIs.

## 3. URL map

The root routes are defined in `FundLens/urls.py`:

| Prefix | Included app |
|---|---|
| `/admin/` | Django admin |
| `/accounts/` | django-allauth |
| `/accounts/v1/` | `accounts.urls` |
| `/mf/v1/` | `mutual_fund.urls` |
| `/cas_parser/v1/` | `cas_parser.urls` |
| `/portfolio/v1/` | `portfolio.urls` |
| `/ai/api/v1/` | `ai_intelligence.urls` |
| `/` | `frontend.urls` |

The active prefix for AI chat and report endpoints is `/ai/api/v1/chat/`, `/ai/api/v1/portfolio-report/`, and `/ai/api/v1/portfolio-analysis/`. The README contains older conceptual `/api/ai/...` examples, but the verified root route uses `/ai/api/v1/...`.

### Accounts

`accounts/urls.py` defines:

- `auth/login/`
- `auth/logout/`
- `auth/signup/`
- `auth/resend-otp/`
- `auth/verify-otp/`
- `auth/forgot-password/`
- `auth/set-password/`
- SimpleJWT `token/` and `token/refresh/`

### Mutual funds

`mutual_fund/urls.py` defines:

- `nav-history/`
- `schemes/`
- `schemes/filter-options/`

`NavHistoryAPIView` POSTs accept `amfi_code`, optional date bounds, and optional descending order.

### CAS and portfolio

`cas_parser/urls.py` defines CAS upload, statement management, summary/allocation/category/insights/transactions, invested/current-value, and value-history routes.

`portfolio/urls.py` defines the equivalent portfolio summary/allocation/category/insights/transactions/history endpoints plus `invested-schemes/`.

### AI

`ai_intelligence/urls.py` defines portfolio analysis, portfolio report, and chat endpoints.

## 4. Centralized API response convention

`core/response.py` is the verified centralized response utility:

```python
api_response(st, msg, data=None, pagination=None)
```

It emits:

```json
{"st": 200, "msg": "...", "data": {}}
```

`pagination` is added only when supplied. The utility uses DRF `Response` and sets the HTTP status to `st`.

Most inspected API views use this utility. One source inconsistency exists in `accounts/views.py`: `ForgotPasswordAPIView` calls `api_response(..., http_status=...)`, which is not in the utility's signature and can raise a Python `TypeError`. It is also unrelated to a correct HTTP status convention because `st` remains `101`.

## 5. Authentication and authorization

### Authentication

`SignInAPIView` disables authentication classes and uses `AllowAny`, validates `LoginSerializer`, and calls Django `authenticate()`. Successful login creates SimpleJWT access/refresh tokens and sets:

- `access_token` as an HTTP-only cookie.
- `refresh_token` as an HTTP-only cookie.

`core.authenticate.CookieJWTAuthentication` first reads the bearer header and otherwise reads `access_token` from the cookie.

The project enables:

- Cookie JWT
- SimpleJWT bearer
- Session
- Basic
- DRF token authentication

The `SignOutAPIView` deletes the access and refresh cookies.

Signup creates a user with an unusable password, issues an OTP, and only allows `SetPasswordAPIView` to set a usable password after a verified OTP. OTPs are HMAC-SHA256 digests keyed by `settings.OTP_HASH_SECRET`; plain OTP values are sent only for email delivery.

### Authorization

All inspected CAS, portfolio, mutual-fund, and AI API views except account login/signup/OTP management use DRF authentication or `AllowAny` explicitly. The CAS and AI endpoints use `IsAuthenticated`.

The custom `permission.Role`, `Permission`, `Module`, and `UserPermission` models are present, but no role-aware DRF permission class or role enforcement was found. Django's built-in `is_staff`/`is_superuser` fields remain available from `AbstractUser`, and Django admin is enabled.

Frontend views are mostly not decorated with `login_required`; routes can render templates, but protected APIs still require authentication.

### Configuration caveats

Some authentication settings are hard-coded in `FundLens/settings.py`, including a Django secret, database credentials, SMTP credentials, and an OTP secret. The source also contains separate secure-cookie behavior in different login/reset paths. This is a verified technical-debt/security issue, but the documentation intentionally does not reproduce secret values.

## 6. Models and database relationships

### Base audit model

`core.models.BaseModel` supplies `created_at`, `updated_at`, `created_by`, and `updated_by` to models that inherit it, including CAS and permission models.

### Account and roles

- `accounts.User.roles` ↔ `permission.Role.users`
- `Role.permissions` ↔ `Permission.roles`
- `UserPermission.user` → `User`
- `UserPermission.permission` → `Permission`
- `OTP.user` → `User`

### Mutual-fund catalog

- `FundSubCategory.category` → `FundCategory`
- `MutualFundMaster.fund_house` → `MutualFundAMC`
- `MutualFundMaster.category` → `FundSubCategory`
- `MutualFundsScheme.fund_master` → `MutualFundMaster`
- `MutualFundPortfolioStat.scheme` ↔ one `MutualFundsScheme`
- `MutualFundReturnStat.scheme` ↔ one `MutualFundsScheme`
- `MutualFundNAV.scheme` → `MutualFundsScheme`

### CAS/portfolio snapshots

- `CASStatement.user` → `User`
- `CASFolio.statement` → `CASStatement`
- `CASSchemeHolding.folio` → `CASFolio`
- `CASSchemeHolding.scheme` → `MutualFundsScheme`, nullable
- `CASValuation.holding` → `CASSchemeHolding`
- `CASTransaction.holding` → `CASSchemeHolding`

The statement chain is cascade-deleted. `CASSchemeHolding.scheme` uses `SET_NULL`.

### AI persistence

- `ChatConversation.user` → `User`
- `ChatMessage.conversation` → `ChatConversation`
- `UserMemory.user` → `User`
- `UserMemory.source_conversation` → `ChatConversation`, nullable
- `KnowledgeDocument.owner` → `User`, nullable
- `KnowledgeChunk.document` → `KnowledgeDocument`
- `KnowledgeChunk.owner` → `User`, nullable

Shared RAG documents are represented by `owner = NULL`; private documents are owner-specific. Knowledge uniqueness differs by shared/private namespace.

## 7. CAS statement parsing workflow

Implemented workflow from `cas_parser/views.py` and `cas_parser/services/`:

1. `CASStatementUploadAPIView` requires an authenticated user, PDF file, and password.
2. The view rejects non-PDF/oversized uploads and hashes the uploaded file with SHA-256.
3. A `(user, file_hash)` match is treated as a duplicate. A completed duplicate is returned as already processed; a failed duplicate is retried by reusing the same statement row.
4. A new `CASStatement` row is created and points to the uploaded PDF.
5. `process_cas_statement()` marks the statement `PROCESSING`, reads the PDF through `casparser.read_cas_pdf(..., output="json")`, and parses the result as JSON.
6. Ownership is checked by PAN. If the user has no PAN, the first upload with exactly one statement PAN establishes `User.pan`; zero/multiple PANs are allowed with a warning. If a PAN exists, at least one folio must contain it.
7. Summary statements or statements with no transaction rows are rejected as unsuitable.
8. The service imports statements, folios, holdings, valuations, and transactions atomically.
9. Each holding attempts scheme resolution by ISIN, then AMFI code.
10. Transactions receive stable SHA-256 hashes and are deduplicated across all of the user's holdings for the same ISIN.
11. The statement status becomes `COMPLETED` or `FAILED`, with an audit message and processed timestamp.

Transaction hashes include ISIN, folio, AMC, date, description, amount, units, NAV, balance, type, and dividend rate.

The ingestion code assumes numeric text in parsed JSON is accepted by Django decimal fields and explicitly guards several nullable text fields.

## 8. Mutual-fund and portfolio workflows

### Mutual-fund catalog and NAV

The NAV sync command `mutual_fund/management/commands/sync_daily_nav.py`:

- targets yesterday by default;
- fetches AMFI text for a date window;
- upserts real NAV rows;
- carries forward the last real NAV to holidays/weekends without changing `current_nav_date`;
- marks schemes closed after 7 days without real NAV;
- recalculates return statistics;
- writes a `MutualFundNavSyncLog`.

`mutual_fund/services/mf_returns.py` calculates period returns, CAGR, YTD/calendar returns, 1/3-year volatility and drawdown, 3-year Sharpe/Sortino, and 52-week highs/lows. It uses PostgreSQL percentile-rank SQL for category percentiles.

### Scheme APIs

`SchemeListAPIView` performs search/filter/pagination and returns scheme fields plus nested return statistics. Filter options are derived from model choices plus category hierarchy and active AMCs.

The horizon filter exposed by `SchemeFilterOptionsAPIView` is a placeholder list (`short`, `medium`, `long`), with no corresponding scheme/horizon field in the current model.

### Current holdings

`portfolio/services/api_services/holdings.py` combines snapshots across uploads. It chooses the latest CASSchemeHolding per `(folio_number, ISIN, scheme_name)`, then removes zero-unit holdings by default.

Market value uses the resolved scheme's current NAV multiplied by units, with RTA valuation-market-value as a fallback. Cost basis uses the latest RTA valuation cost. Live value re-resolves the scheme at request time instead of trusting the stored holding foreign key.

### Portfolio APIs

The portfolio service computes:

- summary and gain metrics;
- live and RTA-valued portfolio totals;
- asset-type and AMC allocation;
- category returns;
- top performers/needs attention;
- transactions with pagination;
- invested and current-value history;
- invested-scheme lists;
- XIRR and heuristic active-SIP totals in `portfolio/views.py`.

The AI analysis engine currently duplicates and narrows portfolio snapshot logic, but is separate from the REST summary implementation.

### Two value-history implementations

There are two copies of value-history logic:

- `portfolio/services/api_services/value_history.py`
- `cas_parser/services/api_services/value_history.py`

The portfolio views import the `portfolio` copy. The CAS parser views import the `portfolio` copy in their first/active implementation and contain comments/references that also mention the CAS copy.

The XIRR and SIP implementations appear in `portfolio/views.py`, while the CAS-parser copy of the portfolio views in `cas_parser/views.py` currently returns null XIRR/SIP fields. This is an actual route-dependent implementation divergence: `/portfolio/v1/summary/` and `/cas_parser/v1/summary/` do not necessarily return the same body.

## 9. AI/LLM architecture

### Deterministic analysis

`ai_intelligence/portfolio/context_builder.py` builds a `PortfolioSnapshot` from shared portfolio holding services. `ai_intelligence/portfolio/analysis_engine.py` computes allocations, concentration, holding gains, expense ratio, and weighted volatility without Django or LLM calls.

It reports unresolved schemes and stale NAV warnings and explicitly labels XIRR, SIP summary, and portfolio overlap as not computed.

### Chat

`ask_portfolio_question()`:

1. validates question length;
2. builds a fresh portfolio snapshot;
3. runs deterministic analysis;
4. creates a LangChain system/human message pair;
5. invokes the configured chat model;
6. normalizes provider exceptions to `LLMProviderError`.

The chat is not currently RAG-grounded. It does not call `retrieve_knowledge()`, despite RAG retrieval being implemented as a separate subsystem.

### Report

`generate_portfolio_report()` combines deterministic analysis with an LLM-generated structured `PortfolioReportNarrative`. Reports are cached in Django's configured cache for six hours, keyed by user and a hash of prompt text plus analysis payload.

No explicit `CACHES` setting was found, so Django's default cache behavior in this deployment is **Unverified**. In local Django, the typical fallback is locmem, but that is not established here beyond the Django default.

### Provider factory

`ai_intelligence/llm/factory.py` supports:

- `huggingface`
- `groq`
- `gemini`

Configuration is validated in `llm/configuration.py`. The provider factory uses LangChain classes. Provider/model/API configuration comes from Django settings/environment variables.

### RAG

The RAG pipeline includes:

- text normalization and overlapping chunking;
- prompt-injection screening;
- configurable fastembed/Gemini/fake embeddings;
- fixed-width vector validation;
- pgvector storage and HNSW cosine search;
- shared/private chunk visibility;
- embedding-model isolation.

The vector store filters private chunks to `owner=user` and shared chunks to `owner=NULL` inside the SQL query.

### Memory

The AI models and supporting modules implement:

- sliding/limited recent history;
- rolling summaries;
- long-term explicit user memories;
- conversation paging and ownership checks.

These are not wired into the public `ChatAPIView`, which still calls the single-turn `ask_portfolio_question()` function.

### Observability

`ai_intelligence/observability/langsmith.py` provides opt-in LangSmith tracing. It deliberately hides inputs/outputs by default and uses an HMAC pseudonym instead of a conversation/user id.

No call to `configure_tracing()` was found in the inspected runtime entry points, so tracing activation at startup is **Unverified**.

## 10. External API integrations

### AMFI

- `mutual_fund/services/nav_utils.py`: AMFI download report for NAV history.
- `mutual_fund/management/commands/bse_schememaster_reader_03.py`: AMFI `NAVAll.txt` for NAV/ISIN matching.
- `mutual_fund/pull_amcs.py`: direct AMFI `NAVAll.txt` AMC-name extraction.
- `mutual_fund/management/commands/amc_dump_01.py`: `amfipy` client for AMC master names.

### mfapi.in

`backfill_nav_mfapi.py` downloads historical scheme NAV data from `https://api.mfapi.in/mf/{amfi_code}`.

### FinAPI/Upvaly

Two management flows use `https://finapi.upvaly.com/api/mf/fund-house/{fund_house}`:

- `finapi_schemes_import_02.py`
- `sync_portfolio.py`/`sync_portfolio_statistic.py`

These synchronize scheme/fund master records and fund portfolio statistics.

### CAS parser library

`cas_parser/services/ingest.py` uses the local `casparser` Python package to read encrypted PDFs. `casparser_isin` is present in requirements but no direct use was confirmed in the inspected source.

### Email

SMTP is configured for OTP email in `FundLens/settings.py`, and delivery is implemented with Django `EmailMultiAlternatives` in `core/mail_otp_templates.py`.

### OAuth/allauth

django-allauth and Google social-account packages are installed and `/accounts/` is routed through allauth. No custom Google callback implementation or verified provider configuration was found outside settings; provider setup in deployed environments is **Unverified**.

## 11. Background tasks and scheduled jobs

No Celery, RQ, Django-Q, APScheduler, `django-crontab`, or `django_celery_beat` configuration was found.

The following operations are management commands and are not scheduled by repository configuration:

- `mutual_fund.sync_daily_nav`
- `mutual_fund.backfill_nav_mfapi`
- `mutual_fund.sync_portfolio`
- `mutual_fund.amc_dump_01`
- `mutual_fund.finapi_schemes_import_02`
- `mutual_fund.bse_schememaster_reader_03`
- `mutual_fund.import_bse_amcs`
- AI management commands under `ai_intelligence/managment/` are in a directory misspelled `managment`.

The misspelling means Django may not discover commands in `ai_intelligence/managment/commands/` under the conventional `management/commands/` location. Their runtime availability is **Unverified** until Django command discovery is tested.

The AI report and Django cache are in-process/cache-oriented, not a background task queue.

## 12. Environment and dependencies

Environment loading:

- `FundLens/settings.py` loads `.env` from the repository base directory.
- AI settings are read from environment variables with defaults for provider/model fields.
- The AI embedding configuration is read through `ai_intelligence/conf.py`.
- `.env` is ignored by Git.

Key Python dependencies visible in `requirements.txt` include Django, DRF, SimpleJWT, psycopg2, pgvector, Pydantic, casparser, pandas/numpy, python-dotenv, requests, LangChain core, and provider/embedding-related packages.

The requirements file appears partially inconsistent or incomplete:

- It lists both Django 6.1.1 and project comments referring to Django 4.2.30.
- AI provider packages such as `langchain-huggingface`, `langchain-groq`, and `langchain-google-genai` are not clearly listed even though `llm/factory.py` imports them.
- `fastembed` is referenced but not visibly declared.
- Multiple versions/names with future package versions are present and should be validated in an active virtual environment.
- No dedicated task queue or scheduler dependency is declared.

No dependency installation or environment validation was performed for this documentation task.

## 13. Tests and testing approach

The repository has stronger unit coverage in `ai_intelligence/tests/` than in the other apps:

- `test_analysis_engine.py`: empty/holdings metrics, unresolved holdings, stale NAV, allocation/concentration, volatility, and uncomputed metrics.
- `test_llm_factory.py`: provider configuration and Hugging Face factory wiring.
- `test_embeddings.py`: provider validation and embedding dimensionality/normalization.
- `test_policies.py`: policy rendering.
- `test_huggingface_provider.py`: provider response, structured-output retry, and health behavior.
- `test_rag.py`: real PostgreSQL/pgvector integration tests for ingestion, retrieval, privacy, model isolation, and injection screening.
- `tests_chat_service.py`: chat validation and grounding.
- `test_gaurdrails.py`: guardrail behavior.

The root test modules in `accounts/tests.py`, `cas_parser/tests.py`, `core/tests.py`, `frontend/tests.py`, `permission/tests.py`, `portfolio/tests.py`, and `ai_intelligence/tests.py` are placeholders containing only `django.test.TestCase` imports/comments.

No mutual-fund or account API tests were found in the inspected source. `cas_parser/services/test_casparser.py` is an executable manual PDF sample script, not a Django test suite.

The tests use mocks and `SimpleTestCase` for pure/provider-factory logic and `TestCase` for database-backed RAG behavior. No test runner was executed for this documentation task.

## 14. Incomplete functionality and technical debt

### Authentication and configuration

- Secrets and database/SMTP credentials are hard-coded or supplied from local environment values in settings.
- Account and set-password cookie configuration is inconsistent with `AUTH_COOKIE_DOMAIN` and debug mode.
- `ForgotPasswordAPIView` has a confirmed utility-signature mismatch (`http_status` argument).
- The signup exception response exposes raw exception text to API callers.
- Logout in `SignOutAPIView` uses a direct DRF `Response` instead of the centralized utility.
- Custom role/permission models are not enforced in API views.

### Duplicate implementations

- Portfolio endpoints exist in both `portfolio/` and `cas_parser/`; they share some services but return different implementations for XIRR/SIP and have duplicated value-history modules.
- `portfolio/views.py` computes XIRR/SIP; the parser-copy summary view currently leaves them null.
- The combined CAS views import portfolio services rather than preserving a clear app dependency boundary.

### CAS and portfolio data correctness

- Hard deletion of a CAS statement can cascade transaction rows and can lose transactions belonging to a later statement under the cross-upload dedupe design.
- Ownership validation allows a statement through if it reports no PAN or multiple PANs.
- Transaction sign conventions and units/amount conventions are assumptions in value-history and XIRR logic and are not universally marked in model data.
- `get_portfolio_history()` in `portfolio/services/api_services/value_history.py` is a legacy implementation that does not clearly re-resolve ISIN in the same way as `get_value_series()`; route behavior should be verified against real transactions.
- `_nav_as_of()` in `cas_parser/services/api_services/value_history.py` appears to filter by `scheme__isin_code=scheme_id`, where `scheme_id` may be a numeric scheme ID; this requires runtime verification.
- The `as_of_date` in the CAS summary view is an application timestamp, not necessarily an exact NAV publication date.

### Mutual-fund data

- The horizon filter is placeholder-only.
- Multiple import pipelines (BSE, AMFI, FinAPI, mfapi) have overlapping ownership and no repository-level orchestration.
- Closed-scheme return stats are frozen and skipped by the NAV sync.
- NAV sync and portfolio-stat sync are management commands; no cron/scheduler is configured in code.
- External API failures require external execution and are not guaranteed recoverable without rerunning commands.

### AI

- Public chat is single-turn and does not use RAG or persistent conversation/memory models.
- RAG management commands are under `ai_intelligence/managment/`, the conventional Django path misspelling may prevent discovery.
- Embedding configuration defaults are incomplete in settings unless environment variables are supplied.
- Provider dependencies are not clearly complete in `requirements.txt`.
- LangSmith activation at startup is not wired/confirmed.
- Report caching has no explicit cache backend configuration in settings.
- The README is a broader AI design document and includes conceptual stages not implemented as public API endpoints.

### Testing and documentation

- Most app test modules are placeholders.
- No automated test suite was executed during this analysis.
- The project contains commented `print()`/debug output in production views/services.
- Some source comments contain stale route or phase references, and README endpoint prefixes differ from the verified root routes.

## 15. Verified source files inspected

The documentation was based on inspection of at least the following source and configuration files:

- `FundLens/settings.py`
- `FundLens/urls.py`
- `FundLens/asgi.py`
- `FundLens/wsgi.py`
- `manage.py`
- `requirements.txt`
- `README.md`
- `.env` existence/configuration names (values not reproduced)
- `.gitignore`

### Accounts and core

- `accounts/models.py`
- `accounts/urls.py`
- `accounts/views.py`
- `accounts/serializers.py`
- `accounts/services/otp_services.py`
- `accounts/tests.py`
- `accounts/portfolio_parser.py`
- `core/models.py`
- `core/response.py`
- `core/authenticate.py`
- `core/pagination.py`
- `core/otp_hash.py`
- `core/choices.py`
- `core/mail_otp_templates.py`
- `core/tests.py`

### Permission

- `permission/models.py`
- `permission/apps.py`
- `permission/tests.py`

### Mutual funds

- `mutual_fund/models.py`
- `mutual_fund/urls.py`
- `mutual_fund/views.py`
- `mutual_fund/serializers.py`
- `mutual_fund/service.py`
- `mutual_fund/pull_amcs.py`
- `mutual_fund/sync_portfolio_statistic.py`
- `mutual_fund/utils/filters.py`
- `mutual_fund/utils/coerce.py`
- `mutual_fund/services/mf_returns.py`
- `mutual_fund/services/nav_utils.py`
- `mutual_fund/management/commands/sync_daily_nav.py`
- `mutual_fund/management/commands/backfill_nav_mfapi.py`
- `mutual_fund/management/commands/sync_portfolio.py`
- `mutual_fund/management/commands/amc_dump_01.py`
- `mutual_fund/management/commands/finapi_schemes_import_02.py`
- `mutual_fund/management/commands/bse_schememaster_reader_03.py`
- `mutual_fund/management/commands/import_bse_amcs.py`

### CAS and portfolio

- `cas_parser/models.py`
- `cas_parser/urls.py`
- `cas_parser/views.py`
- `cas_parser/tests.py`
- `cas_parser/services/ingest.py`
- `cas_parser/services/hashing.py`
- `cas_parser/services/ownership.py`
- `cas_parser/services/scheme_resolver.py`
- `cas_parser/services/dates.py`
- `cas_parser/services/get_invested_schems.py`
- `cas_parser/services/test_casparser.py`
- `portfolio/urls.py`
- `portfolio/views.py`
- `portfolio/tests.py`
- `portfolio/services/api_services/holdings.py`
- `portfolio/services/api_services/allocation.py`
- `portfolio/services/api_services/insights.py`
- `portfolio/services/api_services/returns_by_category.py`
- `portfolio/services/api_services/value_history.py`
- `cas_parser/services/api_services/value_history.py`

### AI

- `ai_intelligence/models.py`
- `ai_intelligence/urls.py`
- `ai_intelligence/views.py`
- `ai_intelligence/serializers.py`
- `ai_intelligence/conf.py`
- `ai_intelligence/application/chat_service.py`
- `ai_intelligence/application/portfolio_analysis_service.py`
- `ai_intelligence/application/portfolio_report_service.py`
- `ai_intelligence/llm/configuration.py`
- `ai_intelligence/llm/factory.py`
- `ai_intelligence/embeddings/factory.py`
- `ai_intelligence/portfolio/context_builder.py`
- `ai_intelligence/portfolio/analysis_engine.py`
- `ai_intelligence/prompts/system.py`
- `ai_intelligence/prompts/portfolio_report.py`
- `ai_intelligence/rag/chunking.py`
- `ai_intelligence/rag/ingestion.py`
- `ai_intelligence/rag/retrieval.py`
- `ai_intelligence/rag/vector_store.py`
- `ai_intelligence/rag/context.py`
- `ai_intelligence/memory/context_window.py`
- `ai_intelligence/memory/conversation_store.py`
- `ai_intelligence/memory/long_term.py`
- `ai_intelligence/memory/summarizer.py`
- `ai_intelligence/observability/langsmith.py`
- `ai_intelligence/tests.py`
- `ai_intelligence/tests/test_analysis_engine.py`
- `ai_intelligence/tests/test_embeddings.py`
- `ai_intelligence/tests/test_gaurdrails.py`
- `ai_intelligence/tests/test_huggingface_provider.py`
- `ai_intelligence/tests/test_llm_factory.py`
- `ai_intelligence/tests/test_policies.py`
- `ai_intelligence/tests/test_rag.py`
- `ai_intelligence/tests/tests_chat_service.py`

### Frontend

- `frontend/urls.py`
- `frontend/views.py`
- `frontend/tests.py`
- `frontend/static/js/auth_guard.js`
- `frontend/static/js/secureFetch.js`
- `frontend/static/js/secure_storage.js`
- `frontend/static/js/loader.js`
- `frontend/static/js/alerts.js`
