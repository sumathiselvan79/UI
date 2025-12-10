#!/usr/bin/env python
"""
Unified DocuMind Server - Serves UI and API endpoints
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Form
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from pathlib import Path
import shutil
import os
import uuid
import json
import sys

# Add cidc to path to import modules
sys.path.insert(0, str(Path(__file__).parent / "cidc"))

# Import our PDF tools
try:
    from extract_pdf_fields import PDFFieldExtractor
    from fill_pdf_form import PDFFormFiller
    from highlight_fields_simple import highlight_fields_simple
    print("[INIT] ✓ Successfully imported PDF tools")
except ImportError as e:
    print(f"[INIT] ⚠ Could not import PDF tools: {e}")
    PDFFieldExtractor = None
    PDFFormFiller = None
    highlight_fields_simple = None

# Create app
app = FastAPI(
    title="DocuMind API",
    description="API for DocuMind - Intelligent Document Management System",
    version="1.1.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup directories
TEMP_DIR = Path("temp_api_files")
TEMP_DIR.mkdir(exist_ok=True)

# UI file is in parent directory
UI_FILE = Path(__file__).parent.parent / "UI" / "documind-ui.html"

def cleanup_file(path: Path):
    """Background task to remove temporary files."""
    try:
        if path.exists():
            if path.is_dir():
                shutil.rmtree(path)
            else:
                os.remove(path)
    except Exception as e:
        print(f"[CLEANUP] Error removing {path}: {e}")

@app.get("/")
async def root():
    """Serve the DocuMind UI."""
    if UI_FILE.exists():
        return FileResponse(str(UI_FILE), media_type="text/html")
    return HTMLResponse(content="<html><body><h1>UI file not found</h1></body></html>")

@app.get("/index.html")
async def index():
    """Serve index.html (alias for /)"""
    return await root()

@app.post("/analyze-pdf/")
async def analyze_pdf(file: UploadFile = File(...), background_tasks: BackgroundTasks = None):
    """
    Analyze a PDF: Extract fields to JSON.
    """
    pdf_path = None
    
    try:
        print(f"[API] POST /analyze-pdf/ - File: {file.filename}")
        
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be a PDF")
        
        if not PDFFieldExtractor:
            raise HTTPException(status_code=500, detail="PDF processing tools not available")
        
        # Save uploaded file
        pdf_path = TEMP_DIR / f"{uuid.uuid4()}_{file.filename}"
        with open(pdf_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        print(f"[API] Saved PDF to {pdf_path}")
        
        # Extract fields
        extractor = PDFFieldExtractor(str(pdf_path))
        fields_data = extractor.extract_fields()
        
        print(f"[API] Extracted {len(fields_data.get('pages', []))} pages with fields")
        
        # Return the fields data directly (UI expects pages structure)
        if background_tasks:
            background_tasks.add_task(cleanup_file, pdf_path)
        
        return JSONResponse(fields_data)
    
    except Exception as e:
        print(f"[API] Error in analyze_pdf: {e}")
        if pdf_path and pdf_path.exists():
            cleanup_file(pdf_path)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/fill-pdf/")
async def fill_pdf(
    file: UploadFile = File(...),
    data: str = Form(...),
    background_tasks: BackgroundTasks = None
):
    """
    Fill a PDF with provided data.
    """
    pdf_path = None
    filled_path = None
    
    try:
        print(f"[API] POST /fill-pdf/ - File: {file.filename}")
        
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be a PDF")
        
        if not PDFFormFiller:
            raise HTTPException(status_code=500, detail="PDF processing tools not available")
        
        # Parse data
        try:
            fill_data = json.loads(data)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON data")
        
        # Save uploaded file
        pdf_path = TEMP_DIR / f"{uuid.uuid4()}_{file.filename}"
        with open(pdf_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # First extract fields to get the JSON structure
        extractor = PDFFieldExtractor(str(pdf_path))
        fields_json = extractor.extract_fields()
        
        # Fill form with the provided data
        filler = PDFFormFiller(str(pdf_path), fields_json)
        filled_path = TEMP_DIR / f"filled_{uuid.uuid4()}.pdf"
        filler.fill_form(str(filled_path))
        
        print(f"[API] Created filled PDF at {filled_path}")
        
        # Schedule cleanup
        if background_tasks:
            background_tasks.add_task(cleanup_file, pdf_path)
            background_tasks.add_task(cleanup_file, filled_path)
        
        return FileResponse(str(filled_path), media_type="application/pdf", filename="filled_form.pdf")
    
    except Exception as e:
        print(f"[API] Error in fill_pdf: {e}")
        if pdf_path and pdf_path.exists():
            cleanup_file(pdf_path)
        if filled_path and filled_path.exists():
            cleanup_file(filled_path)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "pdf_tools_available": PDFFieldExtractor is not None
    }

@app.get("/docs")
async def swagger_ui():
    """API documentation."""
    return await root()  # Serve UI instead of Swagger for simplicity

if __name__ == "__main__":
    PORT = 8001
    print("\n" + "=" * 70)
    print("  DocuMind - Unified Server (UI + API)")
    print("=" * 70)
    print(f"  🌐 Web UI:  http://localhost:{PORT}")
    print(f"  📡 API:     http://localhost:{PORT}/docs")
    print(f"  🏥 Health:  http://localhost:{PORT}/health")
    print(f"  📁 Temp:    {TEMP_DIR}")
    print("=" * 70 + "\n")
    
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=PORT,
        log_level="info",
        access_log=True
    )
