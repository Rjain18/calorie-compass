# Calorie Compass — Profile Creator

A local, privacy-first Python GUI app that stores user profiles (name, weight, height, age) in SQLite and calculates BMI.

## Features
- Create user profiles with name, weight (kg), height (cm), and age
- Automatic BMI calculation and category (Underweight / Normal / Overweight / Obese)
- View all saved profiles in a table
- Delete profiles
- All data stored locally in `profiles.db` (SQLite) — nothing leaves your machine

## Requirements
- Python 3.10+
- `tkinter` (usually comes bundled with Python)

## Run
```bash
python main.py
```

## Privacy
- Data is stored in a local SQLite file (`profiles.db`) in the project folder.
- No cloud, no accounts, no telemetry.
- Back up `profiles.db` if you want to keep your data.