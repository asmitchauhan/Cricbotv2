"""
Live Score Cog - Handles live cricket score commands
"""

import discord
from discord import app_commands
from discord.ext import commands
from typing import List
import logging

from utils.helpers import (
    normalize_team_name,
    get_team_flag,
    create_error_embed,
    Colors
)
from utils.api_client import CricketAPI

logger = logging.getLogger("Cricbot.LiveScore")


class RefreshView(discord.ui.View):
    """View with refresh button for live scores"""

    def __init__(self, cog, match_id: str):
        super().__init__(timeout=None)
        self.cog = cog
        self.match_id = match_id

    @discord.ui.button(label="🔄 Refresh", style=discord.ButtonStyle.primary)
    async def refresh_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await interaction.response.defer()

        try:
            scorecard_data = await self.cog.api.get_match_scorecard(self.match_id)
            if not scorecard_data:
                await interaction.followup.send(
                    embed=create_error_embed(
                        "Error",
                        "Failed to fetch updated score data."
                    ),
                    ephemeral=True
                )
                return

            embed = self.cog._build_embed(scorecard_data)
            await interaction.edit_original_response(embed=embed, view=self)

        except Exception as e:
            logger.error(f"Refresh error: {e}")
            await interaction.followup.send(
                embed=create_error_embed(
                    "Error",
                    "Something went wrong while refreshing."
                ),
                ephemeral=True
            )


