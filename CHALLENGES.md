# DocMind Implementation Challenges Log

## Pre-Implementation Review: Ambiguities & Gaps Identified

### GAP 1: `requirements.txt` must exist before `pip install`
- **Problem:** Plan says Step 1.0 runs `pip install -r requirements.txt`, but the file is defined in Step 1.1 (after). The file must be created *first*.
- **Why it's a problem:** `pip install` will fail with "file not found" if we follow the exact numbering.
- **Options:**
  1. Create `requirements.txt` first, then create venv, then install.
  2. Create venv first, then create `requirements.txt`, then install.
- **Fix chosen:** Option 2 — Create venv first (no deps needed for that), then write `requirements.txt`, then `pip install`. This follows the plan's intent while fixing the ordering dependency.

### GAP 2: `declarative_base` deprecation in SQLAlchemy 2.0+
- **Problem:** Plan uses `from sqlalchemy.ext.declarative import declarative_base` which is deprecated in SQLAlchemy 2.0+. The plan specifies `sqlalchemy>=2.0.0`.
- **Why it's a problem:** Will produce deprecation warnings during tests. May break in future SQLAlchemy versions.
- **Options:**
  1. Use the deprecated import as written (still works, just warns).
  2. Switch to `from sqlalchemy.orm import DeclarativeBase` (modern SQLAlchemy 2.0 style).
- **Fix chosen:** Option 1 — Follow the plan exactly. The deprecated import still works in SQLAlchemy 2.x and changing it would cascade into model definitions. Logging this as a known warning.

### GAP 3: `datetime.utcnow()` deprecation in Python 3.12+
- **Problem:** Plan uses `datetime.utcnow()` in models and auth. This is deprecated in Python 3.12+ in favor of `datetime.now(timezone.utc)`.
- **Why it's a problem:** Deprecation warnings in newer Python versions.
- **Fix chosen:** Follow plan exactly. Still works. Not worth deviating since the plan is explicit.

### GAP 4: API route tests share a single in-memory DB
- **Problem:** `test_api_routes.py` tests (signup/login/case creation) all run against the same SQLite DB. If tests run in non-deterministic order or are re-run, "duplicate username" tests may conflict.
- **Why it's a problem:** Tests may fail on second run due to pre-existing users in the DB.
- **Options:**
  1. Accept and note — tests work on first run against a clean DB.
  2. Add test isolation (temp DB per test, or cleanup fixtures).
- **Fix chosen:** Option 1 for now. The TestClient creates tables via `on_startup`. If we hit failures on re-run, will add a `conftest.py` with DB cleanup. Logging for awareness.

---

## Implementation Deviations

### DEVIATION 1: Pin `bcrypt<4.1` in requirements.txt
- **Problem:** `passlib[bcrypt]` is incompatible with `bcrypt>=4.1`. The newer bcrypt 5.0 raises `ValueError: password cannot be longer than 72 bytes` during passlib's internal wrap-bug detection, crashing all auth-related tests.
- **Why it's a problem:** 4 out of 33 tests fail (`test_signup_and_login`, `test_duplicate_signup_rejected`, `test_wrong_password_login`, `test_case_crud_with_auth`). The app cannot hash any passwords.
- **Options:**
  1. Pin `bcrypt<4.1` in `requirements.txt` — simple, proven compatible.
  2. Replace `passlib` entirely with direct `bcrypt` calls — more modern but deviates heavily from plan.
  3. Add `PASSLIB_BUILTIN_BCRYPT=enabled` env var hack — fragile.
- **Fix chosen:** Option 1 — Add `bcrypt<4.1` to `requirements.txt` and reinstall. Minimal deviation from plan; only the version pin changes.

### DEVIATION 2: Added `tests/conftest.py` for DB initialization
- **Problem:** After deleting `docmind.db` (clean slate), API route tests fail with `no such table: users`. The `@app.on_event("startup")` hook that calls `init_db()` doesn't reliably fire when using FastAPI's `TestClient`.
- **Why it's a problem:** 4 API route tests fail on any clean run where `docmind.db` doesn't pre-exist.
- **Options:**
  1. Add a `conftest.py` with a session-scoped `autouse` fixture that calls `init_db()`.
  2. Call `init_db()` at module level inside `test_api_routes.py`.
- **Fix chosen:** Option 1 — cleaner, applies to all test files, follows pytest best practices. Added `tests/conftest.py` (not in original plan).
