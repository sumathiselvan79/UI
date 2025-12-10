#!/usr/bin/env python
"""Simple FastAPI server for DocuMind UI"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn
from pathlib import Path

app = FastAPI(title="DocuMind")

UI_FILE = Path(r"d:\concertIDC\documind\UI\documind-ui.html")

@app.get("/")
async def get_ui():
    """Serve the main UI"""
    print(f"[GET /] Serving UI from {UI_FILE}")
    if UI_FILE.exists():
        return FileResponse(str(UI_FILE), media_type="text/html")
    return {"error": f"UI file not found at {UI_FILE}"}

@app.get("/index.html")
async def get_index():
    """Serve index.html (same as /)"""
    return await get_ui()

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "ok"}

if __name__ == "__main__":
    PORT = 8001
    print("=" * 60)
    print("  DocuMind UI Server (FastAPI)")
    print("=" * 60)
    print(f"  Listening on: http://127.0.0.1:{PORT}")
    print(f"  UI file: {UI_FILE}")
    print(f"  Press Ctrl+C to stop")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=PORT,
        log_level="info",
        access_log=True
    )
