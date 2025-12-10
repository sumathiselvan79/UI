#!/usr/bin/env python
"""
DocuMind Enhanced Server - Phase 1 (Lightweight)
PDF hashing | Neo4j integration | Confirmation caching | Auto-fill on 4x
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
import hashlib
import sqlite3
from datetime import datetime

# Add cidc to path
sys.path.insert(0, str(Path(__file__).parent / "cidc"))

# Import PDF tools
try:
    from extract_pdf_fields import PDFFieldExtractor
    from fill_pdf_form import PDFFormFiller
    print("[INIT] ✓ PDF tools imported")
except ImportError as e:
    print(f"[INIT] ⚠ PDF tools import failed: {e}")
    PDFFieldExtractor = None
    PDFFormFiller = None

# Neo4j driver (lightweight - lazy initialization)
NEO4J_AVAILABLE = False
neo4j_driver = None

# Create app
app = FastAPI(
    title="DocuMind API - Phase 1",
    description="PDF extraction with Neo4j integration and confirmation caching",
    version="2.0.0"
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

# Database for confirmation tracking
DB_FILE = "confirmations.db"
UI_FILE = Path(__file__).parent.parent / "UI" / "documind-ui.html"

# PDF cache: hash -> {fields, domain, extracted_fields}
pdf_cache = {}

def init_db():
    """Initialize SQLite database for tracking confirmations."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS confirmations (
        id INTEGER PRIMARY KEY,
        pdf_hash TEXT,
        person_name TEXT,
        fields TEXT,
        confirmation_count INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(pdf_hash, person_name, fields)
    )''')
    conn.commit()
    conn.close()

def get_pdf_hash(file_content: bytes) -> str:
    """Calculate SHA256 hash of PDF content."""
    return hashlib.sha256(file_content).hexdigest()

def get_confirmation_count(pdf_hash: str, person_name: str, fields_str: str) -> int:
    """Get confirmation count for a PDF+person+fields combo."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT confirmation_count FROM confirmations WHERE pdf_hash=? AND person_name=? AND fields=?',
              (pdf_hash, person_name, fields_str))
    result = c.fetchone()
    conn.close()
    return result[0] if result else 0

def increment_confirmation(pdf_hash: str, person_name: str, fields_str: str) -> int:
    """Increment confirmation count and return new count."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''INSERT OR REPLACE INTO confirmations 
                 (pdf_hash, person_name, fields, confirmation_count, updated_at)
                 VALUES (?, ?, ?, COALESCE((SELECT confirmation_count FROM confirmations 
                 WHERE pdf_hash=? AND person_name=? AND fields=?), 0) + 1, CURRENT_TIMESTAMP)''',
              (pdf_hash, person_name, fields_str, pdf_hash, person_name, fields_str))
    conn.commit()
    c.execute('SELECT confirmation_count FROM confirmations WHERE pdf_hash=? AND person_name=? AND fields=?',
              (pdf_hash, person_name, fields_str))
    count = c.fetchone()[0]
    conn.close()
    return count

def detect_domain(fields: list) -> str:
    """Detect domain based on field names."""
    field_names = ' '.join([f.get('key', '').lower() for f in fields])
    
    if any(x in field_names for x in ['patient', 'medical', 'diagnosis', 'prescription', 'insurance']):
        return 'Healthcare'
    elif any(x in field_names for x in ['account', 'bank', 'balance', 'loan', 'credit']):
        return 'Finance'
    elif any(x in field_names for x in ['contract', 'agreement', 'signature', 'witness']):
        return 'Legal'
    elif any(x in field_names for x in ['employee', 'salary', 'hr', 'department', 'payroll']):
        return 'HR'
    else:
        return 'General'

def init_neo4j():
    """Initialize Neo4j driver lazily."""
    global NEO4J_AVAILABLE, neo4j_driver
    try:
        from neo4j import GraphDatabase
        import yaml
        
        with open('cidc-8/config.yaml', 'r') as f:
            config = yaml.safe_load(f)
        
        neo4j_driver = GraphDatabase.driver(
            config['neo4j']['uri'],
            auth=(config['neo4j']['user'], config['neo4j']['password'])
        )
        NEO4J_AVAILABLE = True
        print("[INIT] ✓ Neo4j driver initialized")
        return True
    except Exception as e:
        print(f"[INIT] ⚠ Neo4j initialization failed: {e}")
        return False

