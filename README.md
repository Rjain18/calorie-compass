# 🧭 Calorie Compass

A local, privacy-first **CustomTkinter + matplotlib** GUI app for tracking user profiles, daily weights, and food nutrition — all stored in SQLite. **Nothing leaves your machine.**

> 🔒 **Privacy-first by design** — All data lives in a local SQLite file on your computer. No cloud, no accounts, no telemetry, no tracking. You own your data.

---

## ✨ Features

- 👤 **Profile creation** — name, weight (kg), height (cm), age
- ⚖️ **Auto BMI + category** — automatic calculation with Underweight / Normal / Overweight / Obese classification
- 📋 **Profile list & delete** — view all saved profiles and remove any you no longer need
- 📊 **Daily weight logging** — per-day entries with `UNIQUE(profile_id, date)` constraint (no duplicate same-day logs)
- 📈 **Weight-over-time graph** — matplotlib chart of your weight history per profile
- 🔍 **Open Food Facts search** — lookup by barcode or product name; nutrition per 100g (calories, protein, carbs, fat)
- 🧵 **Non-blocking UI** — food lookups run on a background thread so the GUI stays responsive
- 💾 **Local SQLite storage** — single `profiles.db` file; everything stays on your machine

---

## 🏗️ System Architecture

```mermaid
graph TD
    User[👤 User]
    GUI[🖥️ CustomTkinter GUI]
    ProfilesTab[Profiles Tab]
    WeightTab[Weight Log Tab]
    FoodTab[Food Search Tab]
    DB[(🗄️ SQLite<br/>profiles.db<br/>local file)]
    OFF[🌐 Open Food Facts API<br/>external]

    User -->|interacts with| GUI
    GUI -->|3 tabs| ProfilesTab
    GUI -->|3 tabs| WeightTab
    GUI -->|3 tabs| FoodTab
    ProfilesTab <-->|CRUD| DB
    WeightTab <-->|read/write| DB
    FoodTab -->|HTTP GET| OFF
    OFF -->|JSON response| FoodTab

    style DB fill:#e1f5e1,stroke:#2e7d32,stroke-width:2px
    style OFF fill:#fff3e0,stroke:#ef6c00,stroke-width:2px
    style User fill:#e3f2fd,stroke:#1565c0,stroke-width:2px
```

---

## 📑 Tab Overview

```mermaid
graph TD
    subgraph Profiles["👤 Profiles Tab"]
        P1[Create profile form<br/>name / weight / height / age]
        P2[Auto BMI + category]
        P3[Profile list table]
        P4[Delete profile]
        P1 --> P2 --> P3 --> P4
    end

    subgraph Weight["📊 Weight Log Tab"]
        W1[Select profile]
        W2[Pick date DD-MM-YYYY + weight]
        W3[Convert to YYYY-MM-DD]
        W4[Duplicate same-day check]
        W5[Save to SQLite]
        W6[Refresh history + graph]
        W1 --> W2 --> W3 --> W4 --> W5 --> W6
    end

    subgraph Food["🔍 Food Search Tab"]
        F1[Enter barcode or name]
        F2[Background thread<br/>never blocks UI]
        F3[Open Food Facts API]
        F4[Map to FoodProduct]
        F5[Show nutrition per 100g]
        F1 --> F2 --> F3 --> F4 --> F5
    end
```

---

## 👤 Profile Creation Flow

```mermaid
flowchart TD
    A[📝 Fill form:<br/>name, weight, height, age] --> B{✅ Validate input}
    B -->|invalid| C[❌ Show error message]
    B -->|valid| D[⚖️ Calculate BMI<br/>weight / height²]
    D --> E[💾 Save to SQLite<br/>profiles table]
    E --> F[🔄 Refresh profile list]
    F --> G[✅ Show status message]
    C --> A
```

---

## 📊 Weight Logging Flow

```mermaid
flowchart TD
    A[👤 Select profile] --> B[📅 Pick date DD-MM-YYYY + weight kg]
    B --> C[🔄 Convert date to YYYY-MM-DD]
    C --> D{⚠️ Duplicate same-day?}
    D -->|yes| E[❌ Reject — entry already exists]
    D -->|no| F[💾 Save to SQLite<br/>weight_logs table]
    F --> G[🔄 Refresh history + graph]
    E --> B
```

---

## 🔍 Food Search Flow

```mermaid
flowchart TD
    A[⌨️ Enter barcode or product name] --> B[🧵 Launch background thread]
    B --> C[🌐 Query Open Food Facts API]
    C --> D[🗺️ Map response to FoodProduct]
    D --> E[📋 Display nutrition per 100g<br/>kcal / protein / carbs / fat]
    B -.->|never blocks| GUI[🖥️ GUI stays responsive]
```

