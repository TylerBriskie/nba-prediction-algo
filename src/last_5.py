#!/usr/bin/env python3

import argparse
from nba_api.stats.endpoints import LeagueGameFinder
from nba_api.stats.static import teams

def get_team_id_by_abbr(abbr: str) -> int:
    abbr = abbr.upper()
    all_teams = teams.get_teams()
    matches = [t for t in all_teams if t["abbreviation"] == abbr]
    if not matches:
        valid = ", ".join(sorted({t["abbreviation"] for t in all_teams}))
        raise SystemExit(f"Unknown team abbreviation '{abbr}'. Valid: {valid}")
    return matches[0]["id"]

def last_n_games(team_abbr: str, n: int):
    team_id = get_team_id_by_abbr(team_abbr)
    df = LeagueGameFinder(team_id_nullable=team_id).get_data_frames()[0]
    df = df.sort_values("GAME_DATE", ascending=False).head(n)

    # If opponent points aren't provided, compute them from plus/minus when possible
    if "PTS_OPP" not in df.columns:
        if "PLUS_MINUS" in df.columns and "PTS" in df.columns:
            df = df.copy()
            df["PTS_OPP"] = df["PTS"] - df["PLUS_MINUS"]

    cols = ["GAME_DATE", "MATCHUP", "WL", "PTS"]
    if "PTS_OPP" in df.columns:
        cols.append("PTS_OPP")
    if "PLUS_MINUS" in df.columns:
        cols.append("PLUS_MINUS")

    return df[cols]

def main():
    parser = argparse.ArgumentParser(description="Show last N games for an NBA team.")
    parser.add_argument("--team", "-t", required=True, help="Team abbreviation, e.g. SAC, DEN, BOS")
    parser.add_argument("--n", "-n", type=int, default=5, help="Number of games (default: 5)")
    args = parser.parse_args()

    df = last_n_games(args.team, args.n)
    print(df.to_string(index=False))

if __name__ == "__main__":
    main()
