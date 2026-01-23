# App structure

This document catalogs what files contain what.

## Top-level

- `.gitignore` - Git ignore rules (cache, venvs, IDE files).
- `ai.md` - AI onboarding entry point and navigation.
- `app_structure.md` - File catalog and ownership.
- `TODO.md` - Current task list and next steps.
- `index.js` - Unused placeholder (not part of the Python tooling).
- `doc/overview.md` - Project overview, goals, and current state.
- `src/` - Python implementation.

## Python modules (`src/`)

- `__init__.py` - Package marker for `src`.
- `matchup_report.py` - Primary CLI entrypoint; wires args to report generation.
- `test_modules.py` - CLI test harness for module imports and report generation.
- `data_fetch.py` - NBA API access, caching, and data retrieval helpers.
- `metrics.py` - Metrics calculations and matchup prediction logic.
- `report.py` - Report assembly and terminal formatting helpers.
- `last_5.py` - Legacy script for last N games (utility CLI).
