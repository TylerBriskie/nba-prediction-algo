"""Report generation module for NBA matchup analysis."""
from datetime import date, timedelta

import pandas as pd

try:
    from .data_fetch import (
        get_team_id, scoreboard_has_game, team_games_between,
        last_n_results, head_to_head_last_n
    )
    from .metrics import predict_matchup
except ImportError:
    try:
        from src.data_fetch import (
            get_team_id, scoreboard_has_game, team_games_between,
            last_n_results, head_to_head_last_n
        )
        from src.metrics import predict_matchup
    except ImportError:
        from data_fetch import (
            get_team_id, scoreboard_has_game, team_games_between,
            last_n_results, head_to_head_last_n
        )
        from metrics import predict_matchup


def fmt_results(df: pd.DataFrame) -> str:
    """Format game results DataFrame as a string."""
    # Handle empty dataframe
    if df.empty:
        return "N/A"
    
    # Ensure required columns exist
    required_cols = ["GAME_DATE", "MATCHUP", "WL", "PTS"]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        return f"N/A (missing columns: {', '.join(missing_cols)})"
    
    lines = []
    for _, r in df.iterrows():
        ts = r["GAME_DATE"]
        if hasattr(ts, "to_pydatetime"):
            dt = ts.to_pydatetime()
            d = f"{dt.month}/{dt.day}"
        else:
            d = str(ts)

        matchup = r["MATCHUP"]
        wl = r["WL"]

        if "PTS_OPP" in df.columns:
            line = f"{d} - {matchup} {int(r['PTS'])}-{int(r['PTS_OPP'])} - {wl}"
        elif "PLUS_MINUS" in df.columns:
            pm = int(r["PLUS_MINUS"])
            line = f"{d} - {matchup} PTS {int(r['PTS'])} (PM {pm:+d}) - {wl}"
        else:
            line = f"{d} - {matchup} PTS {int(r['PTS'])} - {wl}"

        lines.append(line)
    return "\n".join(lines)


def generate_matchup_report(away_abbr: str, home_abbr: str, game_date: date,
                           n_games: int = 5, injuries_file: str = None,
                           power_rankings_file: str = None) -> dict:
    """
    Generate a complete matchup report.
    
    Returns a dictionary with all report data that can be used for:
    - Terminal display (via format functions)
    - Web UI (as JSON)
    - Export to CSV/other formats
    
    Args:
        away_abbr: Away team abbreviation
        home_abbr: Home team abbreviation
        game_date: Date of the game
        n_games: Number of recent games to include
        injuries_file: Optional path to injuries CSV file
        power_rankings_file: Optional path to power rankings CSV file
    
    Returns:
        Dictionary containing all report data
    """
    # Validate matchup exists
    try:
        scheduled = scoreboard_has_game(game_date, away_abbr, home_abbr)
    except Exception:
        scheduled = True

    if not scheduled:
        raise ValueError(f"No {away_abbr}@{home_abbr} found on the NBA scoreboard for {game_date}.")

    away_id = get_team_id(away_abbr)
    home_id = get_team_id(home_abbr)

    # 1) Games played last 7 days
    start_7 = game_date - timedelta(days=7)
    end_7 = game_date  # up to game day
    away_7 = team_games_between(away_id, start_7, end_7)
    home_7 = team_games_between(home_id, start_7, end_7)

    away_games_7 = len(away_7)
    home_games_7 = len(home_7)
    diff_games = home_games_7 - away_games_7  # positive => home played more

    # 2) Rest days since last game
    def last_game_date(df):
        if df.empty:
            return None
        return pd.to_datetime(df.iloc[0]["GAME_DATE"]).date()

    away_last = last_game_date(team_games_between(away_id, game_date - timedelta(days=30), game_date))
    home_last = last_game_date(team_games_between(home_id, game_date - timedelta(days=30), game_date))

    # Initialize rest days (default to 1 if unavailable)
    away_rest = 1
    home_rest = 1
    
    rest_adv = 0
    if away_last and home_last:
        away_rest = (game_date - away_last).days
        home_rest = (game_date - home_last).days
        rest_adv = home_rest - away_rest  # positive => home more rest

    # 3) Last n games each
    away_results = last_n_results(away_id, n_games)
    home_results = last_n_results(home_id, n_games)

    # 4) Last n head-to-head
    h2h = head_to_head_last_n(away_id, home_id, n_games)
    
    # 5) Predictions
    prediction = predict_matchup(
        away_id, home_id, away_abbr, home_abbr,
        away_rest, home_rest, away_games_7, home_games_7,
        away_results, home_results, game_date,
        injuries_file, power_rankings_file
    )
    
    # Build report dictionary
    report = {
        "matchup": {
            "away_abbr": away_abbr,
            "home_abbr": home_abbr,
            "game_date": game_date.isoformat(),
            "away_id": away_id,
            "home_id": home_id
        },
        "schedule_metrics": {
            "away_games_last_7_days": away_games_7,
            "home_games_last_7_days": home_games_7,
            "games_diff": diff_games,
            "away_rest_days": away_rest,
            "home_rest_days": home_rest,
            "rest_advantage": rest_adv
        },
        "recent_results": {
            "away": {
                "games": away_results.to_dict('records') if not away_results.empty else [],
                "formatted": fmt_results(away_results)
            },
            "home": {
                "games": home_results.to_dict('records') if not home_results.empty else [],
                "formatted": fmt_results(home_results)
            },
            "head_to_head": {
                "games": h2h.to_dict('records') if not h2h.empty else [],
                "formatted": fmt_results(h2h)
            }
        },
        "prediction": prediction
    }
    
    return report


