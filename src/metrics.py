"""Metrics calculation module for NBA matchup analysis."""
import os
import re
from datetime import date, timedelta
from urllib.request import urlopen
from urllib.error import URLError

import pandas as pd
from nba_api.stats.static import teams

try:
    from .data_fetch import team_games_between, last_n_results, get_team_season_stats
except ImportError:
    try:
        from src.data_fetch import team_games_between, last_n_results, get_team_season_stats
    except ImportError:
        from data_fetch import team_games_between, last_n_results, get_team_season_stats

try:
    from bs4 import BeautifulSoup
    HAS_BEAUTIFULSOUP = True
except ImportError:
    HAS_BEAUTIFULSOUP = False


def detect_situational_context(team_id: int, game_date: date) -> dict:
    """
    Detect situational context: back-to-back, road trip, homestand, etc.
    Returns dict with situational flags and metrics.
    """
    # Get recent games to analyze context
    recent_games = team_games_between(team_id, game_date - timedelta(days=14), game_date)
    
    if recent_games.empty:
        return {
            "is_back_to_back": False,
            "is_second_of_b2b": False,
            "road_trip_game": 0,  # 0 = not on road trip, >0 = game number
            "homestand_game": 0,  # 0 = not on homestand, >0 = game number
            "games_in_last_5_days": 0
        }
    
    # Sort by date (most recent first)
    recent_games = recent_games.sort_values("GAME_DATE", ascending=False)
    
    # Check for back-to-back
    is_back_to_back = False
    is_second_of_b2b = False
    if len(recent_games) > 0:
        last_game_date_val = pd.to_datetime(recent_games.iloc[0]["GAME_DATE"]).date()
        days_since_last = (game_date - last_game_date_val).days
        is_back_to_back = (days_since_last == 1)
        is_second_of_b2b = is_back_to_back
    
    # Detect road trip or homestand
    # Look at last few games to see if team is consistently home or away
    road_trip_game = 0
    homestand_game = 0
    
    if len(recent_games) >= 2:
        # Check if team is on a road trip (consecutive away games)
        consecutive_away = 0
        consecutive_home = 0
        
        for idx, row in recent_games.iterrows():
            matchup = str(row["MATCHUP"])
            # MATCHUP format: "TEAM @ OPP" (away) or "TEAM vs. OPP" (home)
            if " @ " in matchup:
                # This was an away game
                if consecutive_away >= 0:  # Still on road trip
                    consecutive_away += 1
                    consecutive_home = 0
                else:
                    break  # Road trip broken
            elif " vs. " in matchup:
                # This was a home game
                if consecutive_home >= 0:  # Still on homestand
                    consecutive_home += 1
                    consecutive_away = 0
                else:
                    break  # Homestand broken
        
        # Check if next game (the one we're predicting) continues the pattern
        # We need to check if it's home or away - but we don't have that in this function
        # For now, we'll use the pattern from recent games
        if consecutive_away >= 2:
            road_trip_game = consecutive_away + 1  # Next game would be continuation
        elif consecutive_home >= 2:
            homestand_game = consecutive_home + 1
    
    # Count games in last 5 days (fatigue indicator)
    # Convert date to datetime for comparison with pandas datetime column
    cutoff_date = pd.to_datetime(game_date - timedelta(days=5))
    games_in_last_5_days = len(recent_games[recent_games["GAME_DATE"] >= cutoff_date])
    
    return {
        "is_back_to_back": is_back_to_back,
        "is_second_of_b2b": is_second_of_b2b,
        "road_trip_game": road_trip_game,
        "homestand_game": homestand_game,
        "games_in_last_5_days": games_in_last_5_days
    }


