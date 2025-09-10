# bot/policy_commands.py
import discord
from discord.ext import commands
from discord.commands import slash_command, Option
import logging
import asyncio

logger = logging.getLogger(__name__)

class PolicyQueryCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.sessions = {}
    
    @slash_command(name="ask", description="Ask about policies and regulations")
    async def ask_policy(
        self,
        ctx: discord.ApplicationContext,
        question: Option(str, "Your question about policies", required=True),
        new_session: Option(bool, "Start a new conversation", required=False, default=False)
    ):
        """Query the AIxplain agent"""
        # Defer immediately to avoid timeout
        await ctx.defer(ephemeral=False)
        
        if not self.bot.aixplain or not self.bot.aixplain.team_agent:
            # Fallback to local search
            try:
                from ingestion.document_processor import DocumentProcessor
                processor = DocumentProcessor(self.bot.settings, self.bot.qdrant)
                results = await processor.search_documents(question)
                
                if results:
                    embed = discord.Embed(
                        title="📋 Local Search Results",
                        description=f"Found {len(results)} matching documents",
                        color=discord.Color.blue()
                    )
                    for r in results[:3]:
                        embed.add_field(
                            name=r['document'],
                            value=r['matches'][0][:200] if r['matches'] else "No preview",
                            inline=False
                        )
                    await ctx.followup.send(embed=embed)
                else:
                    await ctx.followup.send("No results found in local documents.")
            except Exception as e:
                await ctx.followup.send(f"Error: {str(e)}")
            return
        
        user_id = str(ctx.author.id)
        session_id = None if new_session else self.sessions.get(user_id)
        
        try:
            # Show typing indicator while processing
            result = await self.bot.aixplain.query_agent(question, session_id)
            
            if result["success"]:
                if result.get("session_id"):
                    self.sessions[user_id] = result["session_id"]
                
                # Split long responses
                output = result["output"]
                if len(output) > 4000:
                    # Split into multiple messages
                    chunks = [output[i:i+3900] for i in range(0, len(output), 3900)]
                    for i, chunk in enumerate(chunks):
                        embed = discord.Embed(
                            title=f"📋 Policy Assistant Response (Part {i+1}/{len(chunks)})",
                            description=chunk,
                            color=discord.Color.blue()
                        )
                        if i == 0:
                            await ctx.followup.send(embed=embed)
                        else:
                            await ctx.send(embed=embed)
                else:
                    embed = discord.Embed(
                        title="📋 Policy Assistant Response",
                        description=output,
                        color=discord.Color.blue()
                    )
                    embed.set_footer(text="Powered by AIxplain Multi-Agent RAG")
                    await ctx.followup.send(embed=embed)
            else:
                await ctx.followup.send(
                    f"❌ Failed: {result.get('error', 'Unknown error')}"
                )
                
        except asyncio.TimeoutError:
            await ctx.followup.send("⏱️ Request timed out. Please try again.")
        except Exception as e:
            logger.error(f"Query error: {e}")
            await ctx.followup.send(f"❌ Error: {str(e)}")
    
    @slash_command(name="check_policy", description="Check policy status via Federal Register")
    async def check_policy_status(
        self,
        ctx: discord.ApplicationContext,
        document_number: Option(str, "Document number (e.g., 2025-17124)", required=True)
    ):
        """Check if a policy exists and get its status"""
        await ctx.defer()
        
        if not self.bot.aixplain or not self.bot.aixplain.team_agent:
            await ctx.followup.send(
                "⚠️ AIxplain agent not configured.",
                ephemeral=True
            )
            return
        
        query = f"Use Policy Navigator Agent to fetch document {document_number} and summarize its status"
        
        try:
            result = await self.bot.aixplain.query_agent(query)
            
            if result["success"]:
                embed = discord.Embed(
                    title=f"📜 Policy Status: {document_number}",
                    description=result["output"][:4000],
                    color=discord.Color.green()
                )
                await ctx.followup.send(embed=embed)
            else:
                await ctx.followup.send(
                    f"❌ Could not retrieve policy status: {result.get('error', 'Unknown error')}"
                )
                
        except Exception as e:
            logger.error(f"Policy check error: {e}")
            await ctx.followup.send(f"❌ Error: {str(e)}")

def setup(bot):
    bot.add_cog(PolicyQueryCommands(bot))