def format_report_for_terminal(report: dict) -> str:
    """
    Format the report dictionary as a terminal-friendly string.
    
    Args:
        report: Report dictionary from generate_matchup_report()
    
    Returns:
        Formatted string ready for terminal output
    """
    matchup = report["matchup"]
    schedule = report["schedule_metrics"]
    results = report["recent_results"]
    prediction = report["prediction"]
    
    lines = []
    
    # Schedule metrics
    lines.append(f"Games played last 7 days: {matchup['away_abbr']} {schedule['away_games_last_7_days']}, "
                 f"{matchup['home_abbr']} {schedule['home_games_last_7_days']} | "
                 f"Diff (HOME-AWAY): {schedule['games_diff']:+d}")
    
    if schedule['away_rest_days'] and schedule['home_rest_days']:
        lines.append(f"Rest days since last game: {matchup['away_abbr']} {schedule['away_rest_days']}, "
                     f"{matchup['home_abbr']} {schedule['home_rest_days']} | "
                     f"Rest advantage (HOME-AWAY): {schedule['rest_advantage']:+d}")
    else:
        lines.append("Rest days since last game: could not determine for one/both teams.")
    
    # Recent results
    lines.append("\nLast results:")
    lines.append(f"{matchup['away_abbr']} last {len(results['away']['games'])}:")
    lines.append(results['away']['formatted'])
    lines.append(f"\n{matchup['home_abbr']} last {len(results['home']['games'])}:")
    lines.append(results['home']['formatted'])
    
    # Head-to-head
    lines.append(f"\nHead-to-head (from {matchup['away_abbr']} perspective) last {len(results['head_to_head']['games'])}:")
    if results['head_to_head']['games']:
        lines.append(results['head_to_head']['formatted'])
    else:
        lines.append("No head-to-head data returned.")
    
    # Predictions
    lines.append("\n" + "="*60)
    lines.append("PREDICTIONS")
    lines.append("="*60)
    
    lines.append(f"\nPredicted Score: {matchup['away_abbr']} {prediction['away_score']} - "
                 f"{matchup['home_abbr']} {prediction['home_score']}")
    lines.append(f"Predicted Winner: {prediction['winner']} by {prediction['winner_margin']} points")
    spread_display = -prediction['spread']
    lines.append(f"Point Spread: {matchup['home_abbr']} {spread_display:+.1f}")
    lines.append(f"Over/Under: {prediction['over_under']:.1f}")
    
    lines.append(f"\nTeam Metrics:")
    away_metrics = prediction['away_metrics']
    home_metrics = prediction['home_metrics']
    lines.append(f"  {matchup['away_abbr']}: {away_metrics['wins']}/{away_metrics['games_count']} wins, "
                 f"{away_metrics['avg_points']:.1f} PPG, "
                 f"{away_metrics['avg_points_allowed']:.1f} PAPG, "
                 f"{away_metrics['win_streak']} game win streak")
    lines.append(f"  {matchup['home_abbr']}: {home_metrics['wins']}/{home_metrics['games_count']} wins, "
                 f"{home_metrics['avg_points']:.1f} PPG, "
                 f"{home_metrics['avg_points_allowed']:.1f} PAPG, "
                 f"{home_metrics['win_streak']} game win streak")
    
    return "\n".join(lines)
