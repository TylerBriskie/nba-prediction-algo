# TODO

## Immediate next steps

1. Run a few real matchups
   - Spot-check outputs with current teams/dates
   - Verify caching behavior across multiple runs

2. Keep the CLI stable while evolving internals
   - `src/matchup_report.py` should remain the primary entrypoint
   - `src/test_modules.py` should remain the module verification script

3. Prepare for UI layer (optional, later)
   - Keep `report.generate_matchup_report()` returning a clean dict
   - Avoid coupling output formatting to data collection
