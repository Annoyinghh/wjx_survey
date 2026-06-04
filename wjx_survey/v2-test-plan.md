# V2 Test Plan

> Based on v2-requirements.md acceptance criteria
>
> Test framework: pytest
> Date: 2026-06-03

---

## 1. Phase 1 Tests: Playwright Engine

### 1.1 Browser Context Pool
- [ ] pool creates browser instance on init
- [ ] pool allocates context from pool
- [ ] pool reclaims context after use
- [ ] pool enforces max_contexts limit
- [ ] pool handles concurrent get/release
- [ ] pool cleans up all contexts on shutdown

### 1.2 Survey Filler (Playwright)
- [ ] fill single-choice question correctly
- [ ] fill multiple-choice question correctly
- [ ] fill text/blank question correctly (including AI)
- [ ] fill matrix question correctly
- [ ] handle multi-page surveys (next button)
- [ ] handle captcha popup
- [ ] proxy IP switch per context
- [ ] stealth plugin hides automation fingerprints
- [ ] success rate >= 95% vs Selenium baseline

### 1.3 Question Parser
- [ ] parse single choice options
- [ ] parse multiple choice options
- [ ] parse text input fields
- [ ] parse matrix rows and columns
- [ ] parse page boundaries
- [ ] handle dynamic/conditional questions

---

## 2. Phase 2 Tests: Celery + Redis Task Queue

### 2.1 Task Lifecycle
- [ ] submit creates Celery task and returns task_id
- [ ] task status: pending -> running -> completed
- [ ] task status: pending -> running -> failed
- [ ] progress/<task_id> returns real-time status from Redis
- [ ] batch submit (N copies) creates N queued subtasks
- [ ] batch progress shows completed/failed/running counts

### 2.2 Reliability
- [ ] failed task auto-retries up to 3 times
- [ ] retry interval increases (exponential backoff)
- [ ] task state survives app restart (Redis persistence)
- [ ] worker crash does not lose queued tasks
- [ ] worker auto-recovers after crash

### 2.3 Concurrency
- [ ] 50+ tasks run concurrently without deadlock
- [ ] task queue handles 500+ enqueued tasks
- [ ] no global state conflicts between tasks

---

## 3. Phase 3 Tests: Multi-user Concurrency

### 3.1 User Isolation
- [ ] user A cannot see user B tasks
- [ ] user A stop does not affect user B running task
- [ ] user can only query own task progress
- [ ] same user can submit multiple tasks
- [ ] GET /tasks returns only current user tasks

### 3.2 Concurrent Load
- [ ] 10 users submit simultaneously, no conflicts
- [ ] 50 users submit simultaneously, no conflicts
- [ ] each user tracks own progress independently

### 3.3 Frontend Integration
- [ ] progress bar polls /progress/<task_id>
- [ ] batch task shows: completed X / failed Y / running Z / total N
- [ ] admin dashboard shows global task status
- [ ] task list page shows user history

---

## 4. Phase 4 Tests: Monitoring and Reliability

### 4.1 Health Check
- [ ] GET /health returns worker count, queue depth
- [ ] /health reports unhealthy when Redis down
- [ ] /health reports unhealthy when all workers dead

### 4.2 Statistics
- [ ] daily success rate calculation
- [ ] success rate below 80% triggers alert flag
- [ ] task duration metrics tracked

### 4.3 Worker Resilience
- [ ] worker restarts on OOM
- [ ] browser context memory tracked and recycled
- [ ] structured logging replaces print()

---

## Test Infrastructure

### Setup
```
pip install pytest pytest-asyncio
```

### conftest.py Fixtures
- **app**: Flask test app with in-memory SQLite
- **client**: Flask test client
- **logged_in_user**: authenticated user session
- **redis_mock**: fake Redis for task queue tests
- **mock_browser_pool**: mocked Playwright browser pool

### Running Tests
```
# All tests
pytest

# By phase
pytest tests/test_phase1_playwright.py
pytest tests/test_phase2_celery.py
pytest tests/test_phase3_multiuser.py
pytest tests/test_phase4_monitoring.py

# With coverage
pytest --cov=filler --cov=tasks --cov=app
```

---

## Acceptance Criteria Summary

| Metric | Target | Test Method |
|--------|--------|-------------|
| Daily throughput | >= 500 | Load test simulation |
| Concurrent users | >= 40 | Multi-user integration test |
| Submit success rate | >= 90% | A/B test vs Selenium |
| Task zero loss | 100% | Crash recovery test |
| State persistence | 100% | App restart test |
| Single task memory | 15-30 MB | Process monitoring |
| Task start latency | < 1s | Timing test |
