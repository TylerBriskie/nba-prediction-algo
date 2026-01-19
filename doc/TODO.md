# NBA Matchup Analysis Tool - TODO List

## Completed ✅

- [x] Fix Last-5-Games Error - Added defensive checks for empty results, handle fewer than 5 games, ensure consistent date sorting, fail gracefully with N/A instead of crashing
- [x] Add Simple Local Caching - Implemented JSON cache for API responses by team and date range, with daily refresh based on Eastern Time
- [x] Basic Prediction Algorithm - Created algorithm for over/under, winner, and point spread predictions
- [x] Add TeamDashboardByYearOverYear Implementation - Implemented season stats calculation from LeagueGameFinder
- [x] Add Opponent Strength Adjustments - Calculate and apply opponent strength based on recent opponent quality
- [x] Add Situational Context Detection - Back-to-back detection, road trip/homestand tracking
- [x] Add Records vs Similar Teams - Calculate team performance against teams with similar records
- [x] Add Injury Tracking Support - ESPN scraping and CSV file support for injuries
- [x] Add Power Rankings Support - CSV file support for power rankings integration

## Pending / Not Yet Implemented

### High Priority

- [ ] Normalize Output Structure - Standardize report sections (header with matchup/date, rest & schedule metrics, recent results table), keep terminal-friendly
- [ ] Refactor into Modules - Split logic into `data_fetch.py`, `metrics.py`, and `report.py` modules, make one function return clean Python dict for future UI

### Future Enhancements

- [ ] Build Localhost Web UI - Create Flask or FastAPI web interface with matchup selector input and formatted report output
- [ ] Add Expanded Metrics - Implement home/away splits, back-to-back flags, and optional travel distance proxy
- [ ] Add CSV/Spreadsheet Export - Implement export functionality for bet tracking with matchup data
- [ ] Add Batch Matchup Scans - Implement automation to scan multiple matchups at once

### Data Management

- [ ] Create Google Sheets Template for Injuries - Set up a Google Sheet with columns: Team, Player, Status, Impact that can be exported as CSV
  - Include instructions for daily updates
  - Add example entries showing different status types (OUT, DOUBTFUL, QUESTIONABLE, PROBABLE)
  - Document impact scoring system (OUT=2.0, DOUBTFUL=1.5, QUESTIONABLE=1.0, PROBABLE=0.5)
  
- [ ] Create Google Sheets Template for Power Rankings - Set up a Google Sheet with columns: Team, Rank, Rating (optional)
  - Include instructions for weekly updates
  - Add example entries showing format
  - Document that lower rank number = better team

- [ ] Document CSV File Formats - Create a reference document explaining:
  - Exact column names required
  - Data formats (team abbreviations, status values, etc.)
  - How to export from Google Sheets
  - Where to save files for easy access

### Algorithm Improvements

- [ ] Fine-tune Algorithm Weights - Based on prediction accuracy results, adjust:
  - Rest advantage impact
  - Injury penalty weights
  - Power ranking adjustments
  - Situational context weights

- [ ] Add More NBA API Endpoints:
  - TeamDashboardByGameSplits - Home/away splits (offensive/defensive ratings)
  - TeamDashboardByLastNGames - Rolling averages over different windows (last 10, 15 games)
  - TeamDashboardByClutch - Performance in close games
  - TeamDashboardByOpponent - Performance vs specific opponent types

### Testing & Validation

- [ ] Create Test Suite - Test predictions against historical games to validate accuracy
- [ ] Track Prediction Accuracy - Log predictions vs actual results to measure algorithm performance
- [ ] A/B Testing - Compare algorithm versions to identify best-performing weights

## Notes

- Current algorithm includes: rest advantage, schedule compression, home court, momentum, opponent strength, situational context, injuries, and power rankings
- Cache refreshes daily at midnight Eastern Time
- ESPN injury scraping requires `beautifulsoup4` package (`pip install beautifulsoup4`)
- CSV files for injuries and power rankings are optional but recommended for reliability
