# Tech Stack & Dependencies

**Last mapped:** 2026-06-04

## Core Technologies
- **Language**: Python 3.
- **Web Framework**: Flask (`flask>=3.0`), running on Gunicorn (`gunicorn>=21.2`) in production.
- **Task Queue**: Celery (`celery>=5.3`) for asynchronous background processing.
- **Database**: 
  - PostgreSQL (via `psycopg2-binary>=2.9`) as primary production DB.
  - MySQL (via `pymysql>=1.1`) as alternative.
  - SQLite as fallback for local dev.
- **Datastore / Message Broker**: Redis (`redis>=5.0`) used for Celery broker, result backend, and task state tracking.

## Core Libraries & Tools
- **HTTP/Web Scraping**:
  - `httpx>=0.27`: Modern HTTP client.
  - `beautifulsoup4>=4.12`, `lxml>=5.0`: HTML parsing.
  - `curl_cffi>=0.7`: For TLS fingerprint spoofing to bypass WAFs.
- **Browser Automation**:
  - Optional `playwright` or `selenium` + `undetected-chromedriver`.
- **Security**:
  - `bcrypt>=4.1`: Password hashing.
  - `flask-limiter>=4.0`: Rate limiting.
  - `flask-session>=0.8`: Redis-backed session management.

## Configuration & Environment
- **Env**: Managed via `python-dotenv` reading from `.env` or `.env.docker`.
- **Deployment**: Dockerized with `docker-compose.yml` orchestrating Postgres, Redis, Flask Web, and Celery Worker containers.
