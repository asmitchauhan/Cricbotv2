"""
Rankings Cog - Handles ICC rankings command
"""

import discord
from discord import app_commands
from discord.ext import commands
from typing import Literal
import logging

from utils.helpers import (
    get_team_flag, create_error_embed, create_info_embed,
    format_rank, validate_format, get_format_emoji, Colors
)
from utils.api_client import CricketAPI

logger = logging.getLogger('Cricbot.Rankings')

class Rankings(commands.Cog):
    """Cog for handling ICC rankings"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.api = CricketAPI()
    
    @app_commands.command(name="rankings", description="View ICC rankings for batters, bowlers, all-rounders, or teams")
    @app_commands.describe(
        category="Select ranking category",
        format="Cricket format (Test, ODI, T20)"
    )
    async def rankings(
        self, 
        interaction: discord.Interaction, 
        category: Literal["Batters", "Bowlers", "All-Rounders", "Teams"],
        format: Literal["Test", "ODI", "T20"]
    ):
        """Display top 10 ICC rankings for selected category and format"""
        
        await interaction.response.defer(thinking=True)
        
        # Map display category to API category
        category_mapping = {
            "Batters": ("batsmen", "Batters"),
            "Bowlers": ("bowlers", "Bowlers"),
            "All-Rounders": ("allrounders", "All-Rounders"),
            "Teams": ("teams", "Teams")
        }
        
        api_category, display_name = category_mapping[category]
        
        # Validate format
        format_lower = format.lower()
        validated_format = validate_format(format_lower)
        
        if not validated_format:
            embed = create_error_embed(
                "Invalid Format",
                "Please select a valid format: **Test**, **ODI**, or **T20**"
            )
            await interaction.followup.send(embed=embed)
            return
        
        # Fetch rankings data
        data = await self.api.get_rankings(api_category, validated_format)
        
        if not data or 'rank' not in data:
            embed = create_error_embed(
                "Unable to Fetch Rankings",
                "Could not retrieve rankings data. Please try again later."
            )
            await interaction.followup.send(embed=embed)
            return
        
        # Create embed
        format_upper = format.upper()
        format_emoji = get_format_emoji(format_lower)
        
        # Different emoji for each category
        category_emoji = {
            "Batters": "🏏",
            "Bowlers": "⚾",
            "All-Rounders": "⭐",
            "Teams": "🏆"
        }
        
        embed = discord.Embed(
            title=f"{category_emoji.get(category, '🏏')} ICC {display_name} Rankings",
            description=f"**Format:** {format_emoji} {format_upper}\n**Top 10 {display_name}**",
            color=Colors.PRIMARY
        )
        
        # Add rankings
        rankings_list = []
        
        # Determine how many to show (max 10)
        num_ranks = min(len(data['rank']), 10)
        
        for i in range(num_ranks):
            player = data['rank'][i]
            rank = format_rank(str(player.get('rank', i + 1)))
            
            if api_category == "teams":
                name = player.get('name', 'Unknown')
                flag = get_team_flag(name, use_full=True)
                display_text = f"`{rank}` {flag} **{name}**"
            else:
                name = player.get('name', 'Unknown')
                country = player.get('country', '')
                flag = get_team_flag(country, use_full=True)
                display_text = f"`{rank}` {flag} **{name}**"
                
                # Add rating if available
                rating = player.get('rating', '')
                if rating:
                    display_text += f" • {rating}"
            
            rankings_list.append(display_text)
        
        # Add all rankings to a single field for cleaner look
        embed.add_field(
            name="",
            value="\n".join(rankings_list),
            inline=False
        )
        
        
        await interaction.followup.send(embed=embed)

async def setup(bot: commands.Bot):
    """Add cog to bot"""
    await bot.add_cog(Rankings(bot))