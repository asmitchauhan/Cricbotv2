"""
Points Table Cog - Handles /table command for T20 World Cup 2026
"""

import discord
from discord import app_commands
from discord.ext import commands
import aiohttp
from bs4 import BeautifulSoup
import logging
from typing import Optional, Literal

from utils.helpers import (
    get_team_flag, create_error_embed, create_info_embed, Colors
)

logger = logging.getLogger('Cricbot.PointsTable')

class PointsTable(commands.Cog):
    """Cog for handling T20 World Cup 2026 points table"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.base_url = "https://www.cricbuzz.com"
        # T20 World Cup 2026 points table URL
        self.points_table_url = "https://www.cricbuzz.com/cricket-series/11253/icc-mens-t20-world-cup-2026/points-table"
    
    async def scrape_points_table(self):
        """
        Scrape the T20 World Cup 2026 points table from Cricbuzz
        
        Returns:
            Dictionary containing groups and their teams data, or None if error
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(self.points_table_url, headers=headers, timeout=15) as response:
                    if response.status != 200:
                        logger.error(f"Failed to fetch points table: HTTP {response.status}")
                        return None
                    
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Find all points table groups
                    groups_data = {}
                    
                    # The table structure uses: div with class containing specific group headers
                    # and table rows with team data
                    
                    # Find all group headers
                    group_headers = soup.find_all('div', class_='bg-cbGrpHdrBkg')
                    
                    for header_div in group_headers:
                        # Get group name from the grid layout
                        grid = header_div.find('div', class_='grid')
                        if not grid:
                            continue
                        
                        # The group name is in the second div element
                        divs = grid.find_all('div')
                        if len(divs) < 2:
                            continue
                        
                        group_name = divs[1].get_text(strip=True)
                        
                        # Skip if not a valid group
                        if not group_name or group_name in ['P', 'W', 'L', 'NR', 'Pts', 'NRR']:
                            continue
                        
                        teams = []
                        
                        # Find all team rows after this header
                        # They're in sibling divs with class containing 'bg-white'
                        current = header_div.find_next_sibling()
                        
                        while current and 'bg-white' in current.get('class', []):
                            # Find the grid within this div
                            team_grid = current.find('div', class_='grid')
                            if team_grid:
                                cells = team_grid.find_all('div', recursive=False)
                                
                                if len(cells) >= 8:
                                    # Extract team name from the link
                                    team_link = cells[1].find('a')
                                    if team_link:
                                        team_name_div = team_link.find('div', class_='text-xs')
                                        if team_name_div:
                                            team_name = team_name_div.get_text(strip=True)
                                            
                                            # Skip header rows
                                            if team_name and team_name not in ['Team', 'Teams']:
                                                try:
                                                    team_data = {
                                                        'name': team_name,
                                                        'matches': cells[2].get_text(strip=True),
                                                        'won': cells[3].get_text(strip=True),
                                                        'lost': cells[4].get_text(strip=True),
                                                        'nr': cells[5].get_text(strip=True),
                                                        'points': cells[6].get_text(strip=True),
                                                        'nrr': cells[7].get_text(strip=True)
                                                    }
                                                    teams.append(team_data)
                                                except (IndexError, ValueError) as e:
                                                    logger.warning(f"Error parsing team row: {e}")
                                                    continue
                            
                            # Move to next sibling
                            current = current.find_next_sibling()
                            # Stop if we hit another header or non-white background
                            if current and ('bg-cbGrpHdrBkg' in current.get('class', []) or 
                                          'bg-white' not in current.get('class', [])):
                                break
                        
                        if teams:
                            groups_data[group_name] = teams
                    
                    return groups_data if groups_data else None
                    
        except aiohttp.ClientError as e:
            logger.error(f"Network error while fetching points table: {e}")
            return None
        except Exception as e:
            logger.error(f"Error scraping points table: {e}", exc_info=True)
            return None
    
    @app_commands.command(name="table", description="View T20 World Cup 2026 points table")
    @app_commands.describe(group="Select a specific group (optional)")
    async def table(
        self, 
        interaction: discord.Interaction,
        group: Optional[Literal["All", "Group A", "Group B", "Group C", "Group D", "Super 8"]] = "All"
    ):
        """Display T20 World Cup 2026 points table"""
        
        await interaction.response.defer(thinking=True)
        
        # Scrape points table
        groups_data = await self.scrape_points_table()
        
        if not groups_data:
            embed = create_error_embed(
                "Unable to Fetch Points Table",
                "Could not retrieve the T20 World Cup 2026 points table from Cricbuzz.\n\n"
                "**Possible reasons:**\n"
                "• The tournament hasn't started yet\n"
                "• The URL needs to be updated\n"
                "• Cricbuzz is temporarily unavailable\n\n"
                "Please try again later or contact the bot administrator."
            )
            embed.add_field(
                name="📌 Note",
                value="The tournament is scheduled for **India and Sri Lanka, 2026**",
                inline=False
            )
            await interaction.followup.send(embed=embed)
            return
        
        # Filter by group if specified
        if group != "All":
            groups_data = {k: v for k, v in groups_data.items() if group.lower() in k.lower()}
        
        if not groups_data:
            embed = create_error_embed(
                "Group Not Found",
                f"Could not find data for **{group}**. Please try a different group or select 'All'."
            )
            await interaction.followup.send(embed=embed)
            return
        
        # Create embeds for each group
        embeds = []
        
        for group_name, teams in groups_data.items():
            embed = discord.Embed(
                title=f"🏆 T20 World Cup 2026 - {group_name}",
                description="",
                color=Colors.PRIMARY
            )
            
            # Build table in a single field using code block for monospace font
            if teams:
                # Header
                table_text = "```\n"
                table_text += "Team           M  W  L   NRR     Pts\n"
                table_text += "─────────────────────────────────────\n"
                
                # Add each team
                for team in teams:
                    flag = get_team_flag(team['name'], use_full=True)
                    team_name = team['name']
                    
                    # Format with fixed width columns
                    table_text += f"{team_name:<14}{team['matches']:>2} {team['won']:>2} {team['lost']:>2} {team['nrr']:>7} {team['points']:>4}\n"
                
                table_text += "```"
                
                embed.add_field(
                    name="",
                    value=table_text,
                    inline=False
                )
            else:
                embed.add_field(
                    name="",
                    value="No teams found",
                    inline=False
                )
            
            embeds.append(embed)
        
        # Send all embeds
        if embeds:
            # Discord allows max 10 embeds per message
            await interaction.followup.send(embeds=embeds[:10])
        else:
            embed = create_error_embed(
                "No Data Available",
                "Points table data could not be parsed correctly. The table structure may have changed."
            )
            await interaction.followup.send(embed=embed)

async def setup(bot: commands.Bot):
    """Add cog to bot"""
    await bot.add_cog(PointsTable(bot))