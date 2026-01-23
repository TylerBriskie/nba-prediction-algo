# AI Onboarding

This is the entry point for AI agents working in this repo. Use the table of contents to decide what context you need.

## Overview

## Table of contents

- Project overview and goals: `doc/overview.md`
- Task list and priorities: `doc/TODO.md`
- File catalog and ownership: `doc/app_structure.md`
- Primary CLI entrypoint: `src/matchup_report.py`
- Module verification script: `src/test_modules.py`
- Data fetching and caching: `src/data_fetch.py`
- Metrics and prediction logic: `src/metrics.py`
- Report assembly and formatting: `src/report.py`

## Quick start

- Run a report: `python src/matchup_report.py --matchup NOP@IND`
- Verify modules: `python src/test_modules.py --matchup NOP@IND`

## Notes for AI agents

- This is a situational awareness tool, not a prediction model.
- Keep the CLI stable and module interfaces clean.
- Avoid adding new dependencies unless explicitly requested.
