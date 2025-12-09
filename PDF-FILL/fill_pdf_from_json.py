"""
Fill PDF Form with Enriched Data
Takes an enriched JSON file and fills the corresponding PDF form fields.
"""

import json
import sys
from pathlib import Path
import fitz  # PyMuPDF


def load_enriched_json(json_path: str) -> dict:
    """Load the enriched JSON file."""
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def fill_pdf_from_enriched_json(pdf_path: str, enriched_json_path: str, output_pdf_path: str):
    """
    Fill PDF form fields with data from enriched JSON.
    
    Args:
        pdf_path: Path to the original PDF template
        enriched_json_path: Path to enriched JSON with extracted values
        output_pdf_path: Path where filled PDF will be saved
    """
    # Load enriched data
    print(f"[Info] Loading enriched data from: {enriched_json_path}")
    data = load_enriched_json(enriched_json_path)
    
    # Open PDF
    print(f"[Info] Opening PDF: {pdf_path}")
    doc = fitz.open(pdf_path)
    
    # Collect all fields with extracted values
    fields_to_fill = {}
    total_fields = 0
    enriched_fields = 0
    
    if 'pages' in data:
        for page_data in data['pages']:
            if 'fields' in page_data:
                for field in page_data['fields']:
                    total_fields += 1
                    field_key = field.get('key') or field.get('child') or field.get('field_label')
                    
                    # Check if field has extracted value
                    if 'extracted_value' in field and field['extracted_value']:
                        fields_to_fill[field_key] = field['extracted_value']
                        enriched_fields += 1
    
    print(f"[Info] Found {enriched_fields} fields with extracted values out of {total_fields} total fields")
    
    # Fill the form fields
    filled_count = 0
    for page_num in range(len(doc)):
        page = doc[page_num]
        widgets = page.widgets()
        
        for widget in widgets:
            field_name = widget.field_name
            
            if field_name in fields_to_fill:
                value = fields_to_fill[field_name]
                
                # Set the field value
                widget.field_value = str(value)
                widget.update()
                
                filled_count += 1
                print(f"  [OK] Filled '{field_name}' = '{value}'")
    
    print(f"\n[Success] Filled {filled_count} fields in the PDF")
    
    # Save the filled PDF
    print(f"[Info] Saving filled PDF to: {output_pdf_path}")
    doc.save(output_pdf_path)
    doc.close()
    
    print(f"[Success] Filled PDF saved successfully!")
    
    return filled_count


def main():
    """Main entry point."""
    if len(sys.argv) < 4:
        print("Usage: python fill_pdf_from_json.py <pdf_path> <enriched_json_path> <output_pdf_path>")
        print("\nExample:")
        print('  python fill_pdf_from_json.py "input.pdf" "enriched.json" "filled_output.pdf"')
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    enriched_json_path = sys.argv[2]
    output_pdf_path = sys.argv[3]
    
    # Validate inputs
    if not Path(pdf_path).exists():
        print(f"[Error] PDF file not found: {pdf_path}")
        sys.exit(1)
    
    if not Path(enriched_json_path).exists():
        print(f"[Error] Enriched JSON file not found: {enriched_json_path}")
        sys.exit(1)
    
    print("\n" + "="*70)
    print("PDF FORM FILLING")
    print("="*70 + "\n")
    
    try:
        filled_count = fill_pdf_from_enriched_json(pdf_path, enriched_json_path, output_pdf_path)
        
        print("\n" + "="*70)
        print("FILLING COMPLETE")
        print("="*70)
        print(f"\n[Output] Filled PDF: {output_pdf_path}")
        print(f"[Stats] {filled_count} fields filled\n")
        
    except Exception as e:
        print(f"\n[Error] Failed to fill PDF: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
