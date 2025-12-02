import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.services.ingestion import process_document
from app.services.rag import query_rag
from app.services.analysis import analyze_all_categories, analyze_single_category
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Multi-Modal RAG API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str

class AnalyzeRequest(BaseModel):
    category: str = None  # Optional: analyze single category

@app.post("/uploadPDF")
async def upload_pdf(file: UploadFile = File(...)):
    """Upload a PDF file and ingest it into the RAG system"""
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Save file temporarily
    temp_dir = "temp_uploads"
    os.makedirs(temp_dir, exist_ok=True)
    file_path = os.path.join(temp_dir, file.filename)
    
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Check if already ingested
        from app.services.ingestion import is_pdf_already_ingested
        already_ingested = is_pdf_already_ingested(file_path)
        
        # Process the document (will use cache if available)
        process_document(file_path)
        
        message = "PDF loaded from cache" if already_ingested else "PDF uploaded and ingested successfully"
        return {
            "message": message, 
            "filename": file.filename,
            "cached": already_ingested
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Clean up
        if os.path.exists(file_path):
            os.remove(file_path)

@app.post("/query")
async def query_endpoint(request: QueryRequest):
    """Query the RAG system"""
    try:
        answer = query_rag(request.query)
        return {"answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze")
async def analyze_endpoint(request: AnalyzeRequest = None):
    """
    Analyze document with structured questions across all categories.
    Returns comprehensive insights without user input.
    """
    try:
        if request and request.category:
            # Analyze single category
            result = analyze_single_category(request.category)
        else:
            # Analyze all categories
            result = analyze_all_categories()
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/categories")
async def get_categories():
    """Get list of available analysis categories"""
    from app.services.retrievers import RETRIEVAL_QUERIES
    return {
        "categories": list(RETRIEVAL_QUERIES.keys()),
        "total": len(RETRIEVAL_QUERIES)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
