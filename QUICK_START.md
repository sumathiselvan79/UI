# 🚀 DocuMind API + UI - Quick Start Guide

## ✅ System Status - READY TO RUN

### ✓ All Components Verified
- ✅ Python 3.14.0 installed
- ✅ FastAPI available
- ✅ Uvicorn available
- ✅ PyMuPDF (PDF processing)
- ✅ pdfplumber (PDF extraction)
- ✅ Main API server: `cidc/main_api.py`
- ✅ UI file: `UI/documind-ui.html`
- ✅ All required dependencies installed

---

## 📋 Quick Start

### Step 1: Start the API Server

```bash
cd d:\concertIDC\documind\PDF-FILL

# Run the main API
python cidc/main_api.py
```

**Expected Output:**
```
Starting DocuMind Server...
Access the UI at: http://localhost:8000
Uvicorn running on http://0.0.0.0:8000
```

### Step 2: Access the Web UI

Open your browser and navigate to:
```
http://localhost:8000
```

You should see the DocuMind interface with:
- 📄 PDF Upload section
- ✅ Field extraction
- 👤 Person search
- ⚡ Action buttons

---

## 🎯 Complete Workflow

### 1. **Upload PDF**
   - Drag & drop or click to upload
   - Supports fillable PDF forms

### 2. **Extract Fields**
   - Click "Extract Fields" button
   - API analyzes PDF and extracts all form fields
   - Fields appear in the right panel

### 3. **Select Fields**
   - Check/uncheck specific fields
   - Use "Select All" to select all fields
   - Shows count of selected fields

### 4. **Search Person**
   - Enter name in search box
   - Select from filtered list
   - Click "Search" to retrieve person data
   - Data displays in green panel

### 5. **Map & Confirm**
   - Click "Map Details" to map person data to fields
   - Click "Confirm" to confirm mapping

### 6. **Download**
   - Click "Download Filled PDF"
   - Filled PDF automatically downloads

---

## 📌 API Endpoints Summary

| Endpoint | Method | Purpose | Status |
|----------|--------|---------|--------|
| `/` | GET | Serve UI | ✅ Ready |
| `/analyze-pdf/` | POST | Extract fields | ✅ Ready |
| `/fill-pdf/` | POST | Fill form | ✅ Ready |
| `/docs` | GET | API documentation | ✅ Available |

---

## 🔍 Testing the API

### Option A: Using the UI
1. Start the server
2. Open http://localhost:8000
3. Upload a PDF
4. Click "Extract Fields"

### Option B: Using Python
```bash
python test_simple_api.py
```

### Option C: Using cURL
```bash
curl -X POST -F "file=@your_file.pdf" http://localhost:8000/analyze-pdf/
```

---

## 📂 Key Files

```
documind/
├── COMPLETE_API_INTEGRATION_SUMMARY.md  ← Full documentation
├── QUICK_START.md                       ← This file
│
├── PDF-FILL/
│   ├── cidc/
│   │   ├── main_api.py                  ← Main API server ⭐
│   │   ├── extract_pdf_fields.py        ← Field extraction
│   │   ├── fill_pdf_form.py             ← Form filling
│   │   └── highlight_fields_simple.py   ← Field visualization
│   │
│   ├── simple_api.py                    ← Alternative simple API
│   ├── test_simple_api.py               ← API tests
│   ├── requirements.txt                 ← Dependencies
│   └── temp_api_files/                  ← Temporary files
│
└── UI/
    └── documind-ui.html                 ← React UI ⭐
```

---

## 🛠️ Troubleshooting

### Issue: "Address already in use" error
**Solution**: Port 8000 is in use. Either:
1. Stop other services using port 8000
2. Edit `main_api.py` line 212 to use different port:
   ```python
   uvicorn.run(app, host="0.0.0.0", port=8001)  # Changed to 8001
   ```

### Issue: "PDF file not found" error
**Solution**: Make sure PDF file exists and path is correct

### Issue: "Fields not extracted" 
**Solution**: 
- Verify PDF is a fillable form (has form fields)
- Check server console for detailed error messages
- Ensure PyMuPDF and pdfplumber are installed

### Issue: UI not loading
**Solution**:
1. Check if server is running
2. Verify port 8000 is accessible
3. Check browser console for errors (F12)
4. Look at server logs for details

---

## 🔧 Configuration

### Change API Port
Edit `cidc/main_api.py` (line ~212):
```python
uvicorn.run(app, host="0.0.0.0", port=8001)  # Change port here
```

### Change CORS Settings
Edit `cidc/main_api.py` (line ~26-31):
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Restrict to specific domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Adjust Temp File Directory
Edit `cidc/main_api.py` (line ~38):
```python
TEMP_DIR = Path("custom_temp_directory")  # Change temp directory
```

---

## 📊 System Architecture

```
User Browser
    ↓
    ↓ HTTP/REST
    ↓
FastAPI Server (0.0.0.0:8000)
    │
    ├─ GET /  ──→ Serves HTML UI
    │
    ├─ POST /analyze-pdf/  ──→ PDF Field Extraction
    │   └─ Uses: extract_pdf_fields.py
    │
    └─ POST /fill-pdf/  ──→ Form Filling
        └─ Uses: fill_pdf_form.py

Backend Services:
    ├─ PyMuPDF (fitz) - PDF parsing
    ├─ pdfplumber - Field extraction
    └─ Pillow - Image processing
```

---

## 🎨 UI Features

- **Responsive Design**: Works on desktop and mobile
- **Dark Mode**: Professional dark theme
- **Real-time Status**: Shows operation status
- **File Preview**: Built-in PDF viewer
- **Field Selection**: Multi-select with "Select All"
- **Person Search**: Auto-filtering search
- **Data Display**: Shows retrieved person data
- **Loading States**: Visual feedback during processing

---

## 🔐 Security Notes

1. **CORS is open** - Restrict in production
2. **File validation** - Only PDF files accepted
3. **Temp files** - Automatically cleaned up
4. **Error handling** - Safe error messages
5. **No authentication** - Add auth layer in production

---

## 💡 Tips & Tricks

1. **PDF Preview**: Click on PDF in upload area to preview before extracting
2. **Search Filter**: Type to filter person names in real-time
3. **Keyboard Shortcuts**: Tab through form fields for accessibility
4. **Batch Processing**: Process multiple PDFs sequentially
5. **API Testing**: Use `/docs` endpoint for interactive API testing

---

## 📞 Support Resources

- **API Docs**: http://localhost:8000/docs
- **Main Code**: `PDF-FILL/cidc/main_api.py`
- **UI Code**: `UI/documind-ui.html`
- **Full Documentation**: `COMPLETE_API_INTEGRATION_SUMMARY.md`

---

## ✨ Next Steps

After confirming the system works:

1. **Connect Real Database**: Replace mock person data
2. **Implement Field Mapping**: Connect UI mapping to backend
3. **Add Authentication**: Secure API with login
4. **Deploy**: Move to production server
5. **Monitor**: Add logging and error tracking

---

**Status**: ✅ READY TO RUN  
**Last Updated**: December 10, 2025  
**Version**: 1.1.0
