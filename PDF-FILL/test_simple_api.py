import requests

pdf_path = r"d:\concertIDC\documind\PDF-FILL\cidc-8\Patient_Intake_form-Fillable.pdf"

with open(pdf_path, 'rb') as f:
    files = {'file': ('test.pdf', f, 'application/pdf')}
    response = requests.post('http://localhost:8002/analyze-pdf/', files=files, timeout=30)
    
print(f"Status: {response.status_code}")
if response.status_code == 200:
    data = response.json()
    print(f"SUCCESS! Got {len(data.get('pages', []))} pages")
    if data.get('pages'):
        total_fields = sum(len(p.get('fields', [])) for p in data['pages'])
        print(f"Total fields: {total_fields}")
else:
    print(f"Error: {response.text}")
