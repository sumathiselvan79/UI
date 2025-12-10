"""Test extraction locally to see the actual error"""
import sys
sys.path.insert(0, r'd:\concertIDC\documind\PDF-FILL\cidc')

from extract_pdf_fields import PDFFieldExtractor
import json

pdf_path = r"d:\concertIDC\documind\PDF-FILL\cidc-8\Patient_Intake_form-Fillable.pdf"
json_path = r"d:\concertIDC\documind\PDF-FILL\test_output.json"

try:
    print("Creating extractor...")
    extractor = PDFFieldExtractor(pdf_path)
    
    print("Extracting fields...")
    extractor.extract_fields()
    
    print("Saving to JSON...")
    extractor.save_to_json(json_path)
    
    print("Reading JSON...")
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"\nSuccess! Data structure:")
    print(f"Type: {type(data)}")
    if isinstance(data, dict):
        print(f"Keys: {list(data.keys())}")
        if 'pages' in data:
            print(f"Number of pages: {len(data['pages'])}")
    
except Exception as e:
    import traceback
    print(f"\nERROR: {e}")
    print(traceback.format_exc())
