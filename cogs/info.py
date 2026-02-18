"""
Info Cog - Handles informational commands (help, invite, vote)
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging

from utils.helpers import create_info_embed, Colors

logger = logging.getLogger('Cricbot.Info')

class Info(commands.Cog):
    """Cog for informational commands"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
    
    @app_commands.command(name="help", description="Display all available commands")
    async def help(self, interaction: discord.Interaction):
        """Display help information"""
        
        embed = discord.Embed(
            title="🏏 Cricbot Commands",
            description="Stay updated with live cricket scores and rankings!",
            color=Colors.INFO
        )
        
        embed.add_field(
            name="📊 Live Scores",
            value="`/live_score <match>` - Get live scorecard",
            inline=False
        )
        
        embed.add_field(
            name="📈 Player Statistics",
            value="`/stats <player_name>` - View detailed player stats",
            inline=False
        )
        
        embed.add_field(
            name="🏆 ICC Rankings",
            value="`/rankings <category> <format>` - View ICC rankings",
            inline=False
        )
        
        embed.add_field(
            name="🔗 Links",
            value="[Invite Bot](https://discord.com/api/oauth2/authorize?client_id=1469018608045658397&permissions=274877975552&scope=bot%20applications.commands)",
            inline=False
        )
        
        
        await interaction.response.send_message(embed=embed)

async def setup(bot: commands.Bot):
    """Add cog to bot"""
    await bot.add_cog(Info(bot))