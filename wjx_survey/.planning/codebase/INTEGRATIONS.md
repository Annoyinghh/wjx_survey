# External Integrations

**Last mapped:** 2026-06-04

## Databases & Persistence
- **PostgreSQL**: Primary transactional database storing user records, point balances, survey history, and deduction logs.
- **Redis**: Serves multiple roles:
  1. **Celery Broker & Result Backend**: For distributed task processing.
  2. **Task State Store**: Tracks live progress (`current`, `total`, `success_count`, `failed_count`) for surveys, polled by frontend.
  3. **Session Store**: Flask session backend via `flask-session`.
  4. **Rate Limiting**: Backend for `flask-limiter`.

## Third-Party APIs & Services
- **OpenAI API**: Used for AI-assisted survey answering. Configurable via `OPENAI_API_KEY` and `OPENAI_BASE_URL`.
- **HTTP Proxies**: Integrates with external proxy providers via `PROXY_LIST` or `PROXY_API_URL` to rotate IPs and avoid bans.
- **Target Platform (WJX)**: Implicit integration via web scraping. The system parses survey DOMs and simulates submissions. Highly sensitive to upstream UI/DOM changes or WAF protections.
