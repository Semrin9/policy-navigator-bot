import discord
import os
from dotenv import load_dotenv
import logging

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

GUILD_ID = 1412421051392065732

bot = discord.Bot(
    intents=discord.Intents.default(),
    debug_guilds=[GUILD_ID]  # This makes commands sync instantly to this guild
)

@bot.event
async def on_ready():
    logger.info(f'{bot.user} is online!')
    logger.info(f'Commands should be available in guild {GUILD_ID}')

@bot.slash_command(name="ping", description="Test command")
async def ping(ctx):
    await ctx.respond("🏓 Pong! Bot is working!")

@bot.slash_command(name="hello", description="Say hello")
async def hello(ctx):
    await ctx.respond(f"Hello {ctx.author.mention}!")

@bot.slash_command(name="test_upload", description="Test upload placeholder")
async def test_upload(ctx, file: discord.Attachment):
    await ctx.respond(f"Received file: {file.filename} ({file.size} bytes)")

bot.run(os.getenv('DISCORD_TOKEN'))