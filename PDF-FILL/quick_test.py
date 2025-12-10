import requests

# Test the extraction endpoint
pdf_path = r"d:\concertIDC\documind\PDF-FILL\cidc-8\Patient_Intake_form-Fillable.pdf"

with open(pdf_path, 'rb') as f:
    files = {'file': f}
    response = requests.post('http://localhost:8000/analyze-pdf/', files=files)
    
print(f"Status Code: {response.status_code}")
print(f"Response: {response.text[:500]}")

if response.status_code == 200:
    data = response.json()
    if isinstance(data, dict) and 'pages' in data:
        print(f"\nFound {len(data['pages'])} pages")
        total_fields = sum(len(p.get('fields', [])) for p in data['pages'])
        print(f"Total fields: {total_fields}")
    elif isinstance(data, list):
        print(f"\nFound {len(data)} fields")
    else:
        print(f"\nUnexpected data structure: {type(data)}")
