# Calorie Compass — agent instructions

Local Python GUI app (CustomTkinter + matplotlib) storing profiles and daily weights in SQLite. Nothing leaves the machine.

## Environment

- Python 3.12+ required (`pyproject.toml` `requires-python = ">=3.12"`).
- Virtualenv at `.venv/` (gitignored). Use `.venv/bin/python` for all commands.
- Dev tools `pytest`, `ruff`, `mypy` are listed in `pyproject.toml` optional deps but only `pytest` is installed in `.venv`. To get ruff/mypy: `.venv/bin/python -m pip install -e ".[dev]"`.
- Ruff config in `pyproject.toml`: `line-length = 100`, `target-version = "py312"`.

## Commands (run from repo root)

- Run the app: `.venv/bin/python run.py`
  - Entry point is `run.py` → `src.main:main`. Do NOT run `python main.py` (no root `main.py`; the README's run instruction is stale).
- Run all tests: `.venv/bin/python -m pytest` (32 tests, ~1s)
- Run one file: `.venv/bin/python -m pytest tests/test_database.py -v`
- Run one test: `.venv/bin/python -m pytest tests/test_models.py::TestUserProfile::test_calculate_bmi_normal -v`
- pytest is configured in `pyproject.toml` (`testpaths = ["tests"]`, `python_files = test_*.py`, etc.).

## Code layout

- `src/` is the importable package (`models.py`, `database.py`, `gui.py`, `weight_logger.py`, `main.py`).
- Tests live in `tests/` and import from `src` directly (e.g. `from src.models import ...`), so always run pytest from the repo root.
- `gui.py` (746 lines) holds the `ProfileApp` CustomTkinter UI; it is NOT covered by tests — tests cover `models`, `database`, `weight_logger` only.
- No `tests/conftest.py`. DB-layer and weight-logger tests use a temp SQLite file via `monkeypatch.setattr(database, "DB_PATH", ...)`.

## Database

- Default SQLite file: `profiles.db` in the project root (NOT `data/profiles.db` — todo.md is stale).
- Override with env var `CALORIE_COMPASS_DB` (read in `src/database.py`).
- `database.init_db()` creates `profiles` and `weight_logs` tables; called automatically at GUI startup.
- `weight_logs` has a `UNIQUE(profile_id, date)` constraint — duplicate same-day entries raise `sqlite3.IntegrityError`.
- `.gitignore` covers `.venv`, `profiles.db`, `data/`, `__pycache__`, `.pytest_cache`.

## GUI / display gotchas

- The app needs a working Tcl/Tk display (tkinter). Tests never import `gui.py`, so they run headless.
- `gui.py` forces `matplotlib.use("TkAgg")` at import time.
- Weight-log dates are entered as `DD-MM-YYYY` in the UI but stored as `YYYY-MM-DD` in the DB.

## No CI / no pre-commit

- No `.github/workflows`, no pre-commit config, no enforced lint/typecheck gate. Lint/typecheck is optional; if you run ruff/mypy, target py312 with line-length 100.
