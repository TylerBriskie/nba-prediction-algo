#!/usr/bin/env python3
"""CLI entry point for NBA matchup analysis."""
import argparse
import sys
from datetime import date, datetime
from pathlib import Path

# Add parent directory to path for imports when run as script
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent.parent))

from src.report import generate_matchup_report, format_report_for_terminal
from src.data_fetch import parse_matchup

try:
    from bs4 import BeautifulSoup
    HAS_BEAUTIFULSOUP = True
except ImportError:
    HAS_BEAUTIFULSOUP = False
    print("Warning: BeautifulSoup4 not installed. ESPN injury scraping disabled.")
    print("Install with: pip install beautifulsoup4")


def main():
    """Main CLI entry point."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--matchup", "-m", required=True, help="Away@Home, e.g. NOP@IND")
    ap.add_argument("--date", "-d", default=None, help="YYYY-MM-DD (default: today)")
    ap.add_argument("--n", type=int, default=5, help="How many games to show (default 5)")
    ap.add_argument("--injuries-file", "-i", default=None, help="Path to CSV file with injuries (Team,Player,Status,Impact)")
    ap.add_argument("--power-rankings-file", "-p", default=None, help="Path to CSV file with power rankings (Team,Rank,Rating)")
    args = ap.parse_args()

    # Parse matchup
    away_abbr, home_abbr = parse_matchup(args.matchup)
    
    # Parse date
    game_date = datetime.strptime(args.date, "%Y-%m-%d").date() if args.date else date.today()

    # Generate report
    report = generate_matchup_report(
        away_abbr=away_abbr,
        home_abbr=home_abbr,
        game_date=game_date,
        n_games=args.n,
        injuries_file=args.injuries_file,
        power_rankings_file=args.power_rankings_file
    )
    
    # Format and print
    output = format_report_for_terminal(report)
    print(output)


if __name__ == "__main__":
    main()
