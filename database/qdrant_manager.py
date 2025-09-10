from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, 
    VectorParams, 
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    SearchRequest
)
import os
from typing import List, Dict, Optional
import uuid
import logging
from database.embeddings import EmbeddingGenerator

logger = logging.getLogger(__name__)

class QdrantManager:
    def __init__(self):
        """Initialize Qdrant client and embedding generator"""
        self.client = QdrantClient(
            url=os.getenv('QDRANT_URL', 'localhost'),
            api_key=os.getenv('QDRANT_API_KEY', None),
            port=6333 if os.getenv('QDRANT_URL', 'localhost') == 'localhost' else None
        )
        self.collection_name = os.getenv('QDRANT_COLLECTION', 'policy_documents')
        self.embedder = EmbeddingGenerator()
        self._ensure_collection()
    
    def _ensure_collection(self):
        """Ensure the collection exists with proper configuration"""
        try:
            collections = self.client.get_collections().collections
            exists = any(c.name == self.collection_name for c in collections)
            
            if not exists:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.embedder.dimension,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {self.collection_name}")
            else:
                logger.info(f"Collection exists: {self.collection_name}")
                
        except Exception as e:
            logger.error(f"Error ensuring collection: {e}")
            # If Qdrant is not available, we'll handle gracefully
            logger.warning("Running without Qdrant - search will be limited")
    
    async def add_document(self, document: Dict) -> List[str]:
        """Add a document with its chunks to Qdrant"""
        try:
            points = []
            
            # Generate embeddings for all chunks
            chunks = document.get('chunks', [])
            if not chunks:
                logger.warning(f"No chunks in document {document.get('id')}")
                return []
            
            embeddings = self.embedder.generate_embeddings(chunks)
            
            # Create points for each chunk
            for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                point_id = str(uuid.uuid4())
                
                point = PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        'document_id': document['id'],
                        'filename': document['filename'],
                        'chunk_index': idx,
                        'content': chunk,
                        'metadata': document.get('metadata', {}),
                        'upload_date': document.get('upload_date', '')
                    }
                )
                points.append(point)
            
            # Upload to Qdrant
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            
            logger.info(f"Added {len(points)} chunks to Qdrant for document {document['filename']}")
            return [p.id for p in points]
            
        except Exception as e:
            logger.error(f"Error adding document to Qdrant: {e}")
            return []
    
    async def search(self, query: str, limit: int = 5, filter_dict: Optional[Dict] = None) -> List[Dict]:
        """Search for relevant documents using vector similarity"""
        try:
            # Generate query embedding
            query_embedding = self.embedder.generate_embedding(query)
            
            # Perform search
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=limit,
                with_payload=True
            )
            
            # Format results
            formatted_results = []
            for result in results:
                formatted_results.append({
                    'score': result.score,
                    'document_id': result.payload.get('document_id'),
                    'filename': result.payload.get('filename'),
                    'content': result.payload.get('content'),
                    'chunk_index': result.payload.get('chunk_index'),
                    'metadata': result.payload.get('metadata', {})
                })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error searching in Qdrant: {e}")
            return []
    
    async def delete_document(self, document_id: str) -> bool:
        """Delete all chunks of a document from Qdrant"""
        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=document_id)
                        )
                    ]
                )
            )
            logger.info(f"Deleted document {document_id} from Qdrant")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting document from Qdrant: {e}")
            return False
    
    def get_collection_info(self) -> Dict:
        """Get information about the collection"""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                'vectors_count': info.vectors_count,
                'points_count': info.points_count,
                'status': info.status
            }
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            return {}