# Areas of Concern & Tech Debt

**Last mapped:** 2026-06-04

## Web Scraping Fragility
- **DOM Dependencies**: The HTTP parser (`survey_parser_http.py`) and browser fillers (`survey_filler_selenium.py`) are heavily dependent on the current DOM structure of the target platform (WJX). Any upstream UI update will break the parsing logic.
- **Anti-Bot Defenses**: The target platform aggressively blocks bots. 
  - *IP Bans*: High dependence on a reliable proxy pool (`ProxyManager`). 
  - *Captchas*: Heavy reliance on behavioral captcha solvers (`captcha_handler.py`). Updates to slider/behavior captchas require constant maintenance of these solvers.
  - *TLS Fingerprinting*: Required use of `curl_cffi` to avoid Cloudflare/WAF blocks.

## Technical Debt
- **Multiple Filler Engines**: The system currently maintains three distinct filler paradigms (`http`, `playwright`, `selenium`). This causes maintenance overhead and duplicated logic. Consolidation around a single robust method (e.g. `playwright` with stealth plugins, or pure `http` with robust captcha solvers) would simplify the codebase.
- **Database Abstraction**: The custom raw SQL connection wrappers (`SQLiteConnectionWrapper` etc.) lack the safety and schema migration features of a proper ORM like SQLAlchemy. Changes to the database schema require manual SQL updates across multiple dialects.

## Security & Performance
- **Prompt Injection**: The AI response generator (`ai_answer.py`) must be careful about prompt injection if it feeds user-supplied survey questions directly to OpenAI without sanitization.
- **Worker Scaling**: The fallback `ThreadPoolExecutor` within `app.py` is not scalable for production. The system *must* run with Celery and Redis to handle a large volume of concurrent survey filling tasks without blocking the Gunicorn web threads.