---

## 🗄️ Database Schema

```mermaid
erDiagram
    profiles ||--o{ weight_logs : "1:N"
    profiles {
        int id PK
        string name NOT NULL
        float weight NOT NULL
        float height NOT NULL
        int age NOT NULL
        float bmi
        string created_at NOT NULL
    }
    weight_logs {
        int id PK
        int profile_id FK NOT NULL
        string date NOT NULL
        float weight NOT NULL
        unique (profile_id, date)
    }
```

- **Database file:** `profiles.db` (project root, or `$CALORIE_COMPASS_DB` if set)
- **Tables:** `profiles`, `weight_logs`
- **Constraint:** `UNIQUE(profile_id, date)` prevents duplicate same-day weight entries

---

## ⚖️ BMI Category Table

| Category | BMI Range | GUI Color |
|----------|-----------|-----------|
| 🔵 Underweight | < 18.5 | `#3B82F6` (blue) |
| 🟢 Normal weight | 18.5 – <25 | `#10B981` (green) |
| 🟠 Overweight | 25 – 29.9 | `#F59E0B` (orange) |
| 🔴 Obese | 30+ | `#EF4444` (red) |

BMI is calculated as `weight_kg / (height_m)²` and rounded to 2 decimals.

---

## 📁 Project Structure

```
calorie-compass/
├── run.py                      # Entry point → src.main:main
├── profiles.db                 # SQLite database (created on first run)
├── pyproject.toml              # Project config, ruff, pytest settings
├── requirements.txt            # Runtime dependencies
├── README.md                   # This file
├── src/
│   ├── __init__.py
│   ├── main.py                 # Application entry point
│   ├── models.py               # UserProfile, FoodProduct, WeightLog dataclasses
│   ├── database.py             # SQLite connection + CRUD operations
│   ├── gui.py                  # CustomTkinter UI (3 tabs + matplotlib graph)
│   ├── weight_logger.py        # Weight-log business logic
│   └── food_service.py         # Open Food Facts lookup service
└── tests/
    ├── __init__.py
    ├── test_database.py
    ├── test_food_service.py
    ├── test_models.py
    └── test_weight_logger.py
```

---

## 📋 Requirements

- **Python 3.12+**
- `tkinter` (usually bundled with Python)
- `customtkinter>=5.2.0`
- `matplotlib>=3.8.0`
- `openfoodfacts` (Open Food Facts API client)
- `pytest` (dev / testing)

Virtualenv: `.venv/` (create with `python -m venv .venv`).

---

## 🚀 Install & Run

```bash
# 1. Clone the repository
git clone <repository-url>
cd calorie-compass

# 2. Create and activate the virtualenv
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt
pip install openfoodfacts        # for Food Search tab
pip install -e ".[dev]"          # optional: pytest, ruff, mypy

# 4. Run the app
.venv/bin/python run.py
```

> ⚠️ **Do not** run `python main.py` — there is no `main.py` at the repository root.  
> The entry point is `run.py` → `src.main:main`. Always use `.venv/bin/python run.py`.

---

## 💡 Usage Examples

1. **Create a profile** — Open the **Profiles** tab, fill in name / weight / height / age, and save. BMI and category appear automatically.
2. **Log a weight** — Switch to the **Weight Log** tab, select a profile, pick a date (entered as `DD-MM-YYYY`, stored as `YYYY-MM-DD`), and enter your weight in kg. The history table and graph refresh automatically.
3. **View the graph** — The matplotlib weight-over-time chart updates in the Weight Log tab for the selected profile.
4. **Search food** — In the **Food Search** tab, enter a barcode or product name. Results load on a background thread (UI stays responsive) and show calories, protein, carbs, and fat per 100g.

---

## 📍 Database Location & Env Var

- Default: `profiles.db` in the **project root** (not `data/`).
- Override: set the `CALORIE_COMPASS_DB` environment variable to a custom path before running the app.

```bash
export CALORIE_COMPASS_DB=/path/to/custom/profiles.db
.venv/bin/python run.py
```

---

## 🧪 Tests

```bash
.venv/bin/python -m pytest
```

45 tests covering `models`, `database`, `weight_logger`, and `food_service` (tests never import `gui.py`). Tests use a temporary SQLite file via `monkeypatch`.

---

## 🔒 Privacy

- ✅ All data stored locally in `profiles.db`
- ✅ No cloud, no accounts, no telemetry
- ✅ No data leaves your machine
- 💾 Back up `profiles.db` if you want to keep your data safe

---
