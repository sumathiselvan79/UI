import requests

pdf_path = r"d:\concertIDC\documind\PDF-FILL\cidc-8\Patient_Intake_form-Fillable.pdf"

with open(pdf_path, 'rb') as f:
    files = {'file': ('test.pdf', f, 'application/pdf')}
    response = requests.post('http://localhost:8001/test/', files=files)
    
print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")
