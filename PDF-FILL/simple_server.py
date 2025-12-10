#!/usr/bin/env python
"""Simple server to serve the DocuMind UI"""

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from pathlib import Path

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def serve_ui():
    """Serve the UI HTML file"""
    print("[SERVER] GET / request received")
    ui_path = Path(r"d:\concertIDC\documind\UI\documind-ui.html")
    print(f"[SERVER] Looking for UI at: {ui_path}")
    print(f"[SERVER] File exists: {ui_path.exists()}")
    
    if ui_path.exists():
        try:
            with open(ui_path, 'r', encoding='utf-8') as f:
                content = f.read()
            print(f"[SERVER] Read {len(content)} bytes, returning HTML")
            return HTMLResponse(content)
        except Exception as e:
            print(f"[SERVER] Error reading file: {e}")
            return {"error": str(e)}
    return {"error": "UI file not found"}

if __name__ == "__main__":
    print("Starting Simple DocuMind Server...")
    print("Access at: http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
