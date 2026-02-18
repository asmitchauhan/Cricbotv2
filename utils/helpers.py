"""
Utility functions and constants for Cricbot
"""

import discord
from typing import Optional, Dict

# Cricket team flag mappings
TEAM_FLAGS_SHORT = {
    "afg": ":flag_af:",
    "aus": ":flag_au:",
    "ban": ":flag_bd:",
    "eng": ":england:",
    "ind": ":flag_in:",
    "ire": ":flag_ie:",
    "nz": ":flag_nz:",
    "pak": ":flag_pk:",
    "rsa": ":flag_za:",
    "sl": ":flag_lk:",
    "wi": ":palm_tree:",
    "zim": ":flag_zw:",
    "sco": ":scotland:",
    "ned": ":flag_nl:",
    "usa": ":flag_us:",
    "oma": ":flag_om:",
    "uae": ":flag_ae:",
    "nam": ":flag_na:",
    "nep": ":flag_np:",
    "can": ":flag_ca:",
    "hk": ":flag_hk:",
    "mly": ":flag_my:",
    "png": ":flag_pg:",
    "ita": ":flag_it:"
}

TEAM_FLAGS_FULL = {
    "afg": ":flag_af:",
    "aus": ":flag_au:",
    "ban": ":flag_bd:",
    "eng": ":england:",
    "ind": ":flag_in:",
    "ire": ":flag_ie:",
    "nz": ":flag_nz:",
    "pak": ":flag_pk:",
    "rsa": ":flag_za:",
    "sl": ":flag_lk:",
    "wi": ":palm_tree:",
    "zim": ":flag_zw:",
    "sco": ":scotland:",
    "ned": ":flag_nl:",
    "usa": ":flag_us:",
    "oma": ":flag_om:",
    "uae": ":flag_ae:",
    "nam": ":flag_na:",
    "nep": ":flag_np:",
    "can": ":flag_ca:",
    "hk": ":flag_hk:",
    "mly": ":flag_my:",
    "png": ":flag_pg:",
    "ita": ":flag_it:"
}

# Team name normalization
TEAM_ALIASES = {
    "india": "ind",
    "australia": "aus",
    "sa": "rsa",
    "south africa": "rsa",
    "new zealand": "nz",
    "pakistan": "pak",
    "afghanistan": "afg",
    "sri lanka": "sl",
    "england": "eng",
    "netherlands": "ned",
    "bangladesh": "ban",
    "west indies": "wi",
    "zimbabwe": "zim",
    "ireland": "ire",
    "scotland": "sco",
    "usa": "usa",
    "united states": "usa",
    "italy": "ita"
}

# Valid series for filtering
VALID_SERIES = [
    "Indian Premier League",
    "Big Bash League",
    "Pakistan Super League",
    "Caribbean Premier League",
    "Major League Cricket",
    "Lanka Premier League",
    "One-Day Cup",
    "T20I",
    "County",
    "World Cup",
    "Test",
    "ODI"
]

# Color scheme for embeds
class Colors:
    """Color constants for embeds"""
    PRIMARY = 0x2ecc71      # Green
    SUCCESS = 0x3498db      # Blue
    WARNING = 0xf39c12      # Orange
    ERROR = 0xe74c3c        # Red
    INFO = 0x9b59b6         # Purple
    LIVE = 0xe91e63         # Pink/Red for live matches

def get_team_flag(team_name: str, use_full: bool = False) -> str:
    """
    Get flag emoji for a team
    
    Args:
        team_name: Team name or abbreviation
        use_full: Whether to use full name mapping
    
    Returns:
        Flag emoji or empty string if not found
    """
    mapping = TEAM_FLAGS_FULL if use_full else TEAM_FLAGS_SHORT
    team_lower = team_name.lower()
    
    for key, flag in mapping.items():
        if key.lower() in team_lower or team_lower in key.lower():
            return flag
    
    return ""

def normalize_team_name(team_name: str) -> str:
    """
    Normalize team name to standard abbreviation
    
    Args:
        team_name: Team name to normalize
    
    Returns:
        Normalized team abbreviation
    """
    team_lower = team_name.lower().strip()
    return TEAM_ALIASES.get(team_lower, team_lower)