def cleanup_file(path: Path):
    """Remove temporary file."""
    try:
        if path.exists():
            if path.is_dir():
                shutil.rmtree(path)
            else:
                os.remove(path)
    except Exception as e:
        print(f"[CLEANUP] Error: {e}")

def get_neo4j_data(person_name: str, fields: list) -> dict:
    """Query Neo4j for person data and return matching fields."""
    global neo4j_driver
    
    if not NEO4J_AVAILABLE or not neo4j_driver:
        print(f"[NEO4J] Neo4j not available, using mock data for {person_name}")
        return {field['key']: f"Sample {field['key']}" for field in fields}
    
    try:
        with neo4j_driver.session() as session:
            query = '''
            MATCH (p:Person {name: $name})
            RETURN p
            LIMIT 1
            '''
            result = session.run(query, name=person_name)
            record = result.single()
            
            if not record:
                print(f"[NEO4J] Person '{person_name}' not found")
                return {}
            
            person = dict(record['p'])
            
            # Extract only requested fields
            result_data = {}
            for field in fields:
                field_key = field['key']
                # Try exact match and lowercase match
                if field_key in person:
                    result_data[field_key] = person[field_key]
                elif field_key.lower() in person:
                    result_data[field_key] = person[field_key.lower()]
            
            print(f"[NEO4J] Retrieved {len(result_data)} fields for {person_name}")
            return result_data
        
    except Exception as e:
        print(f"[NEO4J] Query error: {e}")
        return {}

# Initialize database and Neo4j
init_db()

@app.on_event("startup")
async def startup_event():
    """Initialize Neo4j on startup."""
    init_neo4j()

@app.get("/")
async def root():
    """Serve the DocuMind UI."""
    if UI_FILE.exists():
        return FileResponse(str(UI_FILE), media_type="text/html")
    return HTMLResponse(content="<html><body><h1>UI file not found</h1></body></html>")

@app.post("/analyze-pdf/")
async def analyze_pdf(file: UploadFile = File(...)):
    """
    Analyze PDF: Extract hash, detect domain, extract fields.
    Returns same hash for same PDF content.
    """
    pdf_path = None
    
    try:
        print(f"[API] POST /analyze-pdf/ - File: {file.filename}")
        
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be a PDF")
        
        if not PDFFieldExtractor:
            raise HTTPException(status_code=500, detail="PDF tools not available")
        
        # Read file content and calculate hash
        content = await file.read()
        pdf_hash = get_pdf_hash(content)
        
        print(f"[API] PDF Hash: {pdf_hash}")
        
        # Check if we already extracted this PDF
        if pdf_hash in pdf_cache:
            print(f"[API] Using cached extraction for {pdf_hash}")
            return JSONResponse({
                **pdf_cache[pdf_hash],
                "cached": True,
                "hash": pdf_hash
            })
        
        # Save file temporarily
        pdf_path = TEMP_DIR / f"{uuid.uuid4()}_{file.filename}"
        with open(pdf_path, "wb") as buffer:
            buffer.write(content)
        
        # Extract fields
        extractor = PDFFieldExtractor(str(pdf_path))
        fields_data = extractor.extract_fields()
        
        # Extract flat list of fields
        all_fields = []
        for page in fields_data.get('pages', []):
            all_fields.extend(page.get('fields', []))
        
        # Detect domain
        domain = detect_domain(all_fields)
        
        print(f"[API] Extracted {len(all_fields)} fields, Domain: {domain}")
        
        # Cache result
        cache_data = {
            "hash": pdf_hash,
            "domain": domain,
            "pages": fields_data.get('pages', []),
            "fields_count": len(all_fields)
        }
        pdf_cache[pdf_hash] = cache_data
        
        return JSONResponse(cache_data)
    
    except Exception as e:
        print(f"[API] Error: {e}")
        if pdf_path and pdf_path.exists():
            cleanup_file(pdf_path)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/confirm-fields/")