class LiveScore(commands.Cog):
    """Cog for handling live cricket scores"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.api = CricketAPI()

    async def match_autocomplete(
        self,
        interaction: discord.Interaction,
        current: str,
    ) -> List[app_commands.Choice[str]]:
        """Autocomplete for live matches"""
        try:
            live_matches = await self.api.get_all_live_matches()

            choices = []
            for match in live_matches:
                choices.append(
                    app_commands.Choice(
                        name=match["display"][:100],
                        value=match["match_id"]
                    )
                )

            if current:
                choices = [
                    choice for choice in choices
                    if current.lower() in choice.name.lower()
                ]

            return choices[:25]

        except Exception as e:
            logger.error(f"Autocomplete error: {e}")
            return []

    @app_commands.command(
        name="live_score",
        description="Get live scorecard of an ongoing match"
    )
    @app_commands.describe(
        match="Select an ongoing match"
    )
    @app_commands.autocomplete(match=match_autocomplete)
    async def live_score(
        self,
        interaction: discord.Interaction,
        match: str
    ):
        await interaction.response.defer(thinking=True)

        match_id = match

        scorecard_data = await self.api.get_match_scorecard(match_id)
        if not scorecard_data:
            await interaction.followup.send(
                embed=create_error_embed(
                    "Error",
                    "Failed to fetch live score data."
                )
            )
            return

        try:
            embed = self._build_embed(scorecard_data)
            view = RefreshView(self, match_id)
            await interaction.followup.send(embed=embed, view=view)

        except Exception as e:
            logger.error(f"Live score error: {e}")
            await interaction.followup.send(
                embed=create_error_embed(
                    "Error",
                    "Something went wrong while processing the match."
                )
            )

    # -------------------------------------------------------------

    def _build_embed(self, data: dict) -> discord.Embed:
        scorecards = data.get("scorecard", [])
        if not scorecards:
            raise ValueError("No scorecard available")

        team1 = scorecards[0]
        team2 = scorecards[1] if len(scorecards) > 1 else None

        # ----- SERIES / STATUS -----
        raw_series = (
            data.get("appindex", {})
            .get("seotitle", "Live Cricket")
            .split(" - ")[-1]
            .replace(" | Cricbuzz.com", "")
        )

        if "," in raw_series:
            series = raw_series.split(",", 1)[1].strip()
        else:
            series = raw_series

        status = data.get("status", "Match in progress")
        is_complete = data.get("ismatchcomplete", False)

        # ----- TEAM NAMES -----
        def team_display(team):
            name = team.get("batteamsname", "Team")
            flag = get_team_flag(name)
            return f"{flag} {name}" if flag else name

        t1_name = team_display(team1)

        if team2:
            t2_name = team_display(team2)
        else:
            import re
            seotitle = data.get("appindex", {}).get("seotitle", "")
            t2_name = "TBD"

            if " vs " in seotitle.lower():
                pattern = r'([A-Z]{2,3})\s+vs\s+([A-Z]{2,3})'
                m = re.search(pattern, seotitle, re.IGNORECASE)
                if m:
                    team1_abbr = m.group(1).upper()
                    team2_abbr = m.group(2).upper()
                    batting_team_abbr = team1.get("batteamsname", "").upper()
                    other_abbr = team2_abbr if batting_team_abbr == team1_abbr else team1_abbr
                    flag = get_team_flag(other_abbr)
                    t2_name = f"{flag} {other_abbr}" if flag else other_abbr

        # ----- SCORES -----
        def score_line(team):
            if not team:
                return "Yet to bat"
            return (
                f"{team.get('score', 0)}/{team.get('wickets', 0)} "
                f"({team.get('overs', 0)})  RR: {team.get('runrate', '0.00')}"
            )

        t1_score = score_line(team1)
        t2_score = score_line(team2)

        description = (
            f"**{series}**\n\n"
            f"**{t1_name}: `{t1_score}`**\n\n"
            f"**{t2_name}: `{t2_score}`**\n\n"
            f"**`{status}`**"
        )

        embed = discord.Embed(
            title="🏏 LIVE SCORE",
            description=description,
            color=Colors.LIVE
        )

        if not is_complete:
            self._add_live_stats(embed, scorecards)

        return embed

    # -------------------------------------------------------------

    def _add_live_stats(self, embed: discord.Embed, scorecards: list):
        try:
            batting = scorecards[1] if len(scorecards) > 1 else scorecards[0]

            # ================= BATTERS =================
            batsmen = [
                b for b in batting.get("batsman", [])
                if b.get("outdec") == "batting"
            ]

            if len(batsmen) >= 2:
                striker     = batsmen[0]
                non_striker = batsmen[1]

                bat_table = self._build_batter_table(striker, non_striker)
                embed.add_field(name="", value=bat_table, inline=False)

            # ================= BOWLER =================
            bowlers = batting.get("bowler", [])
            current_bowler = None
            for b in bowlers:
                overs_str = str(b.get("overs", "0"))
                if "." in overs_str:
                    parts = overs_str.split(".")
                    if len(parts) == 2 and parts[1] != "0":
                        current_bowler = b
                        break

            if current_bowler:
                bowl_table = self._build_bowler_table(current_bowler)
                embed.add_field(name="", value=bowl_table, inline=False)



        except Exception as e:
            logger.error(f"Live stats error: {e}")

    # ------------------------------------------------------------------
    # Table builders (stats-style monospace)
    # ------------------------------------------------------------------

    @staticmethod
    def _build_batter_table(striker: dict, non_striker: dict) -> str:
        """
        Build a monospace table for the two current batters.

        Layout:
            Batter          R    B   SR
            ───────────────────────────
            Striker Name   42   30  140.0
            NonStriker      8   12   66.7
        """
        headers = ["Batter", "R", "B", "SR"]

        def sr(runs, balls):
            try:
                return f"{(int(runs) / int(balls)) * 100:.1f}" if int(balls) > 0 else "-"
            except (ValueError, TypeError):
                return "-"

        rows = [
            {
                "Batter": striker.get('name', '-'),
                "R":      str(striker.get("runs", "-")),
                "B":      str(striker.get("balls", "-")),
                "SR":     sr(striker.get("runs", 0), striker.get("balls", 1)),
            },
            {
                "Batter": non_striker.get('name', '-'),
                "R":      str(non_striker.get("runs", "-")),
                "B":      str(non_striker.get("balls", "-")),
                "SR":     sr(non_striker.get("runs", 0), non_striker.get("balls", 1)),
            },
        ]

        return _monospace_table(headers, rows, first_col_left=True)

    @staticmethod
    def _build_bowler_table(bowler: dict) -> str:
        """
        Build a monospace table for the current bowler.

        Layout:
            Bowler           O    W    R   Eco
            ───────────────────────────────────
            Bowler Name    3.3    1   22   6.28
        """
        headers = ["Bowler", "O", "W", "R", "Eco"]

        rows = [
            {
                "Bowler": bowler.get("name", "-"),
                "O":      str(bowler.get("overs", "-")),
                "W":      str(bowler.get("wickets", "-")),
                "R":      str(bowler.get("runs", "-")),
                "Eco":    str(bowler.get("economy", "-")),
            }
        ]

        return _monospace_table(headers, rows, first_col_left=True)


# ---------------------------------------------------------------------------
# Shared monospace table helper (mirrors stats.py style)
# ---------------------------------------------------------------------------

def _monospace_table(
    headers: list[str],
    rows: list[dict],
    first_col_left: bool = True
) -> str:
    """
    Render a list of dicts as a monospace Discord code-block table.

    Args:
        headers:        Ordered list of column keys/labels.
        rows:           List of dicts mapping header → cell value.
        first_col_left: If True, left-align the first column (names),
                        right-align all others.

    Returns:
        A Discord-ready ```code block``` string.
    """
    # Column widths: max of header length and any cell length
    col_widths = {}
    for h in headers:
        col_widths[h] = max(
            len(h),
            max((len(str(row.get(h, "-"))) for row in rows), default=0)
        )

    def fmt_cell(h: str, value: str, is_first: bool) -> str:
        w = col_widths[h]
        return f"{value:<{w}}" if (is_first and first_col_left) else f"{value:>{w}}"

    # Header row
    header_row = "  ".join(
        fmt_cell(h, h, i == 0) for i, h in enumerate(headers)
    )
    separator = "─" * len(header_row)

    data_rows = []
    for row in rows:
        line = "  ".join(
            fmt_cell(h, str(row.get(h, "-")), i == 0)
            for i, h in enumerate(headers)
        )
        data_rows.append(line)

    table = "```\n" + header_row + "\n" + "\n".join(data_rows) + "\n```"

    # Discord field value hard limit = 1024 chars
    if len(table) > 1024:
        table = table[:1020] + "```"

    return table


async def setup(bot: commands.Bot):
    await bot.add_cog(LiveScore(bot))