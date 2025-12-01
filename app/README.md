# Multi-Modal RAG API Documentation

This API provides endpoints for ingesting PDF documents and querying them using a Multi-Modal RAG pipeline.

## Endpoints

### 1. Upload PDF
**Endpoint:** `POST /uploadPDF`

Uploads a PDF file, processes it (extracts text, tables, and images), creates chunks, generates AI summaries for mixed content, and indexes everything into the vector store.

- **Request Body:** `multipart/form-data`
    - `file`: The PDF file to upload (required).

- **Example Request (cURL):**
  ```bash
  curl -X POST -F "file=@/path/to/document.pdf" http://localhost:8000/uploadPDF
  ```

- **Response:**
  ```json
  {
    "message": "PDF uploaded and ingested successfully",
    "filename": "document.pdf"
  }
  ```

### 2. Query
**Endpoint:** `POST /query`

Queries the RAG system. It retrieves relevant chunks (text, tables, images) from the vector store and uses a Multi-Modal LLM to generate a comprehensive answer.

- **Request Body:** JSON
    - `query`: The question or query string (required).

- **Example Request (cURL):**
  ```bash
  curl -X POST -H "Content-Type: application/json" \
       -d '{"query": "What are the key findings in the report?"}' \
       http://localhost:8000/query
  ```

- **Response:**
  ```json
  {
    "answer": "Based on the document, the key findings are..."
  }
  ```

## Running the API
The API is built with FastAPI and can be run using Uvicorn (usually handled via Docker).

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