def get_injuries_from_espn(team_abbr: str) -> dict:
    """
    Scrape ESPN injuries page for a team.
    Returns dict with injury count and impact score.
    Falls back gracefully if scraping fails.
    """
    if not HAS_BEAUTIFULSOUP:
        return {"count": 0, "impact_score": 0.0, "key_players_out": []}
    
    try:
        # ESPN injuries page
        url = "https://www.espn.com/nba/injuries"
        response = urlopen(url, timeout=10)
        html = response.read()
        soup = BeautifulSoup(html, 'html.parser')
        
        # Find team section - ESPN structures it by team
        team_abbr_upper = team_abbr.upper()
        key_players_out = []
        impact_score = 0.0
        
        # Look for team name in various formats
        team_section = None
        for section in soup.find_all(['div', 'section'], class_=re.compile(r'.*team.*|.*injury.*', re.I)):
            text = section.get_text().upper()
            if team_abbr_upper in text:
                team_section = section
                break
        
        if team_section:
            # Count injuries and assess impact
            injury_rows = team_section.find_all(['tr', 'div'], class_=re.compile(r'.*player.*|.*injury.*', re.I))
            for row in injury_rows:
                text = row.get_text()
                # Look for status indicators
                if any(status in text.upper() for status in ['OUT', 'QUESTIONABLE', 'PROBABLE', 'DOUBTFUL']):
                    # Try to extract player name (usually first part of text)
                    player_match = re.search(r'^([A-Z][a-z]+ [A-Z][a-z]+)', text)
                    if player_match:
                        player_name = player_match.group(1)
                        key_players_out.append(player_name)
                        
                        # Weight by status
                        if 'OUT' in text.upper():
                            impact_score += 2.0  # High impact
                        elif 'DOUBTFUL' in text.upper():
                            impact_score += 1.5
                        elif 'QUESTIONABLE' in text.upper():
                            impact_score += 1.0
                        elif 'PROBABLE' in text.upper():
                            impact_score += 0.5
        
        return {
            "count": len(key_players_out),
            "impact_score": impact_score,
            "key_players_out": key_players_out
        }
    except (URLError, Exception):
        # Graceful fallback - return no injuries if scraping fails
        return {"count": 0, "impact_score": 0.0, "key_players_out": []}


def get_injuries_from_file(file_path: str, team_abbr: str) -> dict:
    """
    Read injuries from a CSV file (e.g., exported from Google Sheets).
    Expected format: Team,Player,Status,Impact
    Returns dict with injury count and impact score.
    """
    try:
        if not os.path.exists(file_path):
            return {"count": 0, "impact_score": 0.0, "key_players_out": []}
        
        df = pd.read_csv(file_path)
        
        # Filter for this team
        team_injuries = df[df['Team'].str.upper() == team_abbr.upper()]
        
        if team_injuries.empty:
            return {"count": 0, "impact_score": 0.0, "key_players_out": []}
        
        key_players_out = team_injuries['Player'].tolist()
        impact_scores = []
        
        # Calculate impact from status or impact column
        for _, row in team_injuries.iterrows():
            status = str(row.get('Status', '')).upper()
            impact_val = row.get('Impact', 0)
            
            if pd.notna(impact_val):
                impact_scores.append(float(impact_val))
            elif 'OUT' in status:
                impact_scores.append(2.0)
            elif 'DOUBTFUL' in status:
                impact_scores.append(1.5)
            elif 'QUESTIONABLE' in status:
                impact_scores.append(1.0)
            elif 'PROBABLE' in status:
                impact_scores.append(0.5)
            else:
                impact_scores.append(1.0)  # Default
        
        return {
            "count": len(key_players_out),
            "impact_score": sum(impact_scores),
            "key_players_out": key_players_out
        }
    except Exception:
        return {"count": 0, "impact_score": 0.0, "key_players_out": []}


def get_team_injuries(team_abbr: str, injuries_file: str = None) -> dict:
    """
    Get team injuries from ESPN (primary) or file (fallback).
    Returns dict with injury count and impact score.
    """
    # Try file first if provided (more reliable)
    if injuries_file:
        file_result = get_injuries_from_file(injuries_file, team_abbr)
        if file_result["count"] > 0 or os.path.exists(injuries_file):
            return file_result
    
    # Fallback to ESPN scraping
    return get_injuries_from_espn(team_abbr)


