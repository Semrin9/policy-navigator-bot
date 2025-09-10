# ingestion/document_processor.py

import os
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import PyPDF2
from docx import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
import logging

logger = logging.getLogger(__name__)

class DocumentProcessor:
    def __init__(self, settings, qdrant_manager=None, aixplain_manager=None):
        self.settings = settings
        self.qdrant = qdrant_manager  # Will be passed from bot
        self.aixplain = aixplain_manager  # AIxplain manager for index integration
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
    async def process_document(self, file_bytes: bytes, filename: str, 
                              metadata: Dict = None) -> Dict:
        """Process an uploaded document and add to both Qdrant and AIxplain"""
        try:
            # Generate document ID
            doc_id = self._generate_doc_id(file_bytes)
            
            # Save original file
            file_path = self.settings.upload_path / f"{doc_id}_{filename}"
            with open(file_path, 'wb') as f:
                f.write(file_bytes)
            
            # Extract text based on file type
            file_extension = Path(filename).suffix.lower()
            
            if file_extension == '.pdf':
                text = self._extract_pdf_text(file_path)
            elif file_extension == '.docx':
                text = self._extract_docx_text(file_path)
            elif file_extension == '.txt':
                text = file_bytes.decode('utf-8', errors='ignore')
            else:
                raise ValueError(f"Unsupported file type: {file_extension}")
            
            # Split text into chunks
            chunks = self.text_splitter.split_text(text)
            
            # Create document record
            document = {
                'id': doc_id,
                'filename': filename,
                'upload_date': datetime.now().isoformat(),
                'metadata': metadata or {},
                'num_chunks': len(chunks),
                'chunks': chunks,
                'full_text': text[:1000] + "..." if len(text) > 1000 else text
            }
            
            # Save processed document locally
            self._save_processed_document(document)
            
            # Add to Qdrant if available
            if self.qdrant:
                point_ids = await self.qdrant.add_document(document)
                document['qdrant_points'] = len(point_ids)
                logger.info(f"Added {len(point_ids)} points to Qdrant")
            
            # Add to AIxplain index if available
            if self.aixplain:
                # Format content for AIxplain index with metadata
                formatted_content = f"""
Title: {filename}
Document ID: {doc_id}
Upload Date: {document['upload_date']}
Uploaded By: {metadata.get('username', 'Unknown') if metadata else 'Unknown'}
Description: {metadata.get('description', 'No description provided') if metadata else 'No description'}

Full Document Text:
{text}
"""
                
                # Prepare metadata for AIxplain
                aixplain_metadata = {
                    'filename': filename,
                    'document_id': doc_id,
                    'upload_date': document['upload_date'],
                    'file_extension': file_extension,
                    'num_chunks': len(chunks),
                    'uploaded_by': metadata.get('username', 'Unknown') if metadata else 'Unknown',
                    'server': metadata.get('server', 'Unknown') if metadata else 'Unknown',
                    'description': metadata.get('description', '') if metadata else ''
                }
                
                # Add to AIxplain index
                success = await self.aixplain.add_to_index(
                    document_id=doc_id,
                    content=formatted_content,
                    metadata=aixplain_metadata
                )
                
                if success:
                    document['aixplain_indexed'] = True
                    logger.info(f"Document {filename} indexed in AIxplain")
                else:
                    document['aixplain_indexed'] = False
                    logger.warning(f"Failed to index document {filename} in AIxplain")
            
            logger.info(f"Processed document {filename}: {len(chunks)} chunks created")
            return document
            
        except Exception as e:
            logger.error(f"Error processing document {filename}: {e}")
            raise
    
    async def search_documents(self, query: str) -> List[Dict]:
        """Search using Qdrant vector search with AIxplain fallback"""
        results = []
        
        # Try Qdrant search first
        if self.qdrant:
            try:
                vector_results = await self.qdrant.search(query, limit=5)
                
                # Group results by document
                doc_results = {}
                for result in vector_results:
                    doc_id = result['document_id']
                    if doc_id not in doc_results:
                        doc_results[doc_id] = {
                            'document': result['filename'],
                            'doc_id': doc_id,
                            'matches': [],
                            'best_score': result['score']
                        }
                    doc_results[doc_id]['matches'].append({
                        'content': result['content'][:200] + "...",
                        'score': result['score']
                    })
                
                # Convert to list
                results = list(doc_results.values())
                
                # Sort by best score
                results.sort(key=lambda x: x['best_score'], reverse=True)
                
                # Limit matches per document
                for result in results:
                    result['matches'] = [m['content'] for m in result['matches'][:3]]
                    result['score'] = int(result['best_score'] * 100)  # Convert to percentage
                
            except Exception as e:
                logger.error(f"Qdrant search failed: {e}")
                # Fall back to keyword search
                results = await self._keyword_search(query)
        
        # If no Qdrant results and AIxplain is available, try AIxplain search
        if not results and self.aixplain:
            try:
                logger.info("Falling back to AIxplain search")
                # Query the AIxplain index through the agent
                agent_response = await self.aixplain.query_agent(
                    f"Search the Team Knowledge Repository for: {query}"
                )
                
                if agent_response.get("success") and agent_response.get("output"):
                    # Parse the agent response to create search results
                    results.append({
                        'document': 'AIxplain Knowledge Repository',
                        'doc_id': 'aixplain-search',
                        'matches': [agent_response["output"][:500] + "..."],
                        'score': 100  # Default high score for AIxplain results
                    })
            except Exception as e:
                logger.error(f"AIxplain search failed: {e}")
        
        # Final fallback to keyword search if still no results
        if not results:
            results = await self._keyword_search(query)
        
        return results[:5]  # Return top 5 results
    
    async def _keyword_search(self, query: str) -> List[Dict]:
        """Fallback keyword search in local processed documents"""
        results = []
        query_lower = query.lower()
        
        for json_file in self.settings.processed_path.glob("*.json"):
            with open(json_file, 'r') as f:
                doc = json.load(f)
            
            score = 0
            matching_chunks = []
            
            for chunk in doc['chunks']:
                chunk_lower = chunk.lower()
                if query_lower in chunk_lower:
                    score += chunk_lower.count(query_lower)
                    matching_chunks.append(chunk[:200] + "...")
            
            if score > 0:
                results.append({
                    'document': doc['filename'],
                    'score': min(100, score * 10),  # Cap at 100%
                    'matches': matching_chunks[:3],
                    'doc_id': doc['id']
                })
        
        results.sort(key=lambda x: x['score'], reverse=True)
        return results
    
    def _extract_pdf_text(self, file_path: Path) -> str:
        """Extract text from PDF file"""
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text() + "\n"
        except Exception as e:
            logger.error(f"Error extracting PDF text: {e}")
            raise
        return text
    
    def _extract_docx_text(self, file_path: Path) -> str:
        """Extract text from DOCX file"""
        try:
            doc = Document(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        except Exception as e:
            logger.error(f"Error extracting DOCX text: {e}")
            raise
        return text
    
    def _generate_doc_id(self, file_bytes: bytes) -> str:
        """Generate unique document ID"""
        return hashlib.md5(file_bytes).hexdigest()[:12]
    
    def _save_processed_document(self, document: Dict):
        """Save processed document to JSON"""
        file_path = self.settings.processed_path / f"{document['id']}.json"
        with open(file_path, 'w') as f:
            json.dump(document, f, indent=2)
    
    def get_all_documents(self) -> List[Dict]:
        """Get list of all processed documents with AIxplain status"""
        documents = []
        for json_file in self.settings.processed_path.glob("*.json"):
            with open(json_file, 'r') as f:
                doc = json.load(f)
                documents.append({
                    'id': doc['id'],
                    'filename': doc['filename'],
                    'upload_date': doc['upload_date'],
                    'num_chunks': doc['num_chunks'],
                    'aixplain_indexed': doc.get('aixplain_indexed', False),
                    'qdrant_indexed': doc.get('qdrant_points', 0) > 0
                })
        return documents
    
    async def sync_with_aixplain(self):
        """Sync all local documents with AIxplain index"""
        if not self.aixplain:
            logger.warning("AIxplain manager not available for sync")
            return
        
        synced_count = 0
        failed_count = 0
        
        for json_file in self.settings.processed_path.glob("*.json"):
            with open(json_file, 'r') as f:
                doc = json.load(f)
            
            # Skip if already indexed
            if doc.get('aixplain_indexed'):
                continue
            
            try:
                # Format content for AIxplain
                formatted_content = f"""
Title: {doc['filename']}
Document ID: {doc['id']}
Upload Date: {doc['upload_date']}

Full Document Text:
{doc.get('full_text', '')}
"""
                
                # Add to AIxplain
                success = await self.aixplain.add_to_index(
                    document_id=doc['id'],
                    content=formatted_content,
                    metadata={
                        'filename': doc['filename'],
                        'upload_date': doc['upload_date'],
                        'num_chunks': doc['num_chunks']
                    }
                )
                
                if success:
                    # Update local record
                    doc['aixplain_indexed'] = True
                    with open(json_file, 'w') as f:
                        json.dump(doc, f, indent=2)
                    synced_count += 1
                    logger.info(f"Synced document {doc['filename']} to AIxplain")
                else:
                    failed_count += 1
                    
            except Exception as e:
                logger.error(f"Failed to sync document {doc['filename']}: {e}")
                failed_count += 1
        
        logger.info(f"Sync complete: {synced_count} synced, {failed_count} failed")
        return {'synced': synced_count, 'failed': failed_count}
    
    async def delete_document(self, doc_id: str) -> bool:
        """Delete document from all storage locations"""
        success = True
        
        # Delete from local storage
        try:
            json_path = self.settings.processed_path / f"{doc_id}.json"
            if json_path.exists():
                json_path.unlink()
                logger.info(f"Deleted local document {doc_id}")
        except Exception as e:
            logger.error(f"Failed to delete local document: {e}")
            success = False
        
        # Delete from Qdrant
        if self.qdrant:
            try:
                await self.qdrant.delete_document(doc_id)
                logger.info(f"Deleted document {doc_id} from Qdrant")
            except Exception as e:
                logger.error(f"Failed to delete from Qdrant: {e}")
                success = False
        
        return success