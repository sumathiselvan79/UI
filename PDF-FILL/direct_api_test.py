"""Direct test of the API endpoint to see actual error"""
import requests
import traceback

pdf_path = r"d:\concertIDC\documind\PDF-FILL\cidc-8\Patient_Intake_form-Fillable.pdf"

try:
    print("Opening PDF file...")
    with open(pdf_path, 'rb') as f:
        files = {'file': ('test.pdf', f, 'application/pdf')}
        print("Sending request...")
        response = requests.post('http://localhost:8000/analyze-pdf/', files=files, timeout=30)
    
    print(f"\nStatus: {response.status_code}")
    print(f"Headers: {dict(response.headers)}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\nSUCCESS!")
        print(f"Data keys: {data.keys() if isinstance(data, dict) else 'list'}")
        if isinstance(data, dict) and 'pages' in data:
            total_fields = sum(len(p.get('fields', [])) for p in data['pages'])
            print(f"Total fields extracted: {total_fields}")
    else:
        print(f"\nERROR Response:")
        print(response.text)
        
except Exception as e:
    print(f"\nException occurred:")
    print(traceback.format_exc())
