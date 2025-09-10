import os
from typing import Dict, List, Optional
import logging
from aixplain.factories import TeamAgentFactory, IndexFactory
from aixplain.modules.model.record import Record
import asyncio

logger = logging.getLogger(__name__)

class AIxplainManager:
    def __init__(self):
        api_key = os.getenv("AIXPLAIN_API_KEY")
        if api_key:
            os.environ["AIXPLAIN_API_KEY"] = api_key
        else:
            logger.warning("AIXPLAIN_API_KEY not found in environment")
        
        self.team_agent_id = os.getenv("TEAM_AGENT_ID")
        self.knowledge_index_id = os.getenv("KNOWLEDGE_INDEX_ID")
        
        if self.team_agent_id and self.knowledge_index_id:
            self._init_agent()
            self._init_index()
        else:
            logger.warning("AIxplain IDs not configured - running in offline mode")
            self.team_agent = None
            self.index = None
    
    def _init_agent(self):
        """Initialize the team agent"""
        try:
            self.team_agent = TeamAgentFactory.get(self.team_agent_id)
            logger.info(f"Connected to Team Agent: {self.team_agent_id}")
        except Exception as e:
            logger.error(f"Failed to connect to team agent: {e}")
            self.team_agent = None
    
    def _init_index(self):
        """Initialize the knowledge index"""
        try:
            self.index = IndexFactory.get(self.knowledge_index_id)
            logger.info(f"Connected to Knowledge Index: {self.knowledge_index_id}")
        except Exception as e:
            logger.error(f"Failed to connect to index: {e}")
            self.index = None
    
    async def query_agent(self, query: str, session_id: Optional[str] = None) -> Dict:
        """Query the team agent"""
        if not self.team_agent:
            return {
                "success": False,
                "error": "Team agent not configured",
                "output": "AIxplain agent is not available. Please configure TEAM_AGENT_ID."
            }
        
        try:
            params = {"query": query}
            if session_id:
                params["session_id"] = session_id
            
            # Run in thread pool to avoid blocking
            response = await asyncio.to_thread(
                self.team_agent.run, 
                **params
            )
            
            output = response.data.output if hasattr(response.data, 'output') else str(response.data)
            session_id = response.data.session_id if hasattr(response.data, 'session_id') else None
            intermediate_steps = response.data.intermediate_steps if hasattr(response.data, 'intermediate_steps') else []
            
            return {
                "success": True,
                "output": output or "No response from agent",
                "session_id": session_id,
                "intermediate_steps": intermediate_steps
            }
        except Exception as e:
            logger.error(f"Agent query failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "output": f"Failed to process query: {str(e)}"
            }
    
    async def add_to_index(self, document_id: str, content: str, metadata: Dict) -> bool:
        """Add document to AIxplain index"""
        if not self.index:
            logger.warning("Index not configured - skipping AIxplain indexing")
            return False
        
        try:
            record = Record(
                id=document_id,
                value=content,
                attributes=metadata
            )
            
            result = await asyncio.to_thread(
                self.index.upsert,
                [record]
            )
            
            logger.info(f"Added document {document_id} to AIxplain index")
            return True
        except Exception as e:
            logger.error(f"Failed to add to index: {e}")
            return False