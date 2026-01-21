#!/usr/bin/env python3
import argparse
import os
import sys
from datetime import datetime, date

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(CURRENT_DIR)
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

try:
    from src.data_fetch import parse_matchup
    from src.report import generate_matchup_report, format_report_for_terminal
except ImportError:
    from data_fetch import parse_matchup
    from report import generate_matchup_report, format_report_for_terminal


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--matchup", "-m", required=True, help="Away@Home, e.g. NOP@IND")
    ap.add_argument("--date", "-d", default=None, help="YYYY-MM-DD (default: today)")
    ap.add_argument("--n", type=int, default=5, help="How many games to show (default 5)")
    ap.add_argument("--injuries-file", "-i", default=None, help="Path to CSV file with injuries (Team,Player,Status,Impact)")
    ap.add_argument("--power-rankings-file", "-p", default=None, help="Path to CSV file with power rankings (Team,Rank,Rating)")
    args = ap.parse_args()

    away_abbr, home_abbr = parse_matchup(args.matchup)
    game_date = datetime.strptime(args.date, "%Y-%m-%d").date() if args.date else date.today()

    try:
        report = generate_matchup_report(
            away_abbr=away_abbr,
            home_abbr=home_abbr,
            game_date=game_date,
            n_games=args.n,
            injuries_file=args.injuries_file,
            power_rankings_file=args.power_rankings_file,
        )
    except ValueError as exc:
        raise SystemExit(str(exc))

    print(format_report_for_terminal(report))


if __name__ == "__main__":
    main()