def format_rank(rank: str) -> str:
    """
    Format rank with leading zero for single digits
    
    Args:
        rank: Rank as string
    
    Returns:
        Formatted rank
    """
    try:
        rank_num = int(rank)
        return f"{rank_num:02d}"
    except ValueError:
        return rank

def create_error_embed(title: str, description: str = "") -> discord.Embed:
    """
    Create a standardized error embed
    
    Args:
        title: Error title
        description: Error description
    
    Returns:
        Discord Embed object
    """
    embed = discord.Embed(
        title=f"❌ {title}",
        description=description,
        color=Colors.ERROR
    )
    embed.set_footer(text="Cricbot • Your Cricket Companion")
    return embed

def create_success_embed(title: str, description: str = "") -> discord.Embed:
    """
    Create a standardized success embed
    
    Args:
        title: Success title
        description: Success description
    
    Returns:
        Discord Embed object
    """
    embed = discord.Embed(
        title=f"✅ {title}",
        description=description,
        color=Colors.SUCCESS
    )
    embed.set_footer(text="Cricbot • Your Cricket Companion")
    return embed

def create_info_embed(title: str, description: str = "") -> discord.Embed:
    """
    Create a standardized info embed
    
    Args:
        title: Info title
        description: Info description
    
    Returns:
        Discord Embed object
    """
    embed = discord.Embed(
        title=title,
        description=description,
        color=Colors.INFO
    )
    embed.set_footer(text="Cricbot • Your Cricket Companion")
    return embed

def create_live_embed(title: str, description: str = "") -> discord.Embed:
    """
    Create a live match embed with special styling
    
    Args:
        title: Embed title
        description: Embed description
    
    Returns:
        Discord Embed object
    """
    embed = discord.Embed(
        title=f"🔴 LIVE • {title}",
        description=description,
        color=Colors.LIVE
    )
    embed.set_footer(text="Cricbot • Live Cricket Updates")
    return embed

def format_score(runs: str, wickets: str, overs: str, run_rate: str) -> str:
    """
    Format score in a standardized way
    
    Args:
        runs: Runs scored
        wickets: Wickets fallen
        overs: Overs bowled
        run_rate: Current run rate
    
    Returns:
        Formatted score string
    """
    return f"**{runs}/{wickets}** ({overs} ov) • RR: {run_rate}"

def format_batter_stats(name: str, runs: str, balls: str, is_striker: bool = False) -> str:
    """
    Format batter statistics
    
    Args:
        name: Batter name
        runs: Runs scored
        balls: Balls faced
        is_striker: Whether batter is on strike
    
    Returns:
        Formatted batter stats
    """
    striker_mark = "*" if is_striker else ""
    return f"{name}{striker_mark}: **{runs}** ({balls})"

def format_bowler_stats(name: str, wickets: str, runs: str, overs: str, economy: str, is_striker: bool = False) -> str:
    """
    Format bowler statistics
    
    Args:
        name: Bowler name
        wickets: Wickets taken
        runs: Runs conceded
        overs: Overs bowled
        economy: Economy rate
        is_striker: Whether bowling currently
    
    Returns:
        Formatted bowler stats
    """
    striker_mark = "*" if is_striker else ""
    return f"{name}{striker_mark}: **{wickets}/{runs}** ({overs} ov) • Eco: {economy}"

def validate_format(format_type: str) -> Optional[str]:
    """
    Validate and normalize cricket format
    
    Args:
        format_type: Format to validate (test, odi, t20, t20i)
    
    Returns:
        Normalized format or None if invalid
    """
    format_lower = format_type.lower().strip()
    
    if format_lower in ['odi', 't20', 'test']:
        return format_lower
    elif format_lower == 't20i':
        return 't20'
    
    return None

def get_format_emoji(format_type: str) -> str:
    """
    Get emoji for cricket format
    
    Args:
        format_type: Cricket format
    
    Returns:
        Format emoji
    """
    format_lower = format_type.lower()
    emojis = {
        'test': '🏏',
        'odi': '🎯',
        't20': '⚡'
    }
    return emojis.get(format_lower, '🏏')