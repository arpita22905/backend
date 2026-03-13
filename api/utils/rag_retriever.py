from .vector_store import VectorStore
from typing import List, Dict, Optional

class RAGRetriever:
    def __init__(self):
        self.vector_store = VectorStore()
    
    def retrieve_context(self, query: str, document_ids: Optional[List[int]] = None, 
                         top_k: int = 10) -> str:
        """Retrieve relevant context for query"""
        results = self.vector_store.search(query, n_results=top_k, document_ids=document_ids)
        
        if not results:
            return ""
        
        # Format context with source information
        context_parts = []
        for r in results:
            source = r['metadata'].get('document_title', 'Unknown')
            page = r['metadata'].get('page', '')
            
            context_parts.append(
                f"[Source: {source}" + (f", Page {page}" if page else "") + "]\n"
                f"{r['content']}\n"
            )
        
        return "\n---\n".join(context_parts)
    
    def get_references(self, query: str, document_ids: Optional[List[int]] = None,
                       top_k: int = 5) -> List[Dict]:
        """Get references for citations"""
        results = self.vector_store.search(query, n_results=top_k, document_ids=document_ids)
        
        references = []
        for r in results:
            references.append({
                'source': r['metadata'].get('document_title', 'Unknown'),
                'page': r['metadata'].get('page', ''),
                'snippet': r['content'][:200],
                'relevance': r['relevance_score']
            })
        
        return references