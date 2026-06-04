# Coding Conventions & Patterns

**Last mapped:** 2026-06-04

## Code Style
- **PEP 8**: General adherence to PEP 8 standards, though not strictly enforced via pre-commit hooks.
- **Type Hinting**: Partial use of Python type hinting (e.g. `def fill_one_survey(url: str, use_ai: bool, weights: dict, filler_mode: str) -> bool:`). Not fully statically typed (e.g., missing mypy enforcement).
- **Naming**: `snake_case` for variables and functions. `PascalCase` for classes. Internal variables/functions often prefixed with an underscore (e.g., `_get_session_pool`).

## Architecture Patterns
- **Monolithic Blueprints**: Flask is split logically via blueprints (`routes/` directory), preventing `app.py` from becoming overwhelmingly large.
- **Lazy Initialization**: Singletons like `ProxyManager`, `SessionPool`, and `CaptchaHandler` are lazily instantiated globally when first needed using `_get_*` functions.
- **Dependency Injection / Factory**: The database connection pattern (`get_db_connection`) switches transparently between Postgres, MySQL, and SQLite based on `.env` vars.
- **Shared State via Redis**: Web processes and background task workers communicate via Redis Hashes, preventing memory isolation issues under Gunicorn.

## Error Handling
- **Exceptions**: Usually caught at the task level (`except Exception as e: logger.error(...)`) to prevent the entire worker from crashing on a bad survey URL.
- **Fallback Modes**: Defensive programming is used when optional modules are missing (e.g., falling back to memory tasks if Redis is unavailable, or Selenium if Playwright isn't installed).
- **Retries**: Network operations and proxy failures often use a built-in retry mechanism (`max_attempts`).
