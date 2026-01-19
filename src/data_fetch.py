"""Data fetching module for NBA API calls and caching."""
import hashlib
import json
from datetime import datetime, date
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from nba_api.stats.static import teams
from nba_api.stats.endpoints import ScoreboardV2, LeagueGameFinder

# Cache configuration
CACHE_DIR = Path(".cache")
ET_TIMEZONE = ZoneInfo("America/New_York")  # Eastern Time
CACHE_DIR.mkdir(exist_ok=True)


def get_cache_key(prefix: str, **kwargs) -> str:
    """Generate a cache key from parameters."""
    key_str = f"{prefix}_{json.dumps(kwargs, sort_keys=True)}"
    return hashlib.md5(key_str.encode()).hexdigest()


def get_cache_path(cache_key: str) -> Path:
    """Get the full path for a cache file."""
    return CACHE_DIR / f"{cache_key}.json"


def is_cache_valid(cache_path: Path) -> bool:
    """Check if cache file exists and is still valid (same day in Eastern Time)."""
    if not cache_path.exists():
        return False
    
    # Get file modification time and convert to Eastern Time
    file_time = datetime.fromtimestamp(cache_path.stat().st_mtime, tz=ET_TIMEZONE)
    file_date = file_time.date()
    
    # Get current date in Eastern Time
    current_time = datetime.now(ET_TIMEZONE)
    current_date = current_time.date()
    
    # Cache is valid if it's from the same day (in Eastern Time)
    return file_date == current_date


def load_from_cache(cache_path: Path) -> pd.DataFrame:
    """Load a DataFrame from cache JSON file."""
    try:
        with open(cache_path, 'r') as f:
            data = json.load(f)
        # Convert list of dicts back to DataFrame
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        # Convert GAME_DATE back to datetime if it exists
        if "GAME_DATE" in df.columns:
            df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"])
        return df
    except Exception:
        # If cache is corrupted, return empty and let it regenerate
        return pd.DataFrame()


def save_to_cache(cache_path: Path, df: pd.DataFrame):
    """Save a DataFrame to cache as JSON."""
    try:
        if df.empty:
            # Save empty list for empty dataframes
            data = []
        else:
            # Convert DataFrame to list of dicts
            df_copy = df.copy()
            # Convert datetime to string for JSON serialization
            if "GAME_DATE" in df_copy.columns:
                df_copy["GAME_DATE"] = df_copy["GAME_DATE"].astype(str)
            data = df_copy.to_dict('records')
        
        with open(cache_path, 'w') as f:
            json.dump(data, f)
    except Exception:
        # If caching fails, just continue without cache
        pass


def get_team_id(abbr: str) -> int:
    """Get team ID from abbreviation."""
    abbr = abbr.upper()
    t = [t for t in teams.get_teams() if t["abbreviation"] == abbr]
    if not t:
        valid = ", ".join(sorted({x["abbreviation"] for x in teams.get_teams()}))
        raise SystemExit(f"Unknown team abbr '{abbr}'. Valid: {valid}")
    return t[0]["id"]


def parse_matchup(s: str):
    """Parse matchup string (e.g., 'NOP@IND') into away and home abbreviations."""
    s = s.strip().upper().replace(" ", "")
    if "@" not in s:
        raise SystemExit("Matchup must look like NOP@IND (away@home).")
    away, home = s.split("@", 1)
    return away, home


def scoreboard_has_game(game_date: date, away_abbr: str, home_abbr: str) -> bool:
    """Check if a game exists on the scoreboard for the given date."""
    # Check cache first
    cache_key = get_cache_key("scoreboard", date=str(game_date), away=away_abbr, home=home_abbr)
    cache_path = get_cache_path(cache_key)
    
    if is_cache_valid(cache_path):
        try:
            with open(cache_path, 'r') as f:
                cached_result = json.load(f)
            return cached_result.get("has_game", False)
        except Exception:
            pass
    
    # ScoreboardV2 expects MM/DD/YYYY
    game_date_str = game_date.strftime("%m/%d/%Y")
    sb = ScoreboardV2(game_date=game_date_str)
    game_header = sb.get_data_frames()[0]  # "GameHeader"
    if game_header.empty:
        result = False
    else:
        away_id = get_team_id(away_abbr)
        home_id = get_team_id(home_abbr)

        # Columns are typically HOME_TEAM_ID / VISITOR_TEAM_ID
        cols = set(game_header.columns)
        if not {"HOME_TEAM_ID", "VISITOR_TEAM_ID"}.issubset(cols):
            # If NBA changes schema, don't pretend we can validate.
            result = True
        else:
            match = game_header[
                (game_header["HOME_TEAM_ID"] == home_id) &
                (game_header["VISITOR_TEAM_ID"] == away_id)
            ]
            result = not match.empty
    
    # Cache the result
    try:
        with open(cache_path, 'w') as f:
            json.dump({"has_game": result}, f)
    except Exception:
        pass
    
    return result


