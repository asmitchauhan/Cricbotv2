"""
Stats Cog - Handles player statistics commands
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging
from typing import Optional, Dict, List

from utils.api_client import CricketAPI
from utils.helpers import create_error_embed, create_info_embed, Colors

logger = logging.getLogger('Cricbot.Stats')


class Stats(commands.Cog):
    """Cog for player statistics commands"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.api = CricketAPI()
    
    @app_commands.command(name="stats", description="Get detailed statistics for a cricket player")
    @app_commands.describe(player_name="Name of the cricket player")
    async def stats(self, interaction: discord.Interaction, player_name: str):
        """
        Fetch and display player statistics (batting and bowling)
        
        Args:
            interaction: Discord interaction
            player_name: Name of the player to search
        """
        await interaction.response.defer(thinking=True)
        
        try:
            # Step 1: Search for the player
            logger.info(f"Searching for player: {player_name}")
            search_results = await self.api.search_player(player_name)
            
            if not search_results or "player" not in search_results:
                embed = create_error_embed(
                    "Player Not Found",
                    f"Could not find any player named **{player_name}**.\nPlease check the spelling and try again."
                )
                await interaction.followup.send(embed=embed)
                return
            
            players = search_results.get("player", [])
            
            if len(players) == 0:
                embed = create_error_embed(
                    "Player Not Found",
                    f"Could not find any player named **{player_name}**.\nPlease check the spelling and try again."
                )
                await interaction.followup.send(embed=embed)
                return
            
            # If multiple players found, use the first one (most relevant)
            if len(players) > 1:
                player_list = "\n".join([f"• {p.get('name', 'Unknown')}" for p in players[:5]])
                logger.info(f"Multiple players found, using first match. All matches:\n{player_list}")
            
            # Get the first player
            player = players[0]
            player_id = player.get("id")
            player_name_found = player.get("name", "Unknown Player")
            
            logger.info(f"Using player: {player_name_found} (ID: {player_id})")
            
            # Step 2: Fetch batting stats
            logger.info(f"Fetching batting stats for player ID: {player_id}")
            batting_stats = await self.api.get_player_stats(player_id, "batting")
            
            # Step 3: Fetch bowling stats
            logger.info(f"Fetching bowling stats for player ID: {player_id}")
            bowling_stats = await self.api.get_player_stats(player_id, "bowling")
            
            if not batting_stats and not bowling_stats:
                embed = create_error_embed(
                    "Stats Unavailable",
                    f"Could not fetch statistics for **{player_name_found}**."
                )
                await interaction.followup.send(embed=embed)
                return
            
            # Create the main embed
            embed = discord.Embed(
                title=f"{player_name_found}",
                color=Colors.PRIMARY
            )
            
            # Add Cricbuzz profile link if available
            cricbuzz_link = None
            if batting_stats and "appIndex" in batting_stats:
                cricbuzz_link = batting_stats["appIndex"].get("webURL")
            
            if cricbuzz_link:
                embed.url = cricbuzz_link
            
            has_batting = batting_stats and "headers" in batting_stats and "values" in batting_stats
            has_bowling = bowling_stats and "headers" in bowling_stats and "values" in bowling_stats
            
            # --- Batting table ---
            if has_batting:
                table_text = self._build_stat_table(
                    batting_stats.get("headers", []),
                    batting_stats.get("values", []),
                    "batting"
                )
                if table_text:
                    embed.add_field(
                        name="Batting",
                        value=table_text,
                        inline=False
                    )
            
            # --- Bowling table ---
            if has_bowling:
                table_text = self._build_stat_table(
                    bowling_stats.get("headers", []),
                    bowling_stats.get("values", []),
                    "bowling"
                )
                if table_text:
                    embed.add_field(
                        name="Bowling",
                        value=table_text,
                        inline=False
                    )
            
            await interaction.followup.send(embed=embed)
            logger.info(f"Successfully displayed stats for {player_name_found}")
            
        except Exception as e:
            logger.error(f"Error in stats command: {e}", exc_info=True)
            embed = create_error_embed(
                "Error",
                "An error occurred while fetching player statistics. Please try again later."
            )
            await interaction.followup.send(embed=embed)
    
    def _build_stat_table(self, headers: List[str], values: List[Dict], stat_type: str) -> str:
        """
        Build a monospace code-block table matching the points_table.py UI style.

        Layout (columns = formats, rows = stats):

            Stat         Test    ODI     T20
            ───────────────────────────────
            Matches        85     132      94
            Runs         7240   11234    3201
            ...

        Args:
            headers:   Column headers from the API (includes 'Test', 'ODI', 'T20', etc.)
            values:    Row data from the API
            stat_type: 'batting' or 'bowling'

        Returns:
            A Discord-ready code-block string, or empty string if no data.
        """
        allowed_formats = ["Test", "ODI", "T20"]
        formats = [h for h in headers if h in allowed_formats]
        
        if not formats:
            return ""
        
        # Which stats to show and in which order
        if stat_type == "batting":
            important_stats = ["Matches", "Innings", "Runs", "Highest", "Average", "SR", "100s", "50s"]
        else:
            important_stats = ["Matches", "Innings", "Wickets", "Avg", "Eco", "SR", "BBI", "5w"]
        
        # Build format-index map
        format_indices = {h: i for i, h in enumerate(headers) if h in allowed_formats}
        
        # Collect rows: {stat_name: {fmt: value}}
        rows: Dict[str, Dict[str, str]] = {}
        for row in values:
            if "values" not in row:
                continue
            row_values = row["values"]
            if not row_values:
                continue
            stat_name = row_values[0]
            if stat_name not in important_stats:
                continue
            rows[stat_name] = {}
            for fmt in formats:
                idx = format_indices.get(fmt)
                if idx is not None and idx < len(row_values):
                    rows[stat_name][fmt] = str(row_values[idx])
                else:
                    rows[stat_name][fmt] = "-"
        
        if not rows:
            return ""
        
        # ── Column widths ──────────────────────────────────────────────
        stat_col_width = max(len(s) for s in rows) + 1   # stat name column
        fmt_col_width  = max(
            max(len(fmt) for fmt in formats),
            max(
                len(rows[s].get(fmt, "-"))
                for s in rows
                for fmt in formats
            )
        ) + 2                                             # value columns

        # ── Build table ────────────────────────────────────────────────
        # Header row
        header_row = f"{'Stat':<{stat_col_width}}" + "".join(
            f"{fmt:>{fmt_col_width}}" for fmt in formats
        )
        separator = "─" * len(header_row)

        data_rows = []
        for stat_name in important_stats:          # preserve logical order
            if stat_name not in rows:
                continue
            row_line = f"{stat_name:<{stat_col_width}}" + "".join(
                f"{rows[stat_name].get(fmt, '-'):>{fmt_col_width}}" for fmt in formats
            )
            data_rows.append(row_line)
        
        table_text = "```\n"
        table_text += header_row + "\n"
        table_text += separator  + "\n"
        table_text += "\n".join(data_rows) + "\n"
        table_text += "```"
        
        # Discord field value hard limit = 1024 chars
        if len(table_text) > 1024:
            table_text = table_text[:1020] + "```"
        
        return table_text
    
    async def cog_unload(self):
        """Cleanup when cog is unloaded"""
        await self.api.close()


async def setup(bot: commands.Bot):
    """Add cog to bot"""
    await bot.add_cog(Stats(bot))