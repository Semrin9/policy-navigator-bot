# tools/federal_register.py
import aiohttp
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class FederalRegisterAPI:
    BASE_URL = "https://www.federalregister.gov/api/v1"
    
    async def get_document(self, document_number: str) -> Optional[Dict]:
        """Get document by number"""
        url = f"{self.BASE_URL}/documents/{document_number}.json"
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        logger.error(f"Federal Register API error: {response.status}")
                        return None
            except Exception as e:
                logger.error(f"Error fetching document: {e}")
                return None
    
    async def search_documents(self, query: str, page: int = 1) -> Optional[Dict]:
        """Search Federal Register"""
        url = f"{self.BASE_URL}/documents/search"
        params = {
            "q": query,
            "page": page,
            "per_page": 10
        }
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        return await response.json()
                    return None
            except Exception as e:
                logger.error(f"Search error: {e}")
                return None