def team_games_between(team_id: int, start: date, end: date) -> pd.DataFrame:
    """Get all games for a team between start and end dates."""
    # Check cache first
    cache_key = get_cache_key("team_games", team_id=team_id, start=str(start), end=str(end))
    cache_path = get_cache_path(cache_key)
    
    if is_cache_valid(cache_path):
        cached_df = load_from_cache(cache_path)
        if not cached_df.empty or cache_path.exists():
            return cached_df
    
    # LeagueGameFinder supports date_from / date_to in MM/DD/YYYY
    lgf = LeagueGameFinder(
        team_id_nullable=team_id,
        date_from_nullable=start.strftime("%m/%d/%Y"),
        date_to_nullable=end.strftime("%m/%d/%Y"),
    )
    df = lgf.get_data_frames()[0]
    if df.empty:
        # Cache empty results too
        save_to_cache(cache_path, df)
        return df
    df = df.copy()
    df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"])
    df = df.sort_values("GAME_DATE", ascending=False)
    
    # Save to cache
    save_to_cache(cache_path, df)
    return df


def last_n_results(team_id: int, n: int) -> pd.DataFrame:
    """Get last n games for a team."""
    # Check cache first (cache by team_id only, since we want all recent games)
    cache_key = get_cache_key("last_n_results", team_id=team_id)
    cache_path = get_cache_path(cache_key)
    
    if is_cache_valid(cache_path):
        cached_df = load_from_cache(cache_path)
        if not cached_df.empty or cache_path.exists():
            # Return first n games from cached data
            if not cached_df.empty:
                return cached_df.head(n)
            return cached_df
    
    lgf = LeagueGameFinder(team_id_nullable=team_id)
    df = lgf.get_data_frames()[0]
    
    # Handle empty results
    if df.empty:
        save_to_cache(cache_path, df)
        return pd.DataFrame()
    
    df = df.copy()
    
    # Ensure GAME_DATE column exists and convert to datetime
    if "GAME_DATE" not in df.columns:
        save_to_cache(cache_path, pd.DataFrame())
        return pd.DataFrame()
    
    df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"])
    df = df.sort_values("GAME_DATE", ascending=False)
    
    # Cache the full sorted dataframe (not just n games)
    save_to_cache(cache_path, df)
    
    # Return first n games
    df = df.head(n)
    
    # Handle case where we have fewer than n games
    if df.empty:
        return pd.DataFrame()

    # Opponent points often not present; compute from PLUS_MINUS if available.
    if "PTS_OPP" not in df.columns and "PLUS_MINUS" in df.columns and "PTS" in df.columns:
        df["PTS_OPP"] = df["PTS"] - df["PLUS_MINUS"]

    keep = ["GAME_DATE", "MATCHUP", "WL", "PTS"]
    if "PTS_OPP" in df.columns:
        keep.append("PTS_OPP")
    elif "PLUS_MINUS" in df.columns:
        keep.append("PLUS_MINUS")
    
    # Only return columns that actually exist
    keep = [col for col in keep if col in df.columns]
    return df[keep]


