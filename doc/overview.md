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

* `matchup_report.py`
* CLI-driven (e.g. `python matchup_report.py --matchup NOP@IND`)
* Uses `nba_api` to fetch:

  * Games played in last X days
  * Rest days since last game
  * Recent results (last 5 games)

**Known Working Pieces**

* CLI parsing works
* Team-level rest and recent-game counts work
* Basic printed report structure exists
* Codex can open, edit, and refactor files directly in the repo

**Known Issues**

* Error when querying/displaying “last 5 games” (likely empty dataframe, index mismatch, or API response edge case)
* No caching → repeated runs hit the API every time
* Output is text-only and raw (no formatting, no UI)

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

### 1. Fix the Last-5-Games Error (High Priority)

* Add defensive checks:

  * Empty results
  * Fewer than 5 games available
* Ensure consistent sorting by game date
* Fail gracefully (print “N/A” instead of crashing)

### 2. Add Simple Local Caching

* Cache API responses by:

  * Team
  * Date range
* Use:

  * JSON or pickle
  * Time-based invalidation (e.g. 12–24 hours)
* Goal: faster iteration + fewer API calls

### 3. Normalize Output Structure

* Standardize sections:

  * Header (matchup, date)
  * Rest & schedule metrics
  * Recent results (tabular)
* Keep it terminal-friendly for now

### 4. Prepare for UI Layer

Do **not** build UI yet, but:

* Refactor logic into functions/modules:

  * `data_fetch.py`
  * `metrics.py`
  * `report.py`
* Make one function return a clean Python dict → future UI-ready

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
