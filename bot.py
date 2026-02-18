"""
Cricbot - Your LIVE Cricket Score Companion
Main bot file with improved structure and organization
"""

import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
import asyncio
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('cricbot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('Cricbot')

# Load environment variables
load_dotenv()

class CricBot(commands.Bot):
    """Custom bot class with enhanced initialization"""
    
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        super().__init__(
            command_prefix='/',
            intents=intents,
            help_command=None,
            case_insensitive=True
        )
        
        self.initial_extensions = [
            'cogs.live_score',
            'cogs.rankings',
            'cogs.info',
            'cogs.events',
            'cogs.stats',
            'cogs.points_table'
        ]
        
    async def setup_hook(self):
        """Load all cogs and sync commands"""
        logger.info("Loading extensions...")
        for ext in self.initial_extensions:
            try:
                await self.load_extension(ext)
                logger.info(f"✓ Loaded {ext}")
            except Exception as e:
                logger.error(f"✗ Failed to load {ext}: {e}")
        
        # Sync commands
        try:
            synced = await self.tree.sync()
            logger.info(f"✓ Synced {len(synced)} command(s)")
        except Exception as e:
            logger.error(f"✗ Failed to sync commands: {e}")
    
    async def on_ready(self):
        """Called when bot is ready"""
        logger.info(f"Logged in as {self.user.name} (ID: {self.user.id})")
        logger.info(f"Connected to {len(self.guilds)} guild(s)")
        logger.info("Bot is ready!")

async def main():
    """Main bot entry point"""
    bot = CricBot()
    
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        logger.error("DISCORD_TOKEN not found in environment variables!")
        return
    
    async with bot:
        await bot.start(token)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")