def head_to_head_last_n(team_a_id: int, team_b_id: int, n: int) -> pd.DataFrame:
    """Get last n head-to-head games between two teams."""
    # Check cache first
    cache_key = get_cache_key("head_to_head", team_a_id=team_a_id, team_b_id=team_b_id)
    cache_path = get_cache_path(cache_key)
    
    if is_cache_valid(cache_path):
        cached_df = load_from_cache(cache_path)
        if not cached_df.empty or cache_path.exists():
            # Return first n games from cached data
            if not cached_df.empty:
                return cached_df.head(n)
            return cached_df
    
    lgf = LeagueGameFinder(team_id_nullable=team_a_id, vs_team_id_nullable=team_b_id)
    df = lgf.get_data_frames()[0]
    if df.empty:
        save_to_cache(cache_path, df)
        return df
    df = df.copy()
    
    # Ensure GAME_DATE column exists and convert to datetime
    if "GAME_DATE" not in df.columns:
        save_to_cache(cache_path, pd.DataFrame())
        return pd.DataFrame()
    
    df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"])
    df = df.sort_values("GAME_DATE", ascending=False)
    
    # Cache the full sorted dataframe
    save_to_cache(cache_path, df)
    
    # Return first n games
    df = df.head(n)
    
    # Handle case where we have fewer than n games after filtering
    if df.empty:
        return pd.DataFrame()

    if "PTS_OPP" not in df.columns and "PLUS_MINUS" in df.columns and "PTS" in df.columns:
        df["PTS_OPP"] = df["PTS"] - df["PLUS_MINUS"]

    keep = ["GAME_DATE", "MATCHUP", "WL", "PTS"]
    if "PTS_OPP" in df.columns:
        keep.append("PTS_OPP")
    elif "PLUS_MINUS" in df.columns:
        keep.append("PLUS_MINUS")
    
    # Only return columns that actually exist
    keep = [col for col in keep if col in df.columns]
    return df[keep]


def get_team_season_stats(team_id: int, season: str = None) -> dict:
    """
    Get team season-long statistics by calculating from all games this season.
    Returns dict with key metrics (ppg, papg, off_rating, def_rating, pace) or empty dict if unavailable.
    Uses LeagueGameFinder to fetch all games and calculate averages.
    """
    # Check cache first
    cache_key = get_cache_key("team_season_stats", team_id=team_id, season=season or "current")
    cache_path = get_cache_path(cache_key)
    
    if is_cache_valid(cache_path):
        try:
            with open(cache_path, 'r') as f:
                cached_data = json.load(f)
            return cached_data
        except Exception:
            pass
    
    try:
        # Get current season if not specified (format: YYYY-YY, e.g., 2023-24)
        if season is None:
            today = date.today()
            # NBA season typically starts in October, so if we're before October, use previous season
            if today.month < 10:
                season = f"{today.year - 1}-{str(today.year)[2:]}"
            else:
                season = f"{today.year}-{str(today.year + 1)[2:]}"
        
        # Get season start date (October of season year)
        season_year = int(season.split('-')[0])
        season_start = date(season_year, 10, 1)
        season_end = date.today()
        
        # Fetch all games this season using LeagueGameFinder
        lgf = LeagueGameFinder(
            team_id_nullable=team_id,
            date_from_nullable=season_start.strftime("%m/%d/%Y"),
            date_to_nullable=season_end.strftime("%m/%d/%Y")
        )
        df = lgf.get_data_frames()[0]
        
        if df.empty:
            return {}
        
        # Calculate season averages
        stats = {}
        
        # Points per game
        if "PTS" in df.columns:
            stats["ppg"] = float(df["PTS"].mean())
        
        # Points allowed per game
        if "PTS_OPP" in df.columns:
            stats["papg"] = float(df["PTS_OPP"].mean())
        elif "PLUS_MINUS" in df.columns and "PTS" in df.columns:
            # Estimate: PTS_OPP = PTS - PLUS_MINUS
            stats["papg"] = float((df["PTS"] - df["PLUS_MINUS"]).mean())
        
        # Calculate offensive and defensive ratings (approximate)
        # Offensive rating ≈ points per 100 possessions
        # We'll estimate possessions from points (rough approximation: ~100 possessions per game)
        # A more accurate calculation would need pace data, but this gives us a baseline
        if stats.get("ppg", 0) > 0:
            # Rough estimate: assume ~100 possessions per game (league average)
            # Offensive rating = (PPG / 100) * 100 = PPG (simplified)
            stats["off_rating"] = stats["ppg"]  # Simplified - actual would need pace
            stats["pace"] = 100.0  # Default pace estimate
        
        if stats.get("papg", 0) > 0:
            stats["def_rating"] = stats["papg"]  # Simplified - actual would need pace
        
        # Save to cache
        try:
            with open(cache_path, 'w') as f:
                json.dump(stats, f)
        except Exception:
            pass
        
        return stats
    except Exception:
        return {}