async def confirm_fields(
    pdf_hash: str = Form(...),
    person_name: str = Form(...),
    fields: str = Form(...)
):
    """
    Confirm field selections and get data from Neo4j.
    Returns confirmation count and auto-fill flag.
    """
    try:
        print(f"[API] POST /confirm-fields/ - Hash: {pdf_hash}, Person: {person_name}")
        
        # Parse fields
        selected_fields = json.loads(fields)
        fields_str = ','.join(sorted([f['key'] for f in selected_fields]))
        
        # Get or increment confirmation count
        confirmation_count = increment_confirmation(pdf_hash, person_name, fields_str)
        
        print(f"[API] Confirmation #{confirmation_count} for {person_name}")
        
        # Check if 4x rule applies
        auto_fill = confirmation_count >= 4
        
        # Get Neo4j data
        neo4j_data = get_neo4j_data(person_name, selected_fields)
        
        return JSONResponse({
            "confirmation_count": confirmation_count,
            "auto_fill": auto_fill,
            "person_name": person_name,
            "fields_count": len(selected_fields),
            "neo4j_data": neo4j_data,
            "message": f"Confirmation #{confirmation_count}. " + 
                      ("Auto-fill triggered! Skipping extraction." if auto_fill else "")
        })
    
    except Exception as e:
        print(f"[API] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/fill-pdf/")
async def fill_pdf(
    pdf_hash: str = Form(...),
    file: UploadFile = File(...),
    data: str = Form(...),
    background_tasks: BackgroundTasks = None
):
    """
    Fill PDF with data from Neo4j or provided data.
    Uses hash to retrieve original PDF if cached.
    """
    pdf_path = None
    filled_path = None
    
    try:
        print(f"[API] POST /fill-pdf/ - Hash: {pdf_hash}")
        
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be a PDF")
        
        if not PDFFormFiller:
            raise HTTPException(status_code=500, detail="PDF tools not available")
        
        # Parse data
        fill_data = json.loads(data)
        
        # Save uploaded file
        pdf_path = TEMP_DIR / f"{uuid.uuid4()}_{file.filename}"
        content = await file.read()
        with open(pdf_path, "wb") as buffer:
            buffer.write(content)
        
        # Extract fields to create structure
        extractor = PDFFieldExtractor(str(pdf_path))
        fields_json = extractor.extract_fields()
        
        # Fill form with Neo4j data
        filler = PDFFormFiller(str(pdf_path), fields_json)
        filled_path = TEMP_DIR / f"filled_{uuid.uuid4()}.pdf"
        filler.fill_form(str(filled_path))
        
        print(f"[API] Filled PDF created: {filled_path}")
        
        # Schedule cleanup
        if background_tasks:
            background_tasks.add_task(cleanup_file, pdf_path)
            background_tasks.add_task(cleanup_file, filled_path)
        
        return FileResponse(str(filled_path), media_type="application/pdf", filename="filled_form.pdf")
    
    except Exception as e:
        print(f"[API] Error: {e}")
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
        "pdf_tools_available": PDFFieldExtractor is not None,
        "neo4j_available": NEO4J_AVAILABLE,
        "cached_pdfs": len(pdf_cache)
    }

if __name__ == "__main__":
    PORT = 8001
    print("\n" + "=" * 70)
    print("  DocuMind - Phase 1 Implementation")
    print("  PDF Hashing | Neo4j Integration | Confirmation Caching")
    print("=" * 70)
    print(f"  🌐 Web UI:         http://localhost:{PORT}")
    print(f"  📡 API:            http://localhost:{PORT}/docs")
    print(f"  🏥 Health:         http://localhost:{PORT}/health")
    print(f"  🔐 Features:")
    print(f"     ✓ PDF hash generation (SHA256)")
    print(f"     ✓ Domain detection")
    print(f"     ✓ PDF caching (same hash = no re-extraction)")
    print(f"     ✓ Confirmation tracking (DB-backed)")
    print(f"     ✓ Neo4j field lookup")
    print(f"     ✓ 4x confirmation auto-fill trigger")
    print("=" * 70 + "\n")
    
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=PORT,
        log_level="info",
        access_log=True
    )