def get_power_rankings_from_file(file_path: str) -> dict:
    """
    Read power rankings from CSV file (e.g., exported from Google Sheets).
    Expected format: Team,Rank,Rating (optional)
    Returns dict mapping team abbreviation to rank/rating.
    """
    try:
        if not os.path.exists(file_path):
            return {}
        
        df = pd.read_csv(file_path)
        rankings = {}
        
        for _, row in df.iterrows():
            team_abbr = str(row.get('Team', '')).upper()
            rank = row.get('Rank', None)
            rating = row.get('Rating', None)
            
            if pd.notna(rank):
                rankings[team_abbr] = {
                    "rank": int(rank),
                    "rating": float(rating) if pd.notna(rating) else None
                }
        
        return rankings
    except Exception:
        return {}


def get_record_vs_similar_teams(team_id: int, opponent_id: int, game_date: date, 
                                similar_criteria: str = "record") -> dict:
    """
    Get team's record against similar teams (by win percentage).
    Returns win percentage and sample size.
    """
    # Get all games this season to calculate team's win percentage
    season_start = date(game_date.year, 10, 1) if game_date.month >= 10 else date(game_date.year - 1, 10, 1)
    team_games = team_games_between(team_id, season_start, game_date)
    opp_games = team_games_between(opponent_id, season_start, game_date)
    
    # Calculate win percentages
    if not team_games.empty and "WL" in team_games.columns:
        team_wins = len(team_games[team_games["WL"] == "W"])
        team_win_pct = team_wins / len(team_games)
    else:
        team_win_pct = 0.5
    
    if not opp_games.empty and "WL" in opp_games.columns:
        opp_wins = len(opp_games[opp_games["WL"] == "W"])
        opp_win_pct = opp_wins / len(opp_games)
    else:
        opp_win_pct = 0.5
    
    if team_games.empty:
        return {"win_pct": 0.5, "games": 0}
    
    # Filter games against teams with similar records (±0.15 win percentage)
    similar_games = []
    
    for _, row in team_games.iterrows():
        matchup = str(row["MATCHUP"])
        # Extract opponent from matchup
        if " vs. " in matchup:
            opp_abbr = matchup.split(" vs. ")[1].strip()
        elif " @ " in matchup:
            opp_abbr = matchup.split(" @ ")[1].strip()
        else:
            continue
        
        # Find opponent team
        opp_team = None
        for team in teams.get_teams():
            if team["abbreviation"] == opp_abbr:
                opp_team = team
                break
        
        if opp_team:
            # Get opponent's games to calculate their win percentage
            opp_opp_games = team_games_between(opp_team["id"], season_start, game_date)
            if not opp_opp_games.empty and "WL" in opp_opp_games.columns:
                opp_opp_wins = len(opp_opp_games[opp_opp_games["WL"] == "W"])
                opp_opp_win_pct = opp_opp_wins / len(opp_opp_games)
            else:
                opp_opp_win_pct = 0.5
            
            # Check if opponent has similar record (within 0.15 win percentage)
            if abs(opp_opp_win_pct - opp_win_pct) <= 0.15:
                similar_games.append(row)
    
    if not similar_games:
        return {"win_pct": 0.5, "games": 0}
    
    # Calculate win percentage
    wins = len([g for g in similar_games if g.get("WL") == "W"])
    total = len(similar_games)
    
    return {
        "win_pct": wins / total if total > 0 else 0.5,
        "games": total
    }


