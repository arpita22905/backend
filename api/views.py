from django.shortcuts import render

# Create your views here.
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import os

from .models import Document, DocumentChunk, Presentation, PresentationSource
from .serializers import DocumentSerializer, DocumentUploadSerializer, QuerySerializer, PresentationSerializer
from .utils.document_processor import DocumentProcessor
from .utils.chunking import SemanticChunker
from .utils.vector_store import VectorStore
from .utils.rag_retriever import RAGRetriever
from .utils.llm_clients import LLMClient
from .utils.slide_generator import RevealSlideGenerator

@api_view(['POST'])
def upload_document(request):
    """Upload and process a document"""
    serializer = DocumentUploadSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    file = serializer.validated_data['file']
    title = serializer.validated_data.get('title', file.name)
    
    # Save document
    document = Document.objects.create(
        file=file,
        title=title
    )
    
    # Process document
    try:
        processor = DocumentProcessor()
        chunks_data = processor.process_document(document)
        
        # Further chunking
        chunker = SemanticChunker()
        all_chunks = []
        for chunk in chunks_data:
            subchunks = chunker.chunk_text(
                chunk['content'],
                chunk['metadata']
            )
            all_chunks.extend(subchunks)
        
        # Save chunks to DB
        db_chunks = []
        for i, chunk in enumerate(all_chunks):
            db_chunk = DocumentChunk.objects.create(
                document=document,
                content=chunk['content'],
                page_number=chunk['metadata'].get('page_number'),
                chunk_index=i,
                metadata=chunk['metadata']
            )
            db_chunks.append(db_chunk)
        
        # Add to vector store
        vector_store = VectorStore()
        chunk_dicts = [{'content': c.content, 'metadata': c.metadata} for c in db_chunks]
        vector_store.add_chunks(chunk_dicts, document.id)
        
        document.processed = True
        document.save()
        
        return Response({
            'message': 'Document uploaded and processed successfully',
            'document_id': document.id,
            'chunks_count': len(db_chunks)
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def list_documents(request):
    """List all uploaded documents"""
    documents = Document.objects.all().order_by('-uploaded_at')
    serializer = DocumentSerializer(documents, many=True)
    return Response(serializer.data)

@api_view(['POST'])
def generate_presentation(request):
    """Generate presentation from query"""
    serializer = QuerySerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    query = serializer.validated_data['query']
    document_ids = serializer.validated_data.get('document_ids')
    slide_count = serializer.validated_data.get('slide_count', 5)
    llm_provider = serializer.validated_data.get('llm_provider', 'gemini')
    
    try:
        # Retrieve relevant context
        retriever = RAGRetriever()
        context = retriever.retrieve_context(query, document_ids, top_k=10)
        references = retriever.get_references(query, document_ids, top_k=5)
        
        if not context:
            return Response({
                'error': 'No relevant documents found for your query'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Generate slide outline using LLM
        llm = LLMClient(provider=llm_provider)
        outline = llm.generate_slide_outline(query, context, slide_count)
        
        # Generate slides HTML
        slide_generator = RevealSlideGenerator()
        slides_html = slide_generator.generate(outline, references)
        
        # Save presentation
        presentation = Presentation.objects.create(
            query=query,
            slides_html=slides_html,
            slide_count=len(outline.get('slides', []))
        )
        
        # Save source references
        for ref in references:
            doc = Document.objects.filter(title=ref['source']).first()
            if doc:
                PresentationSource.objects.create(
                    presentation=presentation,
                    document=doc,
                    slide_index=0,  # You can improve this
                    relevance_score=ref.get('relevance', 0.0)
                )
        
        return Response({
            'presentation_id': presentation.id,
            'slides_html': slides_html,
            'slide_count': presentation.slide_count,
            'references': references
        })
        
    except Exception as e:
        return Response({
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def get_presentation(request, presentation_id):
    """Get a generated presentation"""
    try:
        presentation = Presentation.objects.get(id=presentation_id)
        serializer = PresentationSerializer(presentation)
        return Response(serializer.data)
    except Presentation.DoesNotExist:
        return Response({
            'error': 'Presentation not found'
        }, status=status.HTTP_404_NOT_FOUND)

@api_view(['DELETE'])
def delete_document(request, document_id):
    """Delete a document and its chunks"""
    try:
        document = Document.objects.get(id=document_id)
        document.delete()
        # Note: Vector store cleanup would need additional handling
        return Response({
            'message': 'Document deleted successfully'
        })
    except Document.DoesNotExist:
        return Response({
            'error': 'Document not found'
        }, status=status.HTTP_404_NOT_FOUND)