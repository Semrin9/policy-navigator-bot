import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

class Settings:
    def __init__(self):
        # Discord settings
        self.discord_token = os.getenv('DISCORD_BOT_TOKEN')
        
        self.debug_guild_ids = [1412421051392065732]
        
        if not self.discord_token:
            raise ValueError("DISCORD_BOT_TOKEN not found in environment variables")
        
        # File settings
        self.max_file_size = 10 * 1024 * 1024  # 10MB in bytes
        self.allowed_extensions = ['.pdf', '.docx', '.txt']
        
        # Paths
        self.base_path = Path(__file__).parent.parent
        self.upload_path = self.base_path / 'data' / 'uploads'
        self.processed_path = self.base_path / 'data' / 'processed'
        self.cache_path = self.base_path / 'data' / 'cache'
        
        # Ensure directories exist
        self.upload_path.mkdir(parents=True, exist_ok=True)
        self.processed_path.mkdir(parents=True, exist_ok=True)
        self.cache_path.mkdir(parents=True, exist_ok=True)
        
        # Processing settings
        self.chunk_size = 1000
        self.chunk_overlap = 200