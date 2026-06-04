# Architecture

**Last mapped:** 2026-06-04

## System Design
The application is a monolith Flask web service combined with a distributed asynchronous task worker system (Celery/Redis) designed for high-concurrency survey automation.

## Key Layers & Components
1. **Web Layer (`app.py`, `routes/`)**: 
   - Flask app serving static HTML/templates and REST APIs (`/submit`, `/progress/<task_id>`).
   - Uses Flask Blueprints (`user_bp`, `survey_bp`, `admin_bp`, `health_bp`) for modular routing.
2. **Task Management Layer (`task_store.py`, `celery_app.py`)**: 
   - Manages asynchronous survey filling tasks. 
   - State is stored in Redis for cross-process synchronization.
   - Tasks are executed by independent Celery workers (`celery_app.py`) or fallback `ThreadPoolExecutor`.
3. **Data Access Layer (`config.py`, `user.py`, `init_postgres_db.py`)**: 
   - Custom SQLite/Postgres/MySQL connection wrappers rather than a full ORM like SQLAlchemy, allowing raw SQL transactions.
4. **Automation Engine Layer (`core/`, `survey_filler_*.py`)**:
   - Abstraction over the filling strategy (`FILLER_MODE`).
   - Supports pure HTTP requests (`filler_http.py`), Playwright (`survey_filler_playwright_adapter.py`), or Selenium (`survey_filler_selenium.py`).
   - Advanced features include captcha handling (`captcha_handler.py`), proxy rotation (`proxy_manager.py`), and AI question answering (`ai_answer.py`).

## Data Flow
1. User logs in (Redis session) and submits a target URL.
2. Web API generates a `task_id`, stores initial state in Redis, and dispatches a Celery task (or thread).
3. The background task fetches the survey structure, optionally queries OpenAI for answers, and simulates a submission via HTTP/Playwright.
4. The background task updates Redis with success/fail counts.
5. Frontend polls `/progress/<task_id>` to update the UI.
6. Upon completion, DB transaction deducts user points.
