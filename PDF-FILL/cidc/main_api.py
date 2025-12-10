"""
FastAPI Application for PDF Form Processing
Exposes endpoints to extract fields, fill forms, and visualize fields.
Also serves the DocuMind UI.
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Form
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import shutil
import os
from pathlib import Path
import uuid
import json
import zipfile
import uvicorn
import sys

# Import our existing tools
# Ensure these files are in the same directory or PYTHONPATH
try:
    from extract_pdf_fields import PDFFieldExtractor
    from fill_pdf_form import PDFFormFiller
    from highlight_fields_simple import highlight_fields_simple
except ImportError as e:
    print(f"[WARNING] Could not import PDF tools: {e}")
    PDFFieldExtractor = None
    PDFFormFiller = None
    highlight_fields_simple = None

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

# Create temp directory for uploads and processing
TEMP_DIR = Path("temp_api_files")
TEMP_DIR.mkdir(exist_ok=True)

def cleanup_file(path: Path):
    """Background task to remove temporary files."""
    try:
        if path.exists():
            if path.is_dir():
                shutil.rmtree(path)
            else:
                os.remove(path)
    except Exception as e:
        print(f"Error cleaning up file {path}: {e}")

@app.get("/")
def root():
    """Serve the DocuMind UI."""
    return HTMLResponse(content="<html><body><h1>Test - Server is working!</h1></body></html>")

@app.post("/analyze-pdf/")
async def analyze_pdf(file: UploadFile = File(...)):
    """
    Analyze a PDF: Extract fields to JSON and generate visualization images.
    Returns a ZIP file containing both.
    """
    pdf_path = None
    json_path = None
    
    try:
        print(f"[DEBUG] analyze_pdf called with file: {file.filename}")
        import sys
        sys.stdout.flush()
        
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be a PDF")

        file_id = str(uuid.uuid4())
        base_name = Path(file.filename).stem
        
        # Paths
        pdf_path = TEMP_DIR / f"{file_id}_{file.filename}"
        json_path = TEMP_DIR / f"{base_name}_fields.json"
        
        print(f"[DEBUG] Paths created: pdf={pdf_path}, json={json_path}")
        sys.stdout.flush()
        
        try:
            # Save uploaded file
            content = await file.read()
            with open(pdf_path, "wb") as buffer:
                buffer.write(content)
            
            print(f"[DEBUG] File saved, extracting fields...")
            sys.stdout.flush()
            
            # 1. Extract fields
            extractor = PDFFieldExtractor(str(pdf_path))
            extractor.extract_fields()
            extractor.save_to_json(str(json_path))
            
            print(f"[DEBUG] Fields extracted, reading JSON...")
            sys.stdout.flush()
            
            # 2. Read the JSON to return it directly
            with open(json_path, "r", encoding="utf-8") as f:
                fields_data = json.load(f)
            
            print(f"[DEBUG] Returning response...")
            sys.stdout.flush()
            
            # Cleanup temp files
            try:
                if pdf_path and pdf_path.exists():
                    pdf_path.unlink()
                if json_path and json_path.exists():
                    json_path.unlink()
            except Exception as cleanup_err:
                print(f"[WARN] Cleanup error: {cleanup_err}")
            
            return JSONResponse(content=fields_data)
            
        except Exception as e:
            # Clean up on error
            import traceback
            import sys
            error_msg = f"ERROR in analyze_pdf: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            sys.stdout.flush()
            
            # Cleanup
            try:
                if pdf_path and pdf_path.exists():
                    pdf_path.unlink()
                if json_path and json_path.exists():
                    json_path.unlink()
            except:
                pass
                
            raise HTTPException(status_code=500, detail=f"Error analyzing PDF: {str(e)}")
    
    except HTTPException:
        raise
    except Exception as outer_e:
        import traceback
        import sys
        error_msg = f"OUTER ERROR in analyze_pdf: {str(outer_e)}\n{traceback.format_exc()}"
        print(error_msg)
        sys.stdout.flush()
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(outer_e)}")

@app.post("/fill-pdf/")
async def fill_pdf(
    background_tasks: BackgroundTasks, 
    pdf_file: UploadFile = File(...), 
    json_file: UploadFile = File(...)
):
    """
    Fill a PDF form using data provided in a JSON file.
    The JSON should match the structure generated by /analyze-pdf/.
    """
    if not pdf_file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="pdf_file must be a PDF")
    if not json_file.filename.endswith('.json'):
        raise HTTPException(status_code=400, detail="json_file must be a JSON")

    file_id = str(uuid.uuid4())
    
    # Paths
    pdf_path = TEMP_DIR / f"{file_id}_{pdf_file.filename}"
    output_pdf_path = TEMP_DIR / f"{file_id}_filled.pdf"
    
    try:
        # Save PDF
        with open(pdf_path, "wb") as buffer:
            shutil.copyfileobj(pdf_file.file, buffer)
            
        # Read JSON content directly
        json_content = await json_file.read()
        field_data = json.loads(json_content)
        
        # Fill Form
        # Pass the dict directly to PDFFormFiller
        filler = PDFFormFiller(str(pdf_path), field_data)
        
        # Use provided values from the JSON
        filler.fill_form(str(output_pdf_path), use_provided_values=True)
        
        # Schedule cleanup
        background_tasks.add_task(cleanup_file, pdf_path)
        background_tasks.add_task(cleanup_file, output_pdf_path)
        
        return FileResponse(
            path=output_pdf_path,
            filename=f"Filled_{pdf_file.filename}",
            media_type='application/pdf'
        )
        
    except Exception as e:
        cleanup_file(pdf_path)
        cleanup_file(output_pdf_path)
        raise HTTPException(status_code=500, detail=f"Error filling PDF: {str(e)}")

if __name__ == "__main__":
    import sys
    # Force unbuffered output
    sys.stdout = open(sys.stdout.fileno(), mode='w', buffering=1)
    sys.stderr = open(sys.stderr.fileno(), mode='w', buffering=1)
    
    print("Starting DocuMind Server...")
    print("Access the UI at: http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="debug", access_log=True)