def calculate_opponent_strength(team_id: int, results_df: pd.DataFrame) -> float:
    """
    Calculate average opponent strength based on recent games.
    Uses opponent's win percentage as a proxy for strength.
    Returns average opponent win percentage (0.0 to 1.0).
    """
    if results_df.empty or "MATCHUP" not in results_df.columns:
        return 0.5  # Default to average if no data
    
    # Extract opponent abbreviations from MATCHUP column (format: "TEAM @ OPP" or "TEAM vs. OPP")
    opponent_wins = []
    opponent_games = []
    
    # Get all team IDs for lookup
    all_teams = {t["abbreviation"]: t["id"] for t in teams.get_teams()}
    
    for _, row in results_df.iterrows():
        matchup = str(row["MATCHUP"])
        # Parse matchup to get opponent
        if " vs. " in matchup:
            parts = matchup.split(" vs. ")
            opponent_abbr = parts[1].strip()
        elif " @ " in matchup:
            parts = matchup.split(" @ ")
            opponent_abbr = parts[1].strip()
        else:
            continue
        
        if opponent_abbr in all_teams:
            opp_id = all_teams[opponent_abbr]
            # Get opponent's recent results to calculate their win percentage
            opp_results = last_n_results(opp_id, 10)  # Last 10 games for opponent strength
            if not opp_results.empty and "WL" in opp_results.columns:
                opp_wins = len(opp_results[opp_results["WL"] == "W"])
                opp_games = len(opp_results)
                if opp_games > 0:
                    opponent_wins.append(opp_wins)
                    opponent_games.append(opp_games)
    
    if not opponent_wins:
        return 0.5  # Default to average
    
    # Calculate weighted average opponent win percentage
    total_wins = sum(opponent_wins)
    total_games = sum(opponent_games)
    if total_games > 0:
        return total_wins / total_games
    
    return 0.5


def calculate_team_metrics(results_df: pd.DataFrame) -> dict:
    """Calculate team performance metrics from recent games."""
    if results_df.empty:
        return {
            "avg_points": 0,
            "avg_points_allowed": 0,
            "point_differential": 0,
            "wins": 0,
            "win_pct": 0,
            "win_streak": 0,
            "games_count": 0
        }
    
    games_count = len(results_df)
    wins = len(results_df[results_df["WL"] == "W"]) if "WL" in results_df.columns else 0
    win_pct = wins / games_count if games_count > 0 else 0
    
    # Calculate win streak (consecutive wins from most recent)
    win_streak = 0
    if "WL" in results_df.columns and games_count > 0:
        for _, row in results_df.iterrows():
            if row["WL"] == "W":
                win_streak += 1
            else:
                break
    
    # Calculate scoring averages
    avg_points = results_df["PTS"].mean() if "PTS" in results_df.columns else 0
    
    avg_points_allowed = 0
    if "PTS_OPP" in results_df.columns:
        avg_points_allowed = results_df["PTS_OPP"].mean()
    elif "PLUS_MINUS" in results_df.columns and "PTS" in results_df.columns:
        # Estimate from plus/minus: PTS_OPP = PTS - PLUS_MINUS
        avg_points_allowed = (results_df["PTS"] - results_df["PLUS_MINUS"]).mean()
    
    point_differential = avg_points - avg_points_allowed
    
    return {
        "avg_points": float(avg_points),
        "avg_points_allowed": float(avg_points_allowed),
        "point_differential": float(point_differential),
        "wins": wins,
        "win_pct": win_pct,
        "win_streak": win_streak,
        "games_count": games_count
    }


