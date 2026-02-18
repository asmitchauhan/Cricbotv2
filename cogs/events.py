"""
Events Cog - Handles bot events and presence updates
"""

import discord
from discord.ext import commands, tasks
import logging

logger = logging.getLogger('Cricbot.Events')

class Events(commands.Cog):
    """Cog for handling bot events"""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.status_messages = [
            "Cricket in {guilds} servers"
        ]
        self.current_status = 0
    
    async def cog_load(self):
        """Start status rotation when cog loads"""
        self.rotate_status.start()
    
    async def cog_unload(self):
        """Stop status rotation when cog unloads"""
        self.rotate_status.cancel()
    
    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild):
        """Called when bot joins a new guild"""
        logger.info(f"Joined new guild: {guild.name} (ID: {guild.id}) - Total guilds: {len(self.bot.guilds)}")
        
        # Try to send welcome message
        await self._send_welcome_message(guild)
        
        # Update presence
        await self._update_presence()
    
    @commands.Cog.listener()
    async def on_guild_remove(self, guild: discord.Guild):
        """Called when bot leaves a guild"""
        logger.info(f"Left guild: {guild.name} (ID: {guild.id}) - Total guilds: {len(self.bot.guilds)}")
        
        # Update presence
        await self._update_presence()
    
    @commands.Cog.listener()
    async def on_app_command_completion(
        self, 
        interaction: discord.Interaction, 
        command: discord.app_commands.Command
    ):
        """Log command usage"""
        logger.info(
            f"Command '{command.name}' used by {interaction.user} "
            f"in {interaction.guild.name if interaction.guild else 'DM'}"
        )
    
    @commands.Cog.listener()
    async def on_app_command_error(
        self, 
        interaction: discord.Interaction, 
        error: discord.app_commands.AppCommandError
    ):
        """Handle command errors"""
        logger.error(f"Command error: {error}")
        
        if isinstance(error, discord.app_commands.CommandOnCooldown):
            embed = discord.Embed(
                title="⏱️ Cooldown",
                description=f"Please wait {error.retry_after:.1f}s before using this command again.",
                color=discord.Color.orange()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        elif isinstance(error, discord.app_commands.MissingPermissions):
            embed = discord.Embed(
                title="🔒 Missing Permissions",
                description="You don't have permission to use this command.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        else:
            embed = discord.Embed(
                title="❌ Error",
                description="An error occurred while executing this command. Please try again later.",
                color=discord.Color.red()
            )
            
            if not interaction.response.is_done():
                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                await interaction.followup.send(embed=embed, ephemeral=True)
    
    @tasks.loop(minutes=5)
    async def rotate_status(self):
        """Rotate bot status every 5 minutes"""
        await self._update_presence()
        self.current_status = (self.current_status + 1) % len(self.status_messages)
    
    @rotate_status.before_loop
    async def before_rotate_status(self):
        """Wait until bot is ready before starting status rotation"""
        await self.bot.wait_until_ready()
    
    async def _update_presence(self):
        """Update bot presence with current status"""
        status_message = self.status_messages[self.current_status]
        
        # Replace {guilds} placeholder with actual count
        status_message = status_message.replace("{guilds}", str(len(self.bot.guilds)))
        
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name=status_message
        )
        
        await self.bot.change_presence(
            status=discord.Status.online,
            activity=activity
        )
    
    async def _send_welcome_message(self, guild: discord.Guild):
        """Send welcome message to new guild"""
        
        # Find a suitable channel to send welcome message
        system_channel = guild.system_channel
        
        # If no system channel, try to find the first text channel bot can send to
        if not system_channel:
            for channel in guild.text_channels:
                if channel.permissions_for(guild.me).send_messages:
                    system_channel = channel
                    break
        
        if not system_channel:
            return
        
        embed = discord.Embed(
            title="🏏 Thanks for adding Cricbot!",
            description=(
                "Your cricket companion is now ready to serve live scores and rankings!\n\n"
                "Get started with these commands:"
            ),
            color=0x2ecc71
        )
        
        embed.add_field(
            name="📊 Quick Start",
            value=(
                "`/live_score <match>` - Get live scores\n"
                "`/rankings <category> <format>` - View ICC rankings\n"
                "`/help` - See all commands"
            ),
            inline=False
        )
        
        
        try:
            await system_channel.send(embed=embed)
        except discord.Forbidden:
            logger.warning(f"Could not send welcome message in {guild.name} - Missing permissions")
        except Exception as e:
            logger.error(f"Error sending welcome message: {e}")

async def setup(bot: commands.Bot):
    """Add cog to bot"""
    await bot.add_cog(Events(bot))