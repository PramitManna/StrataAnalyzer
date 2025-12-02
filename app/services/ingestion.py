import os
import hashlib
from typing import List, Dict, Any
from unstructured.partition.pdf import partition_pdf
from unstructured.chunking.title import chunk_by_title
from langchain_core.documents import Document
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage
import json

INGESTION_CACHE_FILE = "ingestion_cache.json"

def compute_pdf_hash(file_path: str) -> str:
    """Compute SHA256 hash of PDF file for caching"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def load_ingestion_cache() -> Dict[str, Any]:
    """Load the ingestion cache from disk"""
    if os.path.exists(INGESTION_CACHE_FILE):
        try:
            with open(INGESTION_CACHE_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_ingestion_cache(cache: Dict[str, Any]):
    """Save the ingestion cache to disk"""
    with open(INGESTION_CACHE_FILE, 'w') as f:
        json.dump(cache, f, indent=2)

def is_pdf_already_ingested(file_path: str) -> bool:
    """Check if this PDF has already been ingested"""
    pdf_hash = compute_pdf_hash(file_path)
    cache = load_ingestion_cache()
    return pdf_hash in cache

def mark_pdf_as_ingested(file_path: str, filename: str):
    """Mark this PDF as ingested in the cache"""
    pdf_hash = compute_pdf_hash(file_path)
    cache = load_ingestion_cache()
    cache[pdf_hash] = {
        "filename": filename,
        "ingested_at": str(os.path.getctime(file_path)),
        "file_size": os.path.getsize(file_path)
    }
    save_ingestion_cache(cache)

def partition_document(file_path: str):
    """Extract elements from PDF using unstructured"""
    print(f"📄 Partitioning document: {file_path}")
    
    elements = partition_pdf(
        filename=file_path,
        strategy="hi_res",
        infer_table_structure=True,
        extract_image_block_types=["Image"],
        extract_image_block_to_payload=True
    )
    
    print(f"✅ Extracted {len(elements)} elements")
    return elements

def create_chunks_by_title(elements):
    """Create intelligent chunks using title-based strategy"""
    print("🔨 Creating smart chunks...")
    
    chunks = chunk_by_title(
        elements,
        max_characters=3000,
        new_after_n_chars=2400,
        combine_text_under_n_chars=500
    )
    
    print(f"✅ Created {len(chunks)} chunks")
    return chunks

def separate_content_types(chunk):
    """Analyze what types of content are in a chunk"""
    content_data = {
        'text': chunk.text,
        'tables': [],
        'images': [],
        'types': ['text']
    }
    
    # Check for tables and images in original elements
    if hasattr(chunk, 'metadata') and hasattr(chunk.metadata, 'orig_elements'):
        for element in chunk.metadata.orig_elements:
            element_type = type(element).__name__
            
            # Handle tables
            if element_type == 'Table':
                content_data['types'].append('table')
                table_html = getattr(element.metadata, 'text_as_html', element.text)
                content_data['tables'].append(table_html)
            
            # Handle images
            elif element_type == 'Image':
                if hasattr(element, 'metadata') and hasattr(element.metadata, 'image_base64'):
                    content_data['types'].append('image')
                    content_data['images'].append(element.metadata.image_base64)
    
    content_data['types'] = list(set(content_data['types']))
    return content_data

def create_ai_enhanced_summary(text: str, tables: List[str], images: List[str]) -> str:
    """Create AI-enhanced summary for mixed content"""
    
    try:
        # Initialize LLM (needs vision model for images)
        llm = ChatOpenAI(model="gpt-4o", temperature=0)
        
        # Build the text prompt
        prompt_text = f"""You are creating a searchable description for document content retrieval.

        CONTENT TO ANALYZE:
        TEXT CONTENT:
        {text}

        """
        
        # Add tables if present
        if tables:
            prompt_text += "TABLES:\n"
            for i, table in enumerate(tables):
                prompt_text += f"Table {i+1}:\n{table}\n\n"
        
        prompt_text += """
                YOUR TASK:
                Generate a comprehensive, searchable description that covers:

                1. Key facts, numbers, and data points from text and tables
                2. Main topics and concepts discussed  
                3. Questions this content could answer
                4. Visual content analysis (charts, diagrams, patterns in images)
                5. Alternative search terms users might use

                Make it detailed and searchable - prioritize findability over brevity.

                SEARCHABLE DESCRIPTION:"""

        # Build message content starting with text
        message_content = [{"type": "text", "text": prompt_text}]
        
        # Add images to the message
        for image_base64 in images:
            message_content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}
            })
        
        # Send to AI and get response
        message = HumanMessage(content=message_content)
        response = llm.invoke([message])
        
        return response.content
        
    except Exception as e:
        print(f"     ❌ AI summary failed: {e}")
        # Fallback to simple summary
        summary = f"{text[:300]}..."
        if tables:
            summary += f" [Contains {len(tables)} table(s)]"
        if images:
            summary += f" [Contains {len(images)} image(s)]"
        return summary

def summarise_chunks(chunks):
    """Process all chunks with AI Summaries"""
    print("🧠 Processing chunks with AI Summaries...")
    
    langchain_documents = []
    
    for i, chunk in enumerate(chunks):
        content_data = separate_content_types(chunk)
        
        # If chunk has images or tables, generate AI summary
        if 'image' in content_data['types'] or 'table' in content_data['types']:
            print(f"   Processing chunk {i+1}/{len(chunks)}")
            print(f"     Types found: {content_data['types']}")
            print(f"     Tables: {len(content_data['tables'])}, Images: {len(content_data['images'])}")
            print("     → Creating AI summary for mixed content...")
            
            enhanced_content = create_ai_enhanced_summary(
                content_data['text'], 
                content_data['tables'], 
                content_data['images']
            )
            print("     → AI summary created successfully")
            
        else:
            # Text only - use raw text
            print(f"   Processing chunk {i+1}/{len(chunks)}")
            print(f"     Types found: {content_data['types']}")
            print(f"     Tables: 0, Images: 0")
            print("     → Using raw text (no tables/images)")
            enhanced_content = content_data['text']
            
        # Store original content in metadata for retrieval later
        metadata = {
            "original_content": json.dumps({
                "raw_text": content_data['text'],
                "tables_html": content_data['tables'],
                "images_base64": content_data['images']
            }),
            "chunk_id": i,
            "source": getattr(chunk.metadata, 'filename', 'unknown')
        }
        
        # Create LangChain document
        doc = Document(
            page_content=enhanced_content,
            metadata=metadata
        )
        langchain_documents.append(doc)
        
    print(f"✅ Processed {len(chunks)} chunks")
    return langchain_documents

def create_vector_store(documents, persist_directory="db_chroma"):
    """Create and persist ChromaDB vector store"""
    print("🔮 Creating embeddings and storing in ChromaDB...")
        
    embedding_model = OpenAIEmbeddings(model="text-embedding-3-small")
    
    # Create ChromaDB vector store
    print("--- Creating vector store ---")
    vectorstore = Chroma.from_documents(
        documents=documents,
        embedding=embedding_model,
        persist_directory=persist_directory, 
        collection_metadata={"hnsw:space": "cosine"}
    )
    print("--- Finished creating vector store ---")
    
    print(f"✅ Vector store created and saved to {persist_directory}")
    return vectorstore

def process_document(file_path: str, persist_directory: str = "db_chroma", force_reprocess: bool = False):
    """Run the complete ingestion pipeline with caching"""
    filename = os.path.basename(file_path)
    
    # Check if already ingested
    if not force_reprocess and is_pdf_already_ingested(file_path):
        print(f"✅ PDF '{filename}' already ingested. Skipping ingestion pipeline.")
        print(f"💡 Loading existing vector store from {persist_directory}")
        
        # Load existing vector store
        embedding_model = OpenAIEmbeddings(model="text-embedding-3-small")
        db = Chroma(
            persist_directory=persist_directory,
            embedding_function=embedding_model
        )
        return db
    
    print(f"📄 Processing new PDF: {filename}")
    elements = partition_document(file_path)
    chunks = create_chunks_by_title(elements)
    summarised_chunks = summarise_chunks(chunks)
    db = create_vector_store(summarised_chunks, persist_directory=persist_directory)
    
    # Mark as ingested
    mark_pdf_as_ingested(file_path, filename)
    print(f"✅ PDF '{filename}' marked as ingested in cache")
    
    return db
