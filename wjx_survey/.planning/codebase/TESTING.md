# Testing Practices

**Last mapped:** 2026-06-04

## Framework & Structure
- **Framework**: `pytest`.
- **Directory**: All tests are located in the `tests/` directory at the project root.
- **Subdirectories**: The project uses subdirectories for major architectural revisions (e.g., `tests/test_v3/` for the newer Celery/Flask architecture).
- **Fixtures**: Shared testing setups and mocks are located in `tests/conftest.py`.

## Testing Patterns
- **Mocking**: Extensive use of mocking (via `unittest.mock`) to avoid hitting external APIs (like OpenAI) or spinning up real browser instances during CI/CD.
- **Database Testing**: Tests typically use an in-memory SQLite database or a test-specific Postgres container to isolate test data from production.
- **Integration Tests**: There are likely integration tests that span from API request to background task execution, though they require Redis and DB to be available.

## Coverage
- Test coverage appears focused on the core web API (`routes/`) and database abstractions (`user.py`), while the highly dynamic web scraping components (`core/filler_http.py`) are harder to test deterministically due to external platform dependencies.
