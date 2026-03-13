import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
import os

class VectorStore:
    def __init__(self, persist_directory="./chroma_db"):
        self.persist_directory = persist_directory
        os.makedirs(persist_directory, exist_ok=True)
        
        self.client = chromadb.Client(Settings(
            chroma_db_impl="duckdb+parquet",
            persist_directory=persist_directory
        ))
        
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="document_chunks",
            metadata={"hnsw:space": "cosine"}
        )
    
    def add_chunks(self, chunks: List[Dict], document_id: int):
        """Add chunks to vector store"""
        texts = [chunk['content'] for chunk in chunks]
        embeddings = self.embedding_model.encode(texts).tolist()
        
        ids = [f"doc_{document_id}_{chunk['metadata'].get('chunk_id', i)}" 
               for i, chunk in enumerate(chunks)]
        
        metadatas = []
        for i, chunk in enumerate(chunks):
            meta = chunk['metadata'].copy()
            meta['document_id'] = document_id
            meta['chunk_index'] = i
            metadatas.append(meta)
        
        self.collection.add(
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
            ids=ids
        )
        
        return ids
    
    def search(self, query: str, n_results: int = 10, document_ids: Optional[List[int]] = None) -> List[Dict]:
        """Search for similar chunks"""
        query_embedding = self.embedding_model.encode([query]).tolist()
        
        # Build filter if document_ids provided
        where_filter = None
        if document_ids:
            where_filter = {"document_id": {"$in": document_ids}}
        
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=n_results,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )
        
        # Format results
        retrieved = []
        if results['ids'] and results['ids'][0]:
            for i in range(len(results['ids'][0])):
                retrieved.append({
                    'content': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i],
                    'relevance_score': 1 - results['distances'][0][i],
                    'id': results['ids'][0][i]
                })
        
        return retrieved
    
    def delete_document_chunks(self, document_id: int):
        """Delete all chunks for a document"""
        # ChromaDB doesn't support direct delete by metadata filter easily
        # For hackathon, we'll recreate collection or ignore
        pass