"""
Simplified API to test if the issue is with the extraction or file handling
"""
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
import uvicorn

app = FastAPI()

@app.post("/test/")
async def test_endpoint(file: UploadFile = File(...)):
    """Simple test endpoint"""
    try:
        print(f"[TEST] Received file: {file.filename}")
        print(f"[TEST] Content type: {file.content_type}")
        
        # Read file content
        content = await file.read()
        print(f"[TEST] File size: {len(content)} bytes")
        
        return JSONResponse(content={
            "status": "success",
            "filename": file.filename,
            "size": len(content)
        })
    except Exception as e:
        import traceback
        print(f"[TEST ERROR] {e}")
        print(traceback.format_exc())
        return JSONResponse(content={"error": str(e)}, status_code=500)

if __name__ == "__main__":
    print("Starting test server on port 8001...")
    uvicorn.run(app, host="0.0.0.0", port=8001)
