import requests
import json

# Test the extraction endpoint with detailed error reporting
pdf_path = r"d:\concertIDC\documind\PDF-FILL\cidc-8\Patient_Intake_form-Fillable.pdf"

print("Testing extraction endpoint...")
with open(pdf_path, 'rb') as f:
    files = {'file': ('test.pdf', f, 'application/pdf')}
    response = requests.post('http://localhost:8000/analyze-pdf/', files=files)
    
print(f"Status Code: {response.status_code}")
print(f"Headers: {response.headers}")
print(f"\nFull Response Text:")
print(response.text)

if response.status_code == 200:
    try:
        data = response.json()
        print(f"\nSuccess! Data type: {type(data)}")
        if isinstance(data, dict):
            print(f"Keys: {data.keys()}")
        elif isinstance(data, list):
            print(f"List length: {len(data)}")
    except Exception as e:
        print(f"Error parsing JSON: {e}")
