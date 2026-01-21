# Project Handoff: NBA Matchup Analysis Tool (Python)

## Current State

**Goal**
Build a Python-based NBA matchup analysis tool that pulls recent game data and outputs a quick, betting-oriented summary (rest, recent games, last results, etc.).

**Environment**

* Editor: VS Code
* AI tooling: OpenAI Codex extension (gpt-5.2-codex selected)
* Auth: ChatGPT Plus account (no API key, no per-token billing)
* OS: Windows
* Repo: local Python project (`nba/`)

**Core Script**

* `src/matchup_report.py`
* CLI-driven (e.g. `python src/matchup_report.py --matchup NOP@IND`)
* Uses `nba_api` to fetch:

  * Games played in last X days
  * Rest days since last game
  * Recent results (last 5 games)

**Module Test Script**

* `src/test_modules.py`
* CLI-driven (e.g. `python src/test_modules.py --matchup NOP@IND`)
* Verifies module imports and report generation end-to-end

**Known Working Pieces**

* CLI parsing works
* Team-level rest and recent-game counts work
* Caching is implemented with daily invalidation
* Module-based report generation works
* Terminal report formatting is in place
* Codex can open, edit, and refactor files directly in the repo

**Known Issues**

* None currently documented

**Docs**

* `ai.md` - AI onboarding entry point and navigation
* `app_structure.md` - File catalog and ownership

---

## Design Intent (Important Context)

This is **not** a prediction model.
It’s a **situational awareness tool** for sports betting:

* Rest advantage
* Schedule compression
* Recent performance snapshots
* Fast, repeatable reads before placing a bet

Speed and clarity matter more than academic completeness.

---

## Immediate Next Steps (Suggested Order)

### 1. Run a few real matchups

* Spot-check outputs with current teams/dates
* Verify caching behavior across multiple runs

### 2. Keep the CLI stable while evolving internals

* `src/matchup_report.py` should remain the primary entrypoint
* `src/test_modules.py` should remain the module verification script

### 3. Prepare for UI Layer (Optional, Later)

Do **not** build UI yet, but:

* Keep `report.generate_matchup_report()` returning a clean dict
* Avoid coupling output formatting to data collection

---

## Planned Future Enhancements (Not Yet Implemented)

* Localhost web UI (likely Flask or FastAPI)

  * Input: matchup selector
  * Output: formatted report
* Expanded metrics:

  * Home/away splits
  * Back-to-back flags
  * Travel distance proxy (optional)
* Spreadsheet / CSV export for bet tracking
* Eventually: automation + batch matchup scans

---

## Constraints / Guardrails

* No paid API usage yet
* Avoid heavyweight ML
* Favor robustness over cleverness
* Code should be readable and hackable, not “frameworky”

---

## Notes for Codex

* Prioritize correctness over refactors
* Add comments only where logic is non-obvious
* Keep CLI behavior backward-compatible
* Ask before changing external dependencies
