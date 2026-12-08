# Calorie Compass — Todo List

## Completed ✅

- [x] Project scaffolded with package layout (`calorie_compass/`, `tests/`, `data/`)
- [x] SQLite data layer (`database.py`) — profiles table, save/get/delete
- [x] `UserProfile` model with BMI calculation + category labels
- [x] Input validation (name, weight, height, age ranges)
- [x] tkinter GUI — profile creation form + profile list + delete
- [x] Unit tests: 24 passing (`test_models.py`, `test_database.py`)
- [x] `.gitignore` covers `.venv`, `data/`, `profiles.db`, `__pycache__`
- [x] `pyproject.toml` configured for pytest, ruff, mypy

## In Progress / Next

### Phase 2 — Daily weight logging + graphing ✅
- [x] Create `WeightLog` model (id, profile_id, date, weight)
- [x] Add `weight_logs` table to SQLite schema
- [x] Build `weight_logger.py` — log daily weight, prevent duplicate same-day entries
- [x] Add graph function with matplotlib (weight vs. date line chart)
- [x] Add GUI tab for weight logging (CustomTkinter tabview)
- [x] Unit tests for weight logger (8 passing)
- [x] Integration with profile selection (link weights to a profile)

### Phase 3 — Meal planner from ingredient list
- [ ] Create `Ingredient` and `Meal` models
- [ ] Build `meal_planner.py` — parse user ingredient list
- [ ] Basic rule-based ingredient → meal matching
- [ ] Optional: calorie/macro estimates per meal (built-in table or free API)
- [ ] Output a day's meal plan (breakfast, lunch, dinner, snack)
- [ ] Unit tests for meal planner

### Phase 4 — Polish & packaging
- [ ] Add input validation on all forms
- [ ] Add error handling and user-friendly messages
- [ ] Consider Streamlit wrapper (optional, for easier graphs/inputs)
- [ ] Add README usage examples for weight logging + meal planning
- [ ] Add `.coveragerc` or coverage config if desired
- [ ] Create `LICENSE` check (already present)

### Phase 5 — Privacy hardening (optional)
- [ ] SQLCipher encryption for `profiles.db`
- [ ] Local-only backup/export (encrypted file the user controls)
- [ ] Data minimization review (no names/emails/location unless needed)

## How to run

```bash
# Tests
.venv/bin/python -m pytest tests/ -v

# GUI
.venv/bin/python run.py
```

## Notes

- All data is stored locally in `data/profiles.db` (SQLite) — nothing leaves your machine.
- `DB_PATH` can be overridden via `CALORIE_COMPASS_DB` environment variable.