def predict_matchup(away_id: int, home_id: int, away_abbr: str, home_abbr: str,
                   away_rest: int, home_rest: int, away_games_7: int, home_games_7: int,
                   away_results: pd.DataFrame, home_results: pd.DataFrame, game_date: date = None,
                   injuries_file: str = None, power_rankings_file: str = None) -> dict:
    """
    Predict game outcome using enhanced algorithm with season stats and opponent strength.
    
    Algorithm uses:
    - Season-long offensive/defensive ratings (if available)
    - Recent scoring averages (last 5 games) as fallback/adjustment
    - Opponent strength adjustments
    - Rest advantage adjustments
    - Schedule compression (games in last 7 days)
    - Home court advantage (~3 points)
    - Win streak momentum
    
    Returns: predicted scores, spread, over/under, winner
    """
    # Calculate team metrics from recent games
    away_metrics = calculate_team_metrics(away_results)
    home_metrics = calculate_team_metrics(home_results)
    
    # Get season-long stats
    away_season = get_team_season_stats(away_id)
    home_season = get_team_season_stats(home_id)
    
    # Calculate opponent strength
    away_opp_strength = calculate_opponent_strength(away_id, away_results)
    home_opp_strength = calculate_opponent_strength(home_id, home_results)
    
    # Base predictions: prefer season ratings if available, otherwise use recent averages
    # If we have offensive/defensive ratings, use those (more accurate)
    if away_season.get("off_rating") and home_season.get("def_rating"):
        # Convert ratings to expected points (ratings are per 100 possessions)
        # Estimate possessions per game from pace, or use league average (~100)
        away_pace = away_season.get("pace", 100.0)
        home_pace = home_season.get("pace", 100.0)
        avg_pace = (away_pace + home_pace) / 2
        
        away_base_score = (away_season["off_rating"] * avg_pace) / 100.0
        home_base_score = (home_season["off_rating"] * avg_pace) / 100.0
        
        # Adjust for opponent defense rating
        away_opp_def_rating = home_season.get("def_rating", 0)
        home_opp_def_rating = away_season.get("def_rating", 0)
        
        if away_opp_def_rating > 0:
            away_score = (away_base_score * 0.6) + ((away_opp_def_rating * avg_pace / 100.0) * 0.4)
        else:
            away_score = away_base_score
            
        if home_opp_def_rating > 0:
            home_score = (home_base_score * 0.6) + ((home_opp_def_rating * avg_pace / 100.0) * 0.4)
        else:
            home_score = home_base_score
        
        # Blend with recent form (30% recent, 70% season)
        if away_metrics["avg_points"] > 0:
            away_score = (away_score * 0.7) + (away_metrics["avg_points"] * 0.3)
        if home_metrics["avg_points"] > 0:
            home_score = (home_score * 0.7) + (home_metrics["avg_points"] * 0.3)
    else:
        # Fallback to recent averages if season stats unavailable
        away_base_score = away_metrics["avg_points"]
        home_base_score = home_metrics["avg_points"]
        
        # Adjust for opponent defense (use opponent's points allowed)
        away_opp_defense = home_metrics["avg_points_allowed"]
        home_opp_defense = away_metrics["avg_points_allowed"]
        
        # Blend: 70% own offense, 30% opponent defense adjustment
        away_score = (away_base_score * 0.7) + (away_opp_defense * 0.3)
        home_score = (home_base_score * 0.7) + (home_opp_defense * 0.3)
    
    # Opponent strength adjustment
    # If team played weaker opponents recently, their scores were inflated (adjust down)
    # If team played stronger opponents, their scores were deflated (adjust up)
    # Average opponent strength is 0.5 (50% win rate)
    away_strength_adj = (away_opp_strength - 0.5) * 2.0  # Scale: -1.0 to +1.0
    home_strength_adj = (home_opp_strength - 0.5) * 2.0
    
    # Apply strength adjustment (capped at ~1.5 points):
    # - Weak opponents (opp_strength < 0.5): strength_adj is negative → decreases score (correct)
    # - Strong opponents (opp_strength > 0.5): strength_adj is positive → increases score (correct)
    away_score += away_strength_adj * 1.5
    home_score += home_strength_adj * 1.5
    
    # Rest advantage adjustments (more rest = better performance)
    # Increased impact based on error analysis - we were underestimating margins
    rest_diff = home_rest - away_rest
    rest_adj = min(abs(rest_diff) * 1.2, 6.0)  # Increased from 1.0 to 1.2, cap from 5 to 6
    if rest_diff > 0:
        home_score += rest_adj * 0.6  # Increased from 0.5 to 0.6
        away_score -= rest_adj * 0.6
    else:
        home_score -= rest_adj * 0.6
        away_score += rest_adj * 0.6
    
    # Schedule compression adjustment (more games = fatigue)
    # Each extra game in last 7 days = ~1 point penalty
    games_diff = home_games_7 - away_games_7
    fatigue_adj = min(abs(games_diff) * 1.0, 4.0)  # Cap at 4 points
    if games_diff > 0:
        home_score -= fatigue_adj * 0.5
        away_score += fatigue_adj * 0.5
    else:
        home_score += fatigue_adj * 0.5
        away_score -= fatigue_adj * 0.5
    
    # Situational adjustments
    away_situation = detect_situational_context(away_id, game_date) if game_date else {}
    home_situation = detect_situational_context(home_id, game_date) if game_date else {}
    
    # Back-to-back penalty (typically -2.5 points for second game)
    if away_situation.get("is_second_of_b2b"):
        away_score -= 2.5
    if home_situation.get("is_second_of_b2b"):
        home_score -= 2.5
    
    # Road trip fatigue (longer trips = more fatigue, especially games 3+)
    away_road_trip = away_situation.get("road_trip_game", 0)
    if away_road_trip >= 3:
        away_score -= 1.5  # Fatigue on long road trips
    elif away_road_trip >= 2:
        away_score -= 0.5
    
    # Homestand advantage (first game of homestand gets boost)
    home_homestand = home_situation.get("homestand_game", 0)
    if home_homestand == 1:
        home_score += 1.0  # First game of homestand boost
    
    # Records vs similar teams adjustment
    away_vs_similar = get_record_vs_similar_teams(away_id, home_id, game_date) if game_date else {"win_pct": 0.5, "games": 0}
    home_vs_similar = get_record_vs_similar_teams(home_id, away_id, game_date) if game_date else {"win_pct": 0.5, "games": 0}
    
    # If team has good record vs similar teams (and sample size is meaningful), boost confidence
    if away_vs_similar["games"] >= 5:
        similar_adj = (away_vs_similar["win_pct"] - 0.5) * 2.0  # Scale: -1.0 to +1.0
        away_score += similar_adj * 1.0  # Up to 1 point adjustment
    
    if home_vs_similar["games"] >= 5:
        similar_adj = (home_vs_similar["win_pct"] - 0.5) * 2.0
        home_score += similar_adj * 1.0
    
    # Home court advantage (typically ~3 points in NBA)
    home_court_advantage = 3.0
    home_score += home_court_advantage
    
    # Momentum adjustment (win streak) - increased weight based on results
    # Each win in streak = ~0.6 points (up to 3.6 points) - slightly increased
    away_momentum = min(away_metrics["win_streak"] * 0.6, 3.6)
    home_momentum = min(home_metrics["win_streak"] * 0.6, 3.6)
    away_score += away_momentum
    home_score += home_momentum
    
    # Injury adjustments
    away_injuries = get_team_injuries(away_abbr, injuries_file)
    home_injuries = get_team_injuries(home_abbr, injuries_file)
    
    # Apply injury impact (each point of impact score = ~1 point reduction)
    # Cap at 8 points to avoid over-penalizing
    away_injury_penalty = min(away_injuries["impact_score"] * 1.0, 8.0)
    home_injury_penalty = min(home_injuries["impact_score"] * 1.0, 8.0)
    away_score -= away_injury_penalty
    home_score -= home_injury_penalty
    
    # Power rankings adjustment (if available)
    if power_rankings_file:
        rankings = get_power_rankings_from_file(power_rankings_file)
        away_rank = rankings.get(away_abbr.upper(), {}).get("rank")
        home_rank = rankings.get(home_abbr.upper(), {}).get("rank")
        
        if away_rank and home_rank:
            # Lower rank number = better team
            # Difference in rankings translates to point adjustment
            rank_diff = home_rank - away_rank  # Positive = home ranked lower (worse)
            # Each rank difference = ~0.3 points (capped at 5 points)
            rank_adj = min(abs(rank_diff) * 0.3, 5.0)
            if rank_diff > 0:  # Home ranked lower (worse)
                home_score -= rank_adj * 0.5
                away_score += rank_adj * 0.5
            else:  # Away ranked lower (worse)
                home_score += rank_adj * 0.5
                away_score -= rank_adj * 0.5
    
    # Round to reasonable scores
    away_predicted = round(away_score)
    home_predicted = round(home_score)
    
    # Calculate spread and total
    spread = home_predicted - away_predicted
    over_under = away_predicted + home_predicted
    
    # Determine winner
    if home_predicted > away_predicted:
        winner = home_abbr
        winner_margin = spread
    else:
        winner = away_abbr
        winner_margin = abs(spread)
    
    return {
        "away_score": away_predicted,
        "home_score": home_predicted,
        "spread": spread,
        "over_under": over_under,
        "winner": winner,
        "winner_margin": winner_margin,
        "away_metrics": away_metrics,
        "home_metrics": home_metrics
    }
