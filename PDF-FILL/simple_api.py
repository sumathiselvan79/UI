"""Test with exact same endpoint signature as test_server that worked"""
from fastapi import FastAPI, File, UploadFile, BackgroundTasks
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import sys
sys.path.insert(0, r'd:\concertIDC\documind\PDF-FILL\cidc')

from extract_pdf_fields import PDFFieldExtractor
from pathlib import Path
import json
import shutil
import uuid

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TEMP_DIR = Path("temp_test")
TEMP_DIR.mkdir(exist_ok=True)

@app.post("/analyze-pdf/")
async def analyze_pdf(file: UploadFile = File(...)):
    """Simplified endpoint to test"""
    try:
        print(f"[SIMPLE] Got file: {file.filename}, size: {file.size}")
        
        # Save file
        file_id = str(uuid.uuid4())
        pdf_path = TEMP_DIR / f"{file_id}_{file.filename}"
        json_path = TEMP_DIR / f"{Path(file.filename).stem}_fields.json"
        
        content = await file.read()
        with open(pdf_path, 'wb') as f:
            f.write(content)
        
        print(f"[SIMPLE] Saved to {pdf_path}, extracting...")
        
        # Extract
        extractor = PDFFieldExtractor(str(pdf_path))
        extractor.extract_fields()
        extractor.save_to_json(str(json_path))
        
        # Read and return
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"[SIMPLE] Success! Returning data")
        return JSONResponse(content=data)
        
    except Exception as e:
        import traceback
        print(f"[SIMPLE ERROR] {e}")
        print(traceback.format_exc())
        return JSONResponse(content={"error": str(e)}, status_code=500)

if __name__ == "__main__":
    print("Starting simple test server on port 8002...")
    uvicorn.run(app, host="0.0.0.0", port=8002)
