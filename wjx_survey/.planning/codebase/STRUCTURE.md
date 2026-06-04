# Directory Structure

**Last mapped:** 2026-06-04

## Root Directory
- `app.py`: Main Flask application entry point, blueprint registration, and app factory.
- `config.py`: Centralized configuration management, reading from `.env`.
- `celery_app.py`: Standalone Celery application configuration and task definitions.
- `user.py`: Database connection wrappers, authentication logic, and user blueprint.
- `task_store.py`: Abstraction for task state tracking (Redis or memory fallback).

## Core Modules
- `core/`: Contains the modular backend engines for the application.
  - `filler_http.py`: Pure HTTP survey filler implementation.
  - `proxy_manager.py`: Logic for proxy rotation and fetching.
  - `captcha_handler.py`, `_captcha_subprocess.py`: Handling slider/behavior captchas.
  - `http_client.py`: Configures HTTP sessions (httpx/curl_cffi) to avoid TLS fingerprinting.
  - `session_pool.py`: Connection pooling for HTTP automation.
- `routes/`: Flask Blueprints for logical separation of HTTP endpoints.
  - `admin.py`, `health.py`, `survey.py`
- `tests/`: Pytest test suites.
  - `test_v3/`: Contains tests for the newer V3 architecture.
  - `conftest.py`: Shared pytest fixtures.
- `templates/`: HTML Jinja2 templates (e.g. `login.html`, `index.html`, `admin.html`).

## Automation Scripts
- `survey_filler_*.py`: Legacy or adapter scripts for different browser automation frameworks (Playwright, Selenium, HTTP).
- `survey_parser_http.py`: Logic for parsing the DOM of a target survey to extract questions and options.
