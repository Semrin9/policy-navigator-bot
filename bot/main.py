# main.py
import discord
from discord.ext import commands
import logging
from config.settings import Settings
from database.qdrant_manager import QdrantManager
from bot.aixplain_integration import AIxplainManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PolicyBot(discord.Bot):
    def __init__(self):
        self.settings = Settings()
        
        super().__init__(
            intents=discord.Intents.default(),
            debug_guilds=getattr(self.settings, 'debug_guild_ids', None)
        )
        
        # Initialize Qdrant
        try:
            self.qdrant = QdrantManager()
            logger.info("Qdrant manager initialized")
        except Exception as e:
            logger.warning(f"Qdrant initialization failed: {e}")
            self.qdrant = None
        
        # Initialize AIxplain
        try:
            self.aixplain = AIxplainManager()
            logger.info("AIxplain manager initialized")
        except Exception as e:
            logger.warning(f"AIxplain initialization failed: {e}")
            self.aixplain = None
        
        # Load cogs
        self.load_extensions()
    
    def load_extensions(self):
        """Load all cogs"""
        cogs = [
            'bot.commands',
            'bot.policy_commands'  # Add new commands
        ]
        
        for cog in cogs:
            try:
                self.load_extension(cog)
                logger.info(f'{cog} loaded successfully')
            except Exception as e:
                logger.error(f'Failed to load {cog}: {e}')
    
    async def on_ready(self):
        logger.info(f'{self.user} is now online!')
        logger.info(f'Bot is in {len(self.guilds)} guilds')
        
        # Status checks
        if self.qdrant:
            try:
                info = self.qdrant.get_collection_info()
                logger.info(f"Qdrant: {info.get('points_count', 0)} points")
            except:
                logger.warning("Qdrant offline")
        
        if self.aixplain:
            logger.info("AIxplain agents connected")
    
    def run_bot(self):
        self.run(self.settings.discord_token)