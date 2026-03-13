import os
import PyPDF2
from docx import Document as DocxDocument
from typing import List, Dict
from ..models import Document, DocumentChunk

class DocumentProcessor:
    """Extract text from uploaded documents"""
    
    @staticmethod
    def process_pdf(file_path: str, document: Document) -> List[Dict]:
        chunks = []
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page_num, page in enumerate(pdf_reader.pages, 1):
                text = page.extract_text()
                if text.strip():
                    chunks.append({
                        'content': text,
                        'page_number': page_num,
                        'metadata': {
                            'document_id': document.id,
                            'document_title': document.title,
                            'page': page_num
                        }
                    })
        return chunks
    
    @staticmethod
    def process_text(file_path: str, document: Document) -> List[Dict]:
        chunks = []
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
            # Split into paragraphs
            paragraphs = content.split('\n\n')
            for i, para in enumerate(paragraphs):
                if para.strip():
                    chunks.append({
                        'content': para,
                        'page_number': None,
                        'metadata': {
                            'document_id': document.id,
                            'document_title': document.title,
                            'chunk_index': i
                        }
                    })
        return chunks
    
    @classmethod
    def process_document(cls, document: Document) -> List[Dict]:
        """Process document based on file type"""
        file_path = document.file.path
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext == '.pdf':
            return cls.process_pdf(file_path, document)
        elif file_ext == '.txt':
            return cls.process_text(file_path, document)
        elif file_ext == '.docx':
            # Add docx processing
            return cls.process_docx(file_path, document)
        else:
            raise ValueError(f"Unsupported file type: {file_ext}")
    
    @staticmethod
    def process_docx(file_path: str, document: Document) -> List[Dict]:
        doc = DocxDocument(file_path)
        chunks = []
        for i, paragraph in enumerate(doc.paragraphs):
            if paragraph.text.strip():
                chunks.append({
                    'content': paragraph.text,
                    'page_number': None,
                    'metadata': {
                        'document_id': document.id,
                        'document_title': document.title,
                        'paragraph': i
                    }
                })
        return chunks