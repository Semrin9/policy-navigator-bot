import discord
from discord.ext import commands
from discord.commands import slash_command, Option
from typing import Optional
import io
from pathlib import Path
from ingestion.document_processor import DocumentProcessor
import logging

logger = logging.getLogger(__name__)

class PolicyCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        from ingestion.document_processor import DocumentProcessor
        self.processor = DocumentProcessor(
            bot.settings, 
            bot.qdrant,
            getattr(bot, 'aixplain', None)
        )
    
    @slash_command(name="ping", description="Test if bot is responsive")
    async def ping(self, ctx: discord.ApplicationContext):
        """Test command"""
        # Include Qdrant status
        status_msg = "🏓 Pong! Bot is working!"
        if self.bot.qdrant:
            try:
                info = self.bot.qdrant.get_collection_info()
                status_msg += f"\n📊 Vector DB: {info.get('points_count', 0)} chunks indexed"
            except:
                status_msg += "\n⚠️ Vector DB: Offline"
        else:
            status_msg += "\n⚠️ Vector DB: Not configured"
        
        await ctx.respond(status_msg)

    @slash_command(name="upload", description="Upload a policy document (PDF, DOCX, or TXT)")
    async def upload_document(
        self, 
        ctx: discord.ApplicationContext,
        document: Option(discord.Attachment, "The document to upload", required=True),
        description: Option(str, "Optional description of the document", required=False, default=None)
    ):
        """Upload and process a policy document"""
        await ctx.defer()
        
        # Check file extension
        file_extension = Path(document.filename).suffix.lower()
        if file_extension not in self.bot.settings.allowed_extensions:
            await ctx.followup.send(
                f"❌ Unsupported file type. Please upload: {', '.join(self.bot.settings.allowed_extensions)}", 
                ephemeral=True
            )
            return
        
        # Check file size
        if document.size > self.bot.settings.max_file_size:
            await ctx.followup.send(
                f"❌ File too large. Maximum size is 10MB.", 
                ephemeral=True
            )
            return
            
        try:
            # Download file
            file_bytes = await document.read()
            
            # Process document
            result = await self.processor.process_document(
                file_bytes=file_bytes,
                filename=document.filename,
                metadata={
                    'uploaded_by': str(ctx.author.id),
                    'username': ctx.author.name,
                    'description': description,
                    'server': str(ctx.guild.id) if ctx.guild else 'DM'
                }
            )
            
            # Create success embed
            embed = discord.Embed(
                title="✅ Document Uploaded Successfully",
                color=discord.Color.green()
            )
            embed.add_field(name="Filename", value=document.filename, inline=False)
            embed.add_field(name="Document ID", value=f"`{result['id']}`", inline=True)
            embed.add_field(name="Chunks Created", value=result['num_chunks'], inline=True)
            
            # Add Qdrant status if available
            if 'qdrant_points' in result:
                embed.add_field(name="Vectors Indexed", value=result['qdrant_points'], inline=True)
            
            if description:
                embed.add_field(name="Description", value=description, inline=False)
            embed.set_footer(text=f"Uploaded by {ctx.author.name}")
            
            await ctx.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Upload error: {e}")
            await ctx.followup.send(
                f"❌ Failed to process document: {str(e)}", 
                ephemeral=True
            )
    
    @slash_command(name="search", description="Search through uploaded policy documents")
    async def search_documents(
        self, 
        ctx: discord.ApplicationContext,
        query: Option(str, "What to search for", required=True)
    ):
        """Search for information in uploaded documents"""
        await ctx.defer()
        
        try:
            results = await self.processor.search_documents(query)
            
            if not results:
                await ctx.followup.send(
                    f"No results found for: **{query}**\n"
                    f"Try uploading more documents or using different keywords."
                )
                return
            
            # Create results embed
            embed = discord.Embed(
                title=f"🔍 Search Results for: {query}",
                description="Using semantic vector search" if self.bot.qdrant else "Using keyword search",
                color=discord.Color.blue()
            )
            
            for i, result in enumerate(results, 1):
                # Format matches
                matches_text = "\n".join([f"• {match}" for match in result['matches'][:2]])
                
                # Add relevance indicator
                score = result['score']
                relevance = "🟢" if score > 80 else "🟡" if score > 50 else "🔴"
                
                embed.add_field(
                    name=f"{i}. {relevance} {result['document']} ({score}% match)",
                    value=matches_text[:1024],  # Discord field limit
                    inline=False
                )
            
            embed.set_footer(text=f"Found {len(results)} matching document(s)")
            await ctx.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            await ctx.followup.send(
                f"❌ Search failed: {str(e)}", 
                ephemeral=True
            )
    
    @slash_command(name="list", description="List all uploaded policy documents")
    async def list_documents(self, ctx: discord.ApplicationContext):
        """List all processed documents"""
        await ctx.defer()
        
        try:
            documents = self.processor.get_all_documents()
            
            if not documents:
                await ctx.followup.send(
                    "📂 No documents uploaded yet. Use `/upload` to add policy documents."
                )
                return
            
            # Create list embed
            embed = discord.Embed(
                title="📚 Policy Document Library",
                description=f"Total documents: {len(documents)}",
                color=discord.Color.green()
            )
            
            for doc in documents[:10]:  # Show max 10 documents
                embed.add_field(
                    name=doc['filename'],
                    value=f"ID: `{doc['id']}`\nChunks: {doc['num_chunks']}\nUploaded: {doc['upload_date'][:10]}",
                    inline=True
                )
            
            if len(documents) > 10:
                embed.set_footer(text=f"Showing 10 of {len(documents)} documents")
            
            await ctx.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"List error: {e}")
            await ctx.followup.send(
                f"❌ Failed to list documents: {str(e)}", 
                ephemeral=True
            )

def setup(bot):
    bot.add_cog(PolicyCommands